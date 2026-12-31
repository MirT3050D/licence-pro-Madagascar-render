from rest_framework import serializers
from django.db import transaction
from django.db.models import Q
from .models import MethodePaiement, Fournisseur, Vente, Commande, MediaBuyerCommission, CommunityManagerCommission
from clients.models import Client, Provenance
from catalog.models import Produit
from clients.serializers import ClientSerializer, ClientSimpleSerializer, ProvenanceSerializer
from accounts.models import Utilisateur
from accounts.serializers import UtilisateurSerializer, UtilisateurSimpleSerializer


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


class FournisseurSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fournisseur
        fields = ['id', 'nom', 'contact', 'site_web', 'notes', 'is_active']


class CommandeSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source='produit.nom', read_only=True)
    produit_prix_achat = serializers.DecimalField(source='prix_achat', max_digits=12, decimal_places=2, read_only=True)
    produit_image = serializers.CharField(source='produit.image', read_only=True)
    sous_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    fournisseur = FournisseurSimpleSerializer(read_only=True)
    fournisseur_id = serializers.IntegerField(source='fournisseur.id', read_only=True, allow_null=True)
    numero_commande = serializers.CharField(source='numero_commande_fournisseur', read_only=True)

    class Meta:
        model = Commande
        fields = [
            'id', 'produit', 'produit_nom', 'produit_prix_achat', 'prix_achat', 'produit_image',
            'fournisseur', 'fournisseur_id', 'numero_commande_fournisseur', 'numero_commande',
            'quantite', 'prix_unitaire', 'sous_total', 'date'
        ]


class CommandeItemInputSerializer(serializers.Serializer):
    produit_id = serializers.IntegerField()
    quantite = serializers.IntegerField(min_value=1, default=1)
    prix_unitaire = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    prix_achat = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    fournisseur_id = serializers.IntegerField(required=False, allow_null=True)
    numero_commande_fournisseur = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    numero_commande = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class VenteSerializer(serializers.ModelSerializer):
    client = ClientSimpleSerializer(read_only=True)
    user_affilie = UtilisateurSimpleSerializer(read_only=True)
    methode_paiement = MethodePaiementSimpleSerializer(read_only=True)
    fournisseur = FournisseurSimpleSerializer(read_only=True)
    commandes = CommandeSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    guides_activation = serializers.SerializerMethodField()
    numero_commande = serializers.CharField(source='numero_commande_fournisseur', read_only=True)

    class Meta:
        model = Vente
        fields = [
            'id', 'date', 'client', 'user_affilie', 'methode_paiement',
            'fournisseur', 'numero_commande_fournisseur', 'numero_commande',
            'commandes', 'total', 'guides_activation'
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

        with transaction.atomic():
            vente_kwargs = {
                'client': client,
                'user_affilie': user_affilie,
                'methode_paiement': methode,
                'fournisseur': fournisseur,
                'numero_commande_fournisseur': numero_cmd,
            }
            if sale_date:
                vente_kwargs['date'] = sale_date

            vente = Vente.objects.create(**vente_kwargs)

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

                Commande.objects.create(
                    vente=vente,
                    produit=produit,
                    fournisseur=item_fournisseur,
                    numero_commande_fournisseur=item_num,
                    quantite=item['quantite'],
                    prix_unitaire=prix,
                    prix_achat=prix_achat,
                    date=vente.date
                )

        return vente

    def update(self, instance, validated_data):
        user_affilie_id = validated_data.get('user_affilie_id')
        if user_affilie_id is not None:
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

        articles_data = validated_data.get('articles')

        with transaction.atomic():
            instance.save()

            if articles_data is not None:
                existing_prix_achat = {
                    cmd.produit_id: cmd.prix_achat
                    for cmd in instance.commandes.all()
                }
                instance.commandes.all().delete()
                for item in articles_data:
                    produit = Produit.objects.get(id=item['produit_id'])
                    prix = item.get('prix_unitaire')
                    if prix is None:
                        prix = produit.prix_actif
                        if prix is None:
                            raise serializers.ValidationError(f"Aucun prix actif défini pour le produit '{produit.nom}'.")

                    prix_achat = item.get('prix_achat')
                    if prix_achat is None:
                        prix_achat = existing_prix_achat.get(produit.id, produit.prix_achat)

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

                    Commande.objects.create(
                        vente=instance,
                        produit=produit,
                        fournisseur=item_fournisseur,
                        numero_commande_fournisseur=item_num,
                        quantite=item['quantite'],
                        prix_unitaire=prix,
                        prix_achat=prix_achat,
                        date=instance.date
                    )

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

