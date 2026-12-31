from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from rest_framework import serializers
from django.db import transaction
from django.db.models import Q
from .models import (
    REMISE_TYPE_CHOICES,
    MethodePaiement,
    Fournisseur,
    Vente,
    Commande,
    MediaBuyerCommission,
    CommunityManagerCommission,
)
from clients.models import Client, Provenance
from catalog.models import Produit
from clients.serializers import ClientSerializer, ClientSimpleSerializer, ProvenanceSerializer
from accounts.models import Utilisateur
from accounts.serializers import UtilisateurSerializer, UtilisateurSimpleSerializer

TWOPLACES = Decimal('0.01')
VALID_REMISE_TYPES = {choice[0] for choice in REMISE_TYPE_CHOICES}


def compute_discount(gross_amount, remise_type, remise_valeur, field_label='remise'):
    """
    Calcule et valide une remise en Decimal (ROUND_HALF_UP à 0.01).
    Retourne (remise_type, remise_valeur, remise_montant).
    """
    try:
        gross = Decimal(str(gross_amount))
    except (InvalidOperation, ValueError, TypeError):
        raise serializers.ValidationError({field_label: "Montant brut invalide pour le calcul de la remise."})
    if not gross.is_finite():
        raise serializers.ValidationError({field_label: "Montant brut invalide pour le calcul de la remise."})
    gross = max(Decimal('0.00'), gross).quantize(TWOPLACES, rounding=ROUND_HALF_UP)

    r_type = (remise_type or 'none').strip() if isinstance(remise_type, str) else 'none'
    if r_type not in VALID_REMISE_TYPES:
        raise serializers.ValidationError({
            field_label: (
                f"Type de {field_label} invalide : « {remise_type} ». "
                "Valeurs autorisées : none, percent, manual_total, fixed."
            )
        })

    if r_type == 'none':
        return 'none', Decimal('0.00'), Decimal('0.00')

    raw_val = Decimal('0.00') if remise_valeur is None or remise_valeur == '' else remise_valeur
    try:
        val = Decimal(str(raw_val))
    except (InvalidOperation, ValueError, TypeError):
        raise serializers.ValidationError({field_label: f"Valeur de {field_label} invalide."})

    if not val.is_finite():
        raise serializers.ValidationError({field_label: f"La valeur de {field_label} doit être un nombre fini."})
    if val < Decimal('0.00'):
        raise serializers.ValidationError({field_label: f"La valeur de {field_label} ne peut pas être négative."})

    val = val.quantize(TWOPLACES, rounding=ROUND_HALF_UP)

    if r_type == 'percent':
        if val > Decimal('100.00'):
            raise serializers.ValidationError({
                field_label: f"Le pourcentage de {field_label} ne peut pas dépasser 100%."
            })
        remise_montant = (gross * val / Decimal('100')).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        remise_montant = min(gross, max(Decimal('0.00'), remise_montant))
        return 'percent', val, remise_montant

    if r_type == 'manual_total':
        if val > gross:
            raise serializers.ValidationError({
                field_label: (
                    f"Le total manuel ({val} Ar) ne peut pas dépasser le montant brut ({gross} Ar)."
                )
            })
        remise_montant = (gross - val).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        remise_montant = min(gross, max(Decimal('0.00'), remise_montant))
        return 'manual_total', val, remise_montant

    # r_type == 'fixed'
    if val > gross:
        raise serializers.ValidationError({
            field_label: (
                f"La remise fixe ({val} Ar) ne peut pas dépasser le montant brut ({gross} Ar)."
            )
        })
    return 'fixed', val, val


def _recompute_existing_discount_clamped(gross_amount, remise_type, remise_valeur):
    """
    Recalcule une remise existante après modification des articles en bornant
    les montants fixes / totaux manuels au nouveau sous-total.
    """
    gross = max(Decimal('0.00'), Decimal(str(gross_amount))).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
    r_type = remise_type if remise_type in VALID_REMISE_TYPES else 'none'
    if r_type == 'none':
        return 'none', Decimal('0.00'), Decimal('0.00')
    val = Decimal(str(remise_valeur or Decimal('0.00'))).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
    val = max(Decimal('0.00'), val)
    if r_type == 'percent':
        val = min(Decimal('100.00'), val)
        montant = (gross * val / Decimal('100')).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        return 'percent', val, min(gross, max(Decimal('0.00'), montant))
    if r_type == 'manual_total':
        val = min(gross, val)
        montant = (gross - val).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        return 'manual_total', val, max(Decimal('0.00'), montant)
    # fixed
    val = min(gross, val)
    return 'fixed', val, val


class MethodePaiementSerializer(serializers.ModelSerializer):
    ventes_count = serializers.IntegerField(source='ventes.count', read_only=True)

    class Meta:
        model = MethodePaiement
        fields = ['id', 'label', 'details', 'is_active', 'ventes_count']


class MethodePaiementSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = MethodePaiement
        fields = ['id', 'label', 'details', 'is_active']


class FournisseurSerializer(serializers.ModelSerializer):
    ventes_count = serializers.SerializerMethodField()

    class Meta:
        model = Fournisseur
        fields = ['id', 'nom', 'contact', 'site_web', 'notes', 'is_active', 'created_at', 'ventes_count']
        read_only_fields = ['id', 'created_at', 'ventes_count']

    def get_ventes_count(self, obj):
        return Vente.objects.filter(
            Q(fournisseur=obj) | Q(commandes__fournisseur=obj)
        ).distinct().count()

    def validate_nom(self, value):
        cleaned = (value or '').strip()
        if not cleaned:
            raise serializers.ValidationError("Le nom du fournisseur ne peut pas être vide.")
        qs = Fournisseur.objects.filter(nom__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                f"Un fournisseur nommé « {cleaned} » existe déjà."
            )
        return cleaned


class FournisseurSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fournisseur
        fields = ['id', 'nom', 'contact', 'site_web', 'notes', 'is_active']


class CommandeSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source='produit.nom', read_only=True)
    produit_prix_achat = serializers.DecimalField(source='prix_achat', max_digits=12, decimal_places=2, read_only=True)
    produit_image = serializers.CharField(source='produit.image', read_only=True)
    sous_total_brut = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    sous_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    fournisseur = FournisseurSimpleSerializer(read_only=True)
    fournisseur_id = serializers.IntegerField(source='fournisseur.id', read_only=True, allow_null=True)
    numero_commande = serializers.CharField(source='numero_commande_fournisseur', read_only=True)

    class Meta:
        model = Commande
        fields = [
            'id', 'produit', 'produit_nom', 'produit_prix_achat', 'prix_achat', 'produit_image',
            'fournisseur', 'fournisseur_id', 'numero_commande_fournisseur', 'numero_commande',
            'quantite', 'prix_unitaire', 'sous_total_brut',
            'remise_type', 'remise_valeur', 'remise_montant',
            'sous_total', 'date'
        ]


class CommandeItemInputSerializer(serializers.Serializer):
    produit_id = serializers.IntegerField()
    quantite = serializers.IntegerField(min_value=1, default=1)
    prix_unitaire = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    prix_achat = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    fournisseur_id = serializers.IntegerField(required=False, allow_null=True)
    numero_commande_fournisseur = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    numero_commande = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    remise_type = serializers.ChoiceField(choices=REMISE_TYPE_CHOICES, required=False, default='none')
    remise_valeur = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, default=Decimal('0.00'), allow_null=True
    )


class VenteSerializer(serializers.ModelSerializer):
    client = ClientSimpleSerializer(read_only=True)
    user_affilie = UtilisateurSimpleSerializer(read_only=True)
    methode_paiement = MethodePaiementSimpleSerializer(read_only=True)
    fournisseur = FournisseurSimpleSerializer(read_only=True)
    commandes = CommandeSerializer(many=True, read_only=True)
    sous_total_brut = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    sous_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_remises = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    guides_activation = serializers.SerializerMethodField()
    numero_commande = serializers.CharField(source='numero_commande_fournisseur', read_only=True)

    class Meta:
        model = Vente
        fields = [
            'id', 'date', 'client', 'user_affilie', 'methode_paiement',
            'fournisseur', 'numero_commande_fournisseur', 'numero_commande',
            'commandes',
            'sous_total_brut', 'sous_total',
            'remise_type', 'remise_valeur', 'remise_montant', 'remise_motif',
            'total_remises', 'total', 'guides_activation'
        ]

    def get_guides_activation(self, obj):
        guides = []
        for cmd in obj.commandes.all():
            acts = list(cmd.produit.activations.all())
            if acts and acts[0].description_activation:
                guides.append({
                    'produit_id': cmd.produit.id,
                    'produit_nom': cmd.produit.nom,
                    'guide': acts[0].description_activation
                })
        return guides


class VenteCreateSerializer(serializers.Serializer):
    client_id = serializers.IntegerField()
    user_affilie_id = serializers.IntegerField(required=False, allow_null=True)
    methode_paiement_id = serializers.IntegerField()
    fournisseur_id = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateTimeField(required=False, allow_null=True)
    numero_commande_fournisseur = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    numero_commande = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    remise_type = serializers.ChoiceField(choices=REMISE_TYPE_CHOICES, required=False, default='none')
    remise_valeur = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, default=Decimal('0.00'), allow_null=True
    )
    remise_motif = serializers.CharField(max_length=255, required=False, allow_null=True, allow_blank=True)
    articles = CommandeItemInputSerializer(many=True)

    def validate_client_id(self, value):
        if not Client.objects.filter(id=value).exists():
            raise serializers.ValidationError("Client introuvable.")
        return value

    def validate_methode_paiement_id(self, value):
        if not MethodePaiement.objects.filter(id=value).exists():
            raise serializers.ValidationError("Méthode de paiement introuvable.")
        return value

    def validate_fournisseur_id(self, value):
        if value is not None and not Fournisseur.objects.filter(id=value).exists():
            raise serializers.ValidationError("Fournisseur introuvable.")
        return value

    def validate_articles(self, value):
        if not value:
            raise serializers.ValidationError("La vente doit contenir au moins un article.")
        produit_ids = {item['produit_id'] for item in value if item.get('produit_id') is not None}
        existing_ids = set(Produit.objects.filter(id__in=produit_ids).values_list('id', flat=True))
        missing_ids = sorted(produit_ids - existing_ids)
        if missing_ids:
            raise serializers.ValidationError(
                f"Produit(s) introuvable(s) : {', '.join(str(pid) for pid in missing_ids)}."
            )
        return value

    def create(self, validated_data):
        request_user = self.context['request'].user
        user_affilie_id = validated_data.get('user_affilie_id')
        if user_affilie_id:
            user_affilie = Utilisateur.objects.filter(id=user_affilie_id).first() or request_user
        else:
            user_affilie = request_user

        client = Client.objects.get(id=validated_data['client_id'])
        methode = MethodePaiement.objects.get(id=validated_data['methode_paiement_id'])
        fournisseur_id = validated_data.get('fournisseur_id')
        fournisseur = Fournisseur.objects.filter(id=fournisseur_id).first() if fournisseur_id else None

        articles_data = validated_data['articles']
        sale_date = validated_data.get('date')
        numero_cmd = validated_data.get('numero_commande_fournisseur')
        if numero_cmd is None and 'numero_commande' in validated_data:
            numero_cmd = validated_data.get('numero_commande')
        if isinstance(numero_cmd, str):
            numero_cmd = numero_cmd.strip() or None

        remise_motif = validated_data.get('remise_motif')
        if isinstance(remise_motif, str):
            remise_motif = remise_motif.strip() or None

        with transaction.atomic():
            vente_kwargs = {
                'client': client,
                'user_affilie': user_affilie,
                'methode_paiement': methode,
                'fournisseur': fournisseur,
                'numero_commande_fournisseur': numero_cmd,
                'remise_motif': remise_motif,
            }
            if sale_date:
                vente_kwargs['date'] = sale_date

            vente = Vente.objects.create(**vente_kwargs)
            order_subtotal = Decimal('0.00')

            for item in articles_data:
                produit = Produit.objects.get(id=item['produit_id'])
                # Si prix unitaire non spécifié, prendre le prix actif
                prix = item.get('prix_unitaire')
                if prix is None:
                    prix = produit.prix_actif
                    if prix is None:
                        raise serializers.ValidationError(f"Aucun prix actif défini pour le produit '{produit.nom}'.")

                # Fournisseur assigné sur l'article, ou repli sur le fournisseur global de la vente
                item_fournisseur_id = item.get('fournisseur_id')
                if item_fournisseur_id is None and fournisseur:
                    item_fournisseur = fournisseur
                elif item_fournisseur_id:
                    item_fournisseur = Fournisseur.objects.filter(id=item_fournisseur_id).first()
                else:
                    item_fournisseur = None

                # Numéro de commande fournisseur assigné sur l'article, ou repli sur le global
                item_num = item.get('numero_commande_fournisseur')
                if item_num is None and 'numero_commande' in item:
                    item_num = item.get('numero_commande')
                if not item_num and numero_cmd:
                    item_num = numero_cmd
                if isinstance(item_num, str):
                    item_num = item_num.strip() or None

                # Si prix d'achat non spécifié, figer le prix d'achat actuel du produit
                prix_achat = item.get('prix_achat')
                if prix_achat is None:
                    prix_achat = produit.prix_achat

                line_gross = Decimal(item['quantite']) * Decimal(str(prix))
                l_type, l_val, l_montant = compute_discount(
                    line_gross,
                    item.get('remise_type', 'none'),
                    item.get('remise_valeur', Decimal('0.00')),
                    field_label=f"remise article '{produit.nom}'",
                )
                order_subtotal += max(Decimal('0.00'), line_gross - l_montant)

                Commande.objects.create(
                    vente=vente,
                    produit=produit,
                    fournisseur=item_fournisseur,
                    numero_commande_fournisseur=item_num,
                    quantite=item['quantite'],
                    prix_unitaire=prix,
                    prix_achat=prix_achat,
                    remise_type=l_type,
                    remise_valeur=l_val,
                    remise_montant=l_montant,
                    date=vente.date
                )

            v_type, v_val, v_montant = compute_discount(
                order_subtotal,
                validated_data.get('remise_type', 'none'),
                validated_data.get('remise_valeur', Decimal('0.00')),
                field_label='remise commande',
            )
            vente.remise_type = v_type
            vente.remise_valeur = v_val
            vente.remise_montant = v_montant
            vente.save(update_fields=['remise_type', 'remise_valeur', 'remise_montant'])

        return vente

    def update(self, instance, validated_data):
        request = self.context.get('request')
        request_user = getattr(request, 'user', None) if request else None
        is_admin = bool(
            request_user and (
                request_user.is_staff or
                request_user.is_superuser or
                (request_user.role and request_user.role.point >= 50) or
                (request_user.role and request_user.role.nom == 'admin')
            )
        )
        user_affilie_id = validated_data.get('user_affilie_id')
        if user_affilie_id is not None and is_admin:
            instance.user_affilie = Utilisateur.objects.filter(id=user_affilie_id).first() or instance.user_affilie

        if 'client_id' in validated_data:
            instance.client = Client.objects.get(id=validated_data['client_id'])
        if 'methode_paiement_id' in validated_data:
            instance.methode_paiement = MethodePaiement.objects.get(id=validated_data['methode_paiement_id'])
        if 'fournisseur_id' in validated_data:
            fournisseur_id = validated_data.get('fournisseur_id')
            instance.fournisseur = Fournisseur.objects.filter(id=fournisseur_id).first() if fournisseur_id else None
        if 'date' in validated_data and validated_data['date'] is not None:
            instance.date = validated_data['date']

        if 'numero_commande_fournisseur' in validated_data or 'numero_commande' in validated_data:
            num = validated_data.get('numero_commande_fournisseur')
            if num is None and 'numero_commande' in validated_data:
                num = validated_data.get('numero_commande')
            if isinstance(num, str):
                instance.numero_commande_fournisseur = num.strip() or None
            else:
                instance.numero_commande_fournisseur = num

        raw_initial = self.initial_data if isinstance(getattr(self, 'initial_data', None), dict) else {}
        remise_type_sent = 'remise_type' in raw_initial
        remise_valeur_sent = 'remise_valeur' in raw_initial
        remise_motif_sent = 'remise_motif' in raw_initial
        discount_sent = remise_type_sent or remise_valeur_sent

        if remise_motif_sent:
            motif = validated_data.get('remise_motif')
            instance.remise_motif = motif.strip() or None if isinstance(motif, str) else motif

        articles_data = validated_data.get('articles')

        with transaction.atomic():
            if articles_data is not None:
                existing_prix_achat = defaultdict(list)
                for cmd in instance.commandes.order_by('id'):
                    existing_prix_achat[cmd.produit_id].append(cmd.prix_achat)
                instance.commandes.all().delete()
                order_subtotal = Decimal('0.00')
                for item in articles_data:
                    produit = Produit.objects.get(id=item['produit_id'])
                    prix = item.get('prix_unitaire')
                    if prix is None:
                        prix = produit.prix_actif
                        if prix is None:
                            raise serializers.ValidationError(f"Aucun prix actif défini pour le produit '{produit.nom}'.")

                    prix_achat = item.get('prix_achat')
                    if prix_achat is None:
                        prev_prices = existing_prix_achat.get(produit.id)
                        if prev_prices:
                            prix_achat = prev_prices.pop(0)
                        else:
                            prix_achat = produit.prix_achat

                    item_fournisseur_id = item.get('fournisseur_id')
                    if item_fournisseur_id is None and instance.fournisseur:
                        item_fournisseur = instance.fournisseur
                    elif item_fournisseur_id:
                        item_fournisseur = Fournisseur.objects.filter(id=item_fournisseur_id).first()
                    else:
                        item_fournisseur = None

                    item_num = item.get('numero_commande_fournisseur')
                    if item_num is None and 'numero_commande' in item:
                        item_num = item.get('numero_commande')
                    if not item_num and instance.numero_commande_fournisseur:
                        item_num = instance.numero_commande_fournisseur
                    if isinstance(item_num, str):
                        item_num = item_num.strip() or None

                    line_gross = Decimal(item['quantite']) * Decimal(str(prix))
                    l_type, l_val, l_montant = compute_discount(
                        line_gross,
                        item.get('remise_type', 'none'),
                        item.get('remise_valeur', Decimal('0.00')),
                        field_label=f"remise article '{produit.nom}'",
                    )
                    order_subtotal += max(Decimal('0.00'), line_gross - l_montant)

                    Commande.objects.create(
                        vente=instance,
                        produit=produit,
                        fournisseur=item_fournisseur,
                        numero_commande_fournisseur=item_num,
                        quantite=item['quantite'],
                        prix_unitaire=prix,
                        prix_achat=prix_achat,
                        remise_type=l_type,
                        remise_valeur=l_val,
                        remise_montant=l_montant,
                        date=instance.date
                    )

                if discount_sent:
                    target_type = validated_data.get('remise_type', instance.remise_type) if remise_type_sent else instance.remise_type
                    if target_type == 'none':
                        target_val = Decimal('0.00')
                    elif remise_valeur_sent:
                        target_val = validated_data.get('remise_valeur', Decimal('0.00'))
                    else:
                        target_val = instance.remise_valeur
                    v_type, v_val, v_montant = compute_discount(
                        order_subtotal, target_type, target_val, field_label='remise commande'
                    )
                else:
                    v_type, v_val, v_montant = _recompute_existing_discount_clamped(
                        order_subtotal, instance.remise_type, instance.remise_valeur
                    )
                instance.remise_type = v_type
                instance.remise_valeur = v_val
                instance.remise_montant = v_montant
            elif discount_sent:
                order_subtotal = instance.sous_total
                target_type = validated_data.get('remise_type', instance.remise_type) if remise_type_sent else instance.remise_type
                if target_type == 'none':
                    target_val = Decimal('0.00')
                elif remise_valeur_sent:
                    target_val = validated_data.get('remise_valeur', Decimal('0.00'))
                else:
                    target_val = instance.remise_valeur
                v_type, v_val, v_montant = compute_discount(
                    order_subtotal, target_type, target_val, field_label='remise commande'
                )
                instance.remise_type = v_type
                instance.remise_valeur = v_val
                instance.remise_montant = v_montant

            instance.save()

        return instance


class MediaBuyerCommissionSerializer(serializers.ModelSerializer):
    provenances_details = ProvenanceSerializer(source='provenances', many=True, read_only=True)
    provenances = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Provenance.objects.all(),
        required=False
    )

    class Meta:
        model = MediaBuyerCommission
        fields = [
            'id', 'cout_pub', 'regle_ca', 'regle_benefice', 'seuil_marge',
            'base_recouvrement', 'provenances', 'provenances_details',
            'is_active', 'created_at', 'updated_at'
        ]


class CommunityManagerCommissionSerializer(serializers.ModelSerializer):
    provenances_details = ProvenanceSerializer(source='provenances', many=True, read_only=True)
    provenances = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Provenance.objects.all(),
        required=False
    )
    date_fin = serializers.DateField(required=False, allow_null=True)

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
        else:
            data = dict(data)
        if data.get('date_fin') == '':
            data['date_fin'] = None
        return super().to_internal_value(data)

    class Meta:
        model = CommunityManagerCommission
        fields = [
            'id', 'nom', 'taux_commission', 'date_debut', 'date_fin', 'provenances',
            'provenances_details', 'is_active', 'notes', 'created_at', 'updated_at'
        ]

    def validate(self, attrs):
        date_debut = attrs.get('date_debut', getattr(self.instance, 'date_debut', None))
        date_fin = attrs.get('date_fin', getattr(self.instance, 'date_fin', None))
        is_active = attrs.get('is_active', getattr(self.instance, 'is_active', True))

        if date_debut and date_fin and date_fin < date_debut:
            raise serializers.ValidationError({
                'date_fin': "La date de fin doit être postérieure ou égale à la date de début."
            })

        if is_active and date_debut:
            others = CommunityManagerCommission.objects.filter(is_active=True)
            if self.instance and self.instance.pk:
                others = others.exclude(pk=self.instance.pk)

            for other in others:
                other_start = other.date_debut
                other_end = other.date_fin
                overlaps = (
                    (date_fin is None or other_start <= date_fin)
                    and (other_end is None or date_debut <= other_end)
                )
                if overlaps:
                    other_label = other.nom or f"Règle #{other.id}"
                    other_start_str = other_start.strftime('%d/%m/%Y')
                    other_end_str = other_end.strftime('%d/%m/%Y') if other_end else "en cours (sans fin)"
                    raise serializers.ValidationError({
                        'date_debut': (
                            f"Chevauchement de période avec la règle active « {other_label} » "
                            f"(du {other_start_str} au {other_end_str}). "
                            "Définissez d'abord une date de fin sur l'ancienne règle ou ajustez les dates."
                        )
                    })

        return attrs

