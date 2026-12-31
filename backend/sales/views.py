import sqlite3
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from django.conf import settings
from django.utils import timezone
from rest_framework import viewsets, permissions, status, exceptions
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Sum, Count, F, DecimalField, ExpressionWrapper, Q, Prefetch, OuterRef, Subquery, Value, Case, When
from django.db.models.functions import TruncDate, Coalesce
from .models import MethodePaiement, Fournisseur, Vente, Commande, MediaBuyerCommission, CommunityManagerCommission
from .cm_utils import ensure_default_cm_rule, get_primary_cm_rule, compute_cm_commissions
from .serializers import (
    MethodePaiementSerializer,
    FournisseurSerializer,
    VenteSerializer,
    VenteCreateSerializer,
    MediaBuyerCommissionSerializer,
    CommunityManagerCommissionSerializer,
)
from accounts.models import Utilisateur
from clients.models import Provenance


def _is_sales_admin(user):
    return bool(
        user and (
            user.is_staff or
            user.is_superuser or
            (user.role and user.role.point >= 50) or
            (user.role and user.role.nom == 'admin')
        )
    )


class IsSalesAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return _is_sales_admin(request.user)


class MethodePaiementViewSet(viewsets.ModelViewSet):
    queryset = MethodePaiement.objects.all().prefetch_related('ventes')
    serializer_class = MethodePaiementSerializer
    permission_classes = [IsSalesAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        status_param = self.request.query_params.get('status')

        if search:
            search = search.strip()
            qs = qs.filter(Q(label__icontains=search) | Q(details__icontains=search))

        if status_param == 'active':
            qs = qs.filter(is_active=True)
        elif status_param == 'inactive':
            qs = qs.filter(is_active=False)

        return qs.order_by('-is_active', 'label')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        ventes_count = instance.ventes.count()
        if ventes_count > 0:
            return Response(
                {
                    'error': f"Impossible de supprimer « {instance.label} » car elle est rattachée à {ventes_count} vente(s). Vous pouvez la désactiver à la place."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        instance = self.get_object()
        instance.is_active = not instance.is_active
        instance.save(update_fields=['is_active'])
        return Response(self.get_serializer(instance).data)


class FournisseurViewSet(viewsets.ModelViewSet):
    queryset = Fournisseur.objects.all().prefetch_related('ventes')
    serializer_class = FournisseurSerializer
    permission_classes = [IsSalesAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        status_param = self.request.query_params.get('status')

        if search:
            search = search.strip()
            qs = qs.filter(
                Q(nom__icontains=search) |
                Q(contact__icontains=search) |
                Q(site_web__icontains=search) |
                Q(notes__icontains=search)
            )

        if status_param == 'active':
            qs = qs.filter(is_active=True)
        elif status_param == 'inactive':
            qs = qs.filter(is_active=False)

        return qs.order_by('-is_active', 'nom')

    def _resolve_merge_target(self, source, raw_target_id):
        if raw_target_id is None or str(raw_target_id).strip() == '' or isinstance(raw_target_id, bool):
            return None, "Veuillez spécifier un fournisseur cible valide (target_id)."
        try:
            target_id = int(str(raw_target_id).strip())
        except (TypeError, ValueError):
            return None, "L'identifiant du fournisseur cible est invalide."
        if target_id == source.id:
            return None, "Impossible de fusionner un fournisseur avec lui-même."
        target = Fournisseur.objects.filter(pk=target_id).first()
        if not target:
            return None, "Fournisseur cible introuvable."
        return target, None

    def _merge_fournisseur_into(self, source, target):
        with transaction.atomic():
            reassigned_ventes = Vente.objects.filter(fournisseur=source).update(fournisseur=target)
            reassigned_commandes = Commande.objects.filter(fournisseur=source).update(fournisseur=target)

            updated_fields = []
            for field in ('contact', 'site_web', 'notes'):
                target_val = getattr(target, field)
                source_val = getattr(source, field)
                if (not target_val or not str(target_val).strip()) and (source_val and str(source_val).strip()):
                    setattr(target, field, source_val)
                    updated_fields.append(field)
            if updated_fields:
                target.save(update_fields=updated_fields)

            source.delete()
        return reassigned_ventes, reassigned_commandes

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        reassign_to = request.query_params.get('reassign_to')
        if reassign_to is None and isinstance(request.data, dict):
            reassign_to = request.data.get('reassign_to')

        if reassign_to is not None and str(reassign_to).strip() != '':
            target, err = self._resolve_merge_target(instance, reassign_to)
            if err:
                return Response({'error': err}, status=status.HTTP_400_BAD_REQUEST)
            self._merge_fournisseur_into(instance, target)
            return Response(status=status.HTTP_204_NO_CONTENT)

        ventes_count = Vente.objects.filter(
            Q(fournisseur=instance) | Q(commandes__fournisseur=instance)
        ).distinct().count()
        if ventes_count > 0:
            return Response(
                {
                    'error': (
                        f"Impossible de supprimer le fournisseur « {instance.nom} » car il est rattaché à {ventes_count} vente(s). "
                        "Vous pouvez le fusionner/réassigner vers un autre fournisseur ou le désactiver à la place."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='merge')
    def merge(self, request, pk=None):
        source = self.get_object()
        target_id = request.data.get('target_id') if isinstance(request.data, dict) else None
        target, err = self._resolve_merge_target(source, target_id)
        if err:
            return Response({'error': err}, status=status.HTTP_400_BAD_REQUEST)

        source_nom = source.nom
        reassigned_ventes, reassigned_commandes = self._merge_fournisseur_into(source, target)
        return Response(
            {
                'status': 'success',
                'message': f"« {source_nom} » a été fusionné vers « {target.nom} ».",
                'merged_into': FournisseurSerializer(target).data,
                'reassigned_ventes': reassigned_ventes,
                'reassigned_commandes': reassigned_commandes,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        instance = self.get_object()
        instance.is_active = not instance.is_active
        instance.save(update_fields=['is_active'])
        return Response(self.get_serializer(instance).data)


class CommunityManagerCommissionConfigView(APIView):
    """
    Gestion de la configuration de commission pour la Gestionnaire de Communauté (CM).
    - GET : retourne la règle active principale (ou toutes les règles si ?all=1).
    - POST : crée une nouvelle règle CM (en conservant les anciennes en historique).
    - PUT / PATCH : met à jour la règle ciblée (par `id` dans le body ou la règle principale).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, rule_id=None):
        ensure_default_cm_rule()
        if rule_id:
            return CommunityManagerCommission.objects.filter(pk=rule_id).first()
        return get_primary_cm_rule()

    def get(self, request):
        ensure_default_cm_rule()
        if request.query_params.get('all') in ('1', 'true', 'yes'):
            rules = CommunityManagerCommission.objects.prefetch_related('provenances').order_by('-date_debut', '-id')
            serializer = CommunityManagerCommissionSerializer(rules, many=True)
            return Response(serializer.data)
        config = self.get_object()
        serializer = CommunityManagerCommissionSerializer(config)
        return Response(serializer.data)

    def post(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut ajouter une règle de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = CommunityManagerCommissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def put(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut modifier la configuration de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        rule_id = request.data.get('id')
        config = self.get_object(rule_id=rule_id)
        if not config:
            return Response({"error": "Règle CM introuvable."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CommunityManagerCommissionSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        return self.put(request)


class CommunityManagerCommissionRuleListCreateView(APIView):
    """
    Liste toutes les règles CM (historique complet) et permet d'en créer une nouvelle.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        ensure_default_cm_rule()
        rules = CommunityManagerCommission.objects.prefetch_related('provenances').order_by('-date_debut', '-id')
        serializer = CommunityManagerCommissionSerializer(rules, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut créer une règle de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = CommunityManagerCommissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommunityManagerCommissionRuleDetailView(APIView):
    """
    Récupère, modifie ou supprime une règle CM spécifique par son ID.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_rule(self, pk):
        return CommunityManagerCommission.objects.prefetch_related('provenances').filter(pk=pk).first()

    def get(self, request, pk):
        rule = self.get_rule(pk)
        if not rule:
            return Response({"error": "Règle CM introuvable."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CommunityManagerCommissionSerializer(rule)
        return Response(serializer.data)

    def put(self, request, pk):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut modifier une règle de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        rule = self.get_rule(pk)
        if not rule:
            return Response({"error": "Règle CM introuvable."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CommunityManagerCommissionSerializer(rule, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut supprimer une règle de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        rule = self.get_rule(pk)
        if not rule:
            return Response({"error": "Règle CM introuvable."}, status=status.HTTP_404_NOT_FOUND)
        rule.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)



def parse_id_list(query_params, *keys):
    """
    Parses comma-separated strings or repeated query parameters into a list of unique integers.
    Supports both singular and plural parameter names (e.g., 'provenance', 'provenances').
    """
    raw_values = []
    for k in keys:
        raw_values.extend(query_params.getlist(k))
    ids = []
    for item in raw_values:
        if not item:
            continue
        for part in str(item).split(','):
            part = part.strip()
            if part.isdigit():
                ids.append(int(part))
    return list(dict.fromkeys(ids))


def _parse_decimal_param(raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        value = Decimal(s)
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not value.is_finite():
        return None
    return value


def _annotate_vente_total(qs):
    total_field = DecimalField(max_digits=14, decimal_places=2)
    zero = Value(Decimal('0.00'), output_field=total_field)
    line_net_expr = ExpressionWrapper(
        F('quantite') * F('prix_unitaire') - Coalesce(F('remise_montant'), zero, output_field=total_field),
        output_field=total_field,
    )
    total_subquery = (
        Commande.objects.filter(vente_id=OuterRef('pk'))
        .values('vente_id')
        .annotate(s=Sum(line_net_expr, output_field=total_field))
        .values('s')
    )
    lines_total = Coalesce(
        Subquery(total_subquery, output_field=total_field),
        zero,
        output_field=total_field,
    )
    vente_remise = Coalesce(F('remise_montant'), zero, output_field=total_field)
    net_total_expr = ExpressionWrapper(lines_total - vente_remise, output_field=total_field)
    return qs.annotate(
        _net_total_raw=net_total_expr,
    ).annotate(
        total_calc=Case(
            When(_net_total_raw__lt=Decimal('0.00'), then=zero),
            default=F('_net_total_raw'),
            output_field=total_field,
        )
    )


class VenteViewSet(viewsets.ModelViewSet):
    queryset = Vente.objects.all().select_related(
        'client', 'client__provenance', 'user_affilie', 'user_affilie__role', 'methode_paiement', 'fournisseur'
    ).prefetch_related(
        Prefetch(
            'commandes',
            queryset=Commande.objects.select_related('produit', 'fournisseur').prefetch_related('produit__activations')
        )
    )
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return VenteCreateSerializer
        return VenteSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        
        # Filtres multi-critères
        date_debut = self.request.query_params.get('date_debut')
        date_fin = self.request.query_params.get('date_fin')
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        montant_min = self.request.query_params.get('montant_min')
        montant_max = self.request.query_params.get('montant_max')

        vendeur_ids = parse_id_list(self.request.query_params, 'vendeur', 'vendeurs', 'user_affilie')
        methode_ids = parse_id_list(self.request.query_params, 'methode_paiement', 'methodes_paiement')
        client_ids = parse_id_list(self.request.query_params, 'client', 'clients')
        provenance_ids = parse_id_list(self.request.query_params, 'provenance', 'provenances')
        produit_ids = parse_id_list(self.request.query_params, 'produit', 'produits')
        fournisseur_ids = parse_id_list(self.request.query_params, 'fournisseur', 'fournisseurs')

        if date_debut and date_fin and date_debut > date_fin:
            date_debut, date_fin = date_fin, date_debut

        if date_debut:
            qs = qs.filter(date__date__gte=date_debut)
        if date_fin:
            qs = qs.filter(date__date__lte=date_fin)
        if vendeur_ids:
            qs = qs.filter(user_affilie_id__in=vendeur_ids)
        if methode_ids:
            qs = qs.filter(methode_paiement_id__in=methode_ids)
        if client_ids:
            qs = qs.filter(client_id__in=client_ids)
        if provenance_ids:
            qs = qs.filter(client__provenance_id__in=provenance_ids)
        if produit_ids:
            qs = qs.filter(commandes__produit_id__in=produit_ids).distinct()
        if fournisseur_ids:
            qs = qs.filter(
                Q(fournisseur_id__in=fournisseur_ids) |
                Q(commandes__fournisseur_id__in=fournisseur_ids)
            ).distinct()
        min_val = _parse_decimal_param(montant_min)
        max_val = _parse_decimal_param(montant_max)
        ordering = self.request.query_params.get('ordering')

        if min_val is not None or max_val is not None or ordering in ('total', '-total'):
            qs = _annotate_vente_total(qs)
        if min_val is not None:
            qs = qs.filter(total_calc__gte=min_val)
        if max_val is not None:
            qs = qs.filter(total_calc__lte=max_val)
        if search:
            search = search.strip()
            qs = qs.filter(
                Q(client__nom__icontains=search) |
                Q(client__numero__icontains=search) |
                Q(client__provenance__label__icontains=search) |
                Q(fournisseur__nom__icontains=search) |
                Q(numero_commande_fournisseur__icontains=search) |
                Q(commandes__fournisseur__nom__icontains=search) |
                Q(commandes__numero_commande_fournisseur__icontains=search) |
                Q(id__icontains=search)
            ).distinct()

        if ordering:
            ordering_map = {
                'total': 'total_calc',
                '-total': '-total_calc',
            }
            allowed = [
                'date', '-date',
                'total', '-total',
                'id', '-id',
                'client__nom', '-client__nom',
                'client__provenance__label', '-client__provenance__label',
                'user_affilie__nom', '-user_affilie__nom',
                'user_affilie__prenom', '-user_affilie__prenom',
                'methode_paiement__label', '-methode_paiement__label',
                'fournisseur__nom', '-fournisseur__nom',
                'numero_commande_fournisseur', '-numero_commande_fournisseur'
            ]
            if ordering in allowed:
                return qs.order_by(ordering_map.get(ordering, ordering))

        return qs.order_by('-date')

    def create(self, request, *args, **kwargs):
        user = request.user
        is_admin = (
            user.is_staff or 
            user.is_superuser or 
            (user.role and user.role.point >= 50) or 
            (user.role and user.role.nom == 'admin')
        )
        if not is_admin:
            return Response(
                {"error": "Permission refusée. Seul un administrateur (niveau 50) peut enregistrer de nouvelles ventes."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        vente = serializer.save()
        read_serializer = VenteSerializer(vente)
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        user = request.user
        instance = self.get_object()
        is_admin = (
            user.is_staff or 
            user.is_superuser or 
            (user.role and user.role.point >= 50) or 
            (user.role and user.role.nom == 'admin')
        )
        is_owner = (instance.user_affilie_id == user.id)
        if not (is_admin or is_owner):
            return Response(
                {"error": "Permission refusée. Seul un administrateur ou le vendeur affilié de cette vente peut la modifier."},
                status=status.HTTP_403_FORBIDDEN
            )

        partial = kwargs.pop('partial', False)
        serializer = self.get_serializer(instance, data=request.data, partial=partial, context={'request': request})
        serializer.is_valid(raise_exception=True)
        vente = serializer.save()
        read_serializer = VenteSerializer(vente)
        return Response(read_serializer.data)

    def destroy(self, request, *args, **kwargs):
        user = request.user
        is_admin = (
            user.is_staff or 
            user.is_superuser or 
            (user.role and user.role.point >= 50) or 
            (user.role and user.role.nom == 'admin')
        )
        if not is_admin:
            return Response(
                {"error": "Permission refusée. Seul un administrateur (niveau 50) peut supprimer des ventes."},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        is_admin = bool(
            user and (
                user.is_staff or 
                user.is_superuser or 
                (user.role and user.role.point >= 50) or 
                (user.role and user.role.nom == 'admin')
            )
        )
        is_cm = bool(
            user and (
                (user.role and user.role.nom in ('community_manager', 'cm', 'gestionnaire_communaute')) or
                (user.role and user.role.point == 20)
            )
        )

        # Filtres Dashboard multi-critères
        date_debut = request.query_params.get('date_debut')
        date_fin = request.query_params.get('date_fin')
        montant_min = request.query_params.get('montant_min')
        montant_max = request.query_params.get('montant_max')

        vendeur_ids = parse_id_list(request.query_params, 'vendeur', 'vendeurs', 'user_affilie')
        methode_ids = parse_id_list(request.query_params, 'methode_paiement', 'methodes_paiement')
        client_ids = parse_id_list(request.query_params, 'client', 'clients')
        provenance_ids = parse_id_list(request.query_params, 'provenance', 'provenances')
        produit_ids = parse_id_list(request.query_params, 'produit', 'produits')
        fournisseur_ids = parse_id_list(request.query_params, 'fournisseur', 'fournisseurs')

        ventes_qs = Vente.objects.all().prefetch_related('commandes__produit')
        commandes_qs = Commande.objects.select_related('produit', 'vente')

        if vendeur_ids:
            ventes_qs = ventes_qs.filter(user_affilie_id__in=vendeur_ids)
            commandes_qs = commandes_qs.filter(vente__user_affilie_id__in=vendeur_ids)
        if date_debut and date_fin and date_debut > date_fin:
            date_debut, date_fin = date_fin, date_debut

        if date_debut:
            ventes_qs = ventes_qs.filter(date__date__gte=date_debut)
            commandes_qs = commandes_qs.filter(vente__date__date__gte=date_debut)
        if date_fin:
            ventes_qs = ventes_qs.filter(date__date__lte=date_fin)
            commandes_qs = commandes_qs.filter(vente__date__date__lte=date_fin)
        if methode_ids:
            ventes_qs = ventes_qs.filter(methode_paiement_id__in=methode_ids)
            commandes_qs = commandes_qs.filter(vente__methode_paiement_id__in=methode_ids)
        if client_ids:
            ventes_qs = ventes_qs.filter(client_id__in=client_ids)
            commandes_qs = commandes_qs.filter(vente__client_id__in=client_ids)
        if provenance_ids:
            ventes_qs = ventes_qs.filter(client__provenance_id__in=provenance_ids)
            commandes_qs = commandes_qs.filter(vente__client__provenance_id__in=provenance_ids)
        if produit_ids:
            ventes_qs = ventes_qs.filter(commandes__produit_id__in=produit_ids).distinct()
            commandes_qs = commandes_qs.filter(produit_id__in=produit_ids)
        if fournisseur_ids:
            ventes_qs = ventes_qs.filter(
                Q(fournisseur_id__in=fournisseur_ids) |
                Q(commandes__fournisseur_id__in=fournisseur_ids)
            ).distinct()
            commandes_qs = commandes_qs.filter(
                Q(fournisseur_id__in=fournisseur_ids) |
                Q(vente__fournisseur_id__in=fournisseur_ids)
            )
        min_val = _parse_decimal_param(montant_min)
        max_val = _parse_decimal_param(montant_max)
        if min_val is not None or max_val is not None:
            ventes_qs = _annotate_vente_total(ventes_qs)
            if min_val is not None:
                ventes_qs = ventes_qs.filter(total_calc__gte=min_val)
            if max_val is not None:
                ventes_qs = ventes_qs.filter(total_calc__lte=max_val)
            commandes_qs = commandes_qs.filter(vente_id__in=ventes_qs.values('id'))

        # 1. Total KPI
        total_ventes = ventes_qs.count()

        ca_total = 0.0
        marge_nette = 0.0
        quantite_totale = 0
        line_remises = 0.0
        filtered_st_by_vente = {}

        for cmd in commandes_qs:
            st = float(cmd.sous_total)
            cout = float(cmd.quantite * cmd.prix_achat)
            ca_total += st
            marge_nette += (st - cout)
            quantite_totale += cmd.quantite
            line_remises += float(cmd.remise_montant or 0)
            filtered_st_by_vente[cmd.vente_id] = filtered_st_by_vente.get(cmd.vente_id, 0.0) + st

        order_remises = 0.0
        vendor_order_remises = {}
        for vente in ventes_qs.filter(remise_montant__gt=0):
            v_rem = float(vente.remise_montant or 0)
            if not produit_ids:
                alloc = v_rem
            else:
                full_st = sum(float(c.sous_total) for c in vente.commandes.all())
                filt_st = filtered_st_by_vente.get(vente.id, 0.0)
                alloc = v_rem * (filt_st / full_st) if full_st > 0 else 0.0
            order_remises += alloc
            ca_total -= alloc
            marge_nette -= alloc
            vendor_order_remises[vente.user_affilie_id] = vendor_order_remises.get(vente.user_affilie_id, 0.0) + alloc

        ca_total = round(max(0.0, ca_total), 2)
        marge_nette = round(marge_nette, 2)
        total_remises = round(line_remises + order_remises, 2)

        # 2. Évolution des ventes par jour
        evolution_ventes = (
            ventes_qs.annotate(jour=TruncDate('date'))
            .values('jour')
            .annotate(nb_ventes=Count('id'))
            .order_by('jour')
        )

        # 3. Répartition par méthode de paiement
        repartition_paiements = (
            ventes_qs.values('methode_paiement__label')
            .annotate(nb_ventes=Count('id'))
            .order_by('-nb_ventes')
        )

        # 4. Top 5 produits les plus vendus
        line_net_field = DecimalField(max_digits=14, decimal_places=2)
        top_produits = (
            commandes_qs.values('produit__id', 'produit__nom')
            .annotate(
                total_quantite=Sum('quantite'),
                total_ca=Sum(
                    ExpressionWrapper(
                        F('quantite') * F('prix_unitaire') - Coalesce(
                            F('remise_montant'),
                            Value(Decimal('0.00')),
                            output_field=line_net_field,
                        ),
                        output_field=line_net_field,
                    ),
                    output_field=line_net_field,
                )
            )
            .order_by('-total_quantite')[:5]
        )

        # 5. Classement des vendeurs
        vendeurs_qs = Utilisateur.objects.select_related('role').filter(is_active=True)
        if vendeur_ids:
            vendeurs_qs = vendeurs_qs.filter(id__in=vendeur_ids)

        ventes_par_vendeur = {}
        for cmd in commandes_qs:
            v_id = cmd.vente.user_affilie_id
            if v_id not in ventes_par_vendeur:
                ventes_par_vendeur[v_id] = {'vente_ids': set(), 'ca': 0.0}
            ventes_par_vendeur[v_id]['vente_ids'].add(cmd.vente_id)
            ventes_par_vendeur[v_id]['ca'] += float(cmd.sous_total)

        for v_id, rem_alloc in vendor_order_remises.items():
            if v_id in ventes_par_vendeur:
                ventes_par_vendeur[v_id]['ca'] = max(0.0, round(ventes_par_vendeur[v_id]['ca'] - rem_alloc, 2))

        classement_vendeurs = []
        for v in vendeurs_qs:
            v_stats = ventes_par_vendeur.get(v.id, {'vente_ids': set(), 'ca': 0.0})
            pts = v.role.point if v.role else 0
            classement_vendeurs.append({
                'id': v.id,
                'nom_complet': f"{v.prenom} {v.nom}",
                'email': v.email,
                'role': v.role.label if v.role else 'Sans rôle',
                'points': pts,
                'nombre_ventes': len(v_stats['vente_ids']),
                'chiffre_affaires': round(v_stats['ca'], 2)
            })

        classement_vendeurs.sort(key=lambda x: (x['chiffre_affaires'], x['points'], x['nombre_ventes']), reverse=True)

        # 6. Commission Media Buyer
        mb_config = MediaBuyerCommission.objects.filter(is_active=True).first()
        if not mb_config:
            mb_config = MediaBuyerCommission.objects.create(
                cout_pub=Decimal('0.00'),
                regle_ca=Decimal('10.00'),
                regle_benefice=Decimal('30.00'),
                seuil_marge=Decimal('40.00'),
                base_recouvrement='benefice'
            )
            fb_wa = Provenance.objects.filter(label__iregex=r'(facebook|whatsapp)')
            if fb_wa.exists():
                mb_config.provenances.set(fb_wa)

        eligible_prov_ids = list(mb_config.provenances.values_list('id', flat=True))

        # Fin du Media Buyer à partir du 1er octobre 2026
        mb_end_date = timezone.make_aware(datetime(2026, 10, 1, 0, 0, 0))

        if provenance_ids:
            chosen_mb_provs = [pid for pid in provenance_ids if pid in eligible_prov_ids]
            if chosen_mb_provs:
                mb_commandes = commandes_qs.filter(
                    vente__client__provenance_id__in=chosen_mb_provs,
                    date__lt=mb_end_date
                )
            else:
                mb_commandes = Commande.objects.none()
        else:
            mb_commandes = commandes_qs.filter(
                vente__client__provenance_id__in=eligible_prov_ids,
                date__lt=mb_end_date
            )
        mb_commandes = mb_commandes.order_by('date', 'id')

        ca_eligible = 0.0
        benefice_eligible = 0.0
        nb_articles_eligible = 0

        # Commissions effectives (uniquement sur ce qui dépasse le coût pub)
        comm_regle_ca = 0.0
        comm_regle_benefice = 0.0
        ca_marge_haute_commissionnee = 0.0
        benefice_marge_basse_commissionnee = 0.0

        # Commission brute théorique (ce qui aurait été généré sans déduction de pub)
        commission_brute_totale = 0.0

        seuil_marge_val = float(mb_config.seuil_marge)
        pct_ca = float(mb_config.regle_ca) / 100.0
        pct_benefice = float(mb_config.regle_benefice) / 100.0
        cout_pub_val = float(mb_config.cout_pub)

        # Suivi de l'amortissement chronologique du coût publicitaire
        cumul_recouvrement = 0.0

        for cmd in mb_commandes:
            ca_l = float(cmd.sous_total)
            cout_l = float(cmd.quantite * cmd.prix_achat)
            benef_l = ca_l - cout_l

            ca_eligible += ca_l
            benefice_eligible += benef_l
            nb_articles_eligible += cmd.quantite

            taux_marge = (benef_l / ca_l * 100.0) if ca_l > 0 else 0.0
            is_haute_marge = (taux_marge > seuil_marge_val)

            # Calcul brut théorique
            if is_haute_marge:
                c_brut = ca_l * pct_ca
            else:
                c_brut = max(0.0, benef_l) * pct_benefice
            commission_brute_totale += c_brut

            # Montant de cette ligne servant à amortir le coût pub
            val_recouvrement = benef_l if mb_config.base_recouvrement == 'benefice' else ca_l

            if cout_pub_val <= 0:
                # Pas de coût pub -> 100% de la ligne est commissionnable
                ratio_surplus = 1.0
            else:
                cumul_avant = cumul_recouvrement
                cumul_apres = cumul_avant + max(0.0, val_recouvrement)
                cumul_recouvrement = cumul_apres

                if cumul_apres <= cout_pub_val:
                    # Intégralement dans la tranche d'amortissement de la pub
                    ratio_surplus = 0.0
                elif cumul_avant >= cout_pub_val:
                    # Entièrement au-delà du seuil de pub
                    ratio_surplus = 1.0
                else:
                    # Ligne charnière qui franchit le seuil
                    surplus = cumul_apres - cout_pub_val
                    ratio_surplus = (surplus / val_recouvrement) if val_recouvrement > 0 else 0.0
                    ratio_surplus = max(0.0, min(1.0, ratio_surplus))

            # Application de la commission sur la portion excédentaire (surplus)
            if ratio_surplus > 0:
                if is_haute_marge:
                    base_ca_part = ca_l * ratio_surplus
                    c = base_ca_part * pct_ca
                    comm_regle_ca += c
                    ca_marge_haute_commissionnee += base_ca_part
                else:
                    base_benef_part = max(0.0, benef_l) * ratio_surplus
                    c = base_benef_part * pct_benefice
                    comm_regle_benefice += c
                    benefice_marge_basse_commissionnee += base_benef_part

        commission_due = comm_regle_ca + comm_regle_benefice
        recouvrement_actuel = benefice_eligible if mb_config.base_recouvrement == 'benefice' else ca_eligible

        if cout_pub_val <= 0:
            seuil_atteint = True
            progression_recouvrement = 100.0
            reste_a_recouvrir = 0.0
        else:
            seuil_atteint = recouvrement_actuel >= cout_pub_val
            progression_recouvrement = min(100.0, round((recouvrement_actuel / cout_pub_val) * 100.0, 1))
            reste_a_recouvrir = max(0.0, cout_pub_val - recouvrement_actuel)

        commission_media_buyer = {
            'config': {
                'id': mb_config.id,
                'cout_pub': cout_pub_val,
                'regle_ca': float(mb_config.regle_ca),
                'regle_benefice': float(mb_config.regle_benefice),
                'seuil_marge': seuil_marge_val,
                'base_recouvrement': mb_config.base_recouvrement,
                'provenances': list(mb_config.provenances.values('id', 'label')),
            },
            'statut': {
                'seuil_atteint': seuil_atteint,
                'cout_pub': cout_pub_val,
                'recouvrement_actuel': round(recouvrement_actuel, 2),
                'reste_a_recouvrir': round(reste_a_recouvrir, 2),
                'progression_recouvrement': progression_recouvrement,
                'base_recouvrement_label': "Bénéfice brut" if mb_config.base_recouvrement == 'benefice' else "Chiffre d'affaires",
            },
            'commission_due': round(commission_due, 2),
            'commission_brute_theorique': round(commission_brute_totale, 2),
            'ca_eligible': round(ca_eligible, 2),
            'benefice_eligible': round(benefice_eligible, 2),
            'nb_articles_eligible': nb_articles_eligible,
            'details': {
                'marge_haute': {
                    'description': f"> {seuil_marge_val}% marge",
                    'base_ca': round(ca_marge_haute_commissionnee, 2),
                    'taux': float(mb_config.regle_ca),
                    'commission': round(comm_regle_ca, 2),
                },
                'marge_basse': {
                    'description': f"<= {seuil_marge_val}% marge",
                    'base_benefice': round(benefice_marge_basse_commissionnee, 2),
                    'taux': float(mb_config.regle_benefice),
                    'commission': round(comm_regle_benefice, 2),
                }
            }
        }

        # 7. Commission Gestionnaire de Communauté (CM)
        # Applique automatiquement chaque règle CM active correspondant à la date (date_debut..date_fin) et aux canaux
        commission_cm_data = compute_cm_commissions(commandes_qs, include_details=True)

        comm_cm_val = commission_cm_data['commission_due']
        comm_mb_val = round(commission_due, 2)

        # Formule du Revenu Net : Marge Nette - Commission CM - Commission Media Buyer (Dépenses totalement supprimées)
        revenu_net = round(marge_nette - comm_cm_val - comm_mb_val, 2)
        taux_revenu_net = round((revenu_net / ca_total * 100.0), 2) if ca_total > 0 else 0.0

        admin_finance = None
        if is_admin:
            admin_finance = {
                'marge_nette': round(marge_nette, 2),
                'commission_cm': comm_cm_val,
                'commission_media_buyer': comm_mb_val,
                'revenu_net': revenu_net,
                'taux_revenu_net': taux_revenu_net,
            }

        # Adapter les KPIs généraux selon le rôle de l'utilisateur
        can_see_finance = is_admin or is_cm
        kpis_ca = commission_cm_data['ca_eligible'] if is_cm else ca_total
        kpis_marge = commission_cm_data['marge_eligible'] if is_cm else (marge_nette if is_admin else 0.0)
        kpis_ventes = commission_cm_data['nb_ventes'] if is_cm else total_ventes
        kpis_articles = commission_cm_data['nb_articles'] if is_cm else quantite_totale
        kpis_net = comm_cm_val if is_cm else (revenu_net if is_admin else 0.0)

        return Response({
            'kpis': {
                'chiffre_affaires': kpis_ca,
                'marge_nette': kpis_marge,
                'commission_cm': comm_cm_val if can_see_finance else 0.0,
                'commission_media_buyer': comm_mb_val if can_see_finance else 0.0,
                'revenu_net': kpis_net,
                'nombre_ventes': kpis_ventes,
                'quantite_totale': kpis_articles,
                'total_remises': total_remises,
            },
            'is_admin': is_admin,
            'is_cm': is_cm,
            'chiffre_affaires': ca_total,
            'total_remises': total_remises,
            'marge_nette': marge_nette if can_see_finance else 0.0,
            'commission_cm': commission_cm_data if can_see_finance else None,
            'commission_media_buyer': commission_media_buyer if can_see_finance else None,
            'revenu_net': revenu_net if is_admin else (comm_cm_val if is_cm else 0.0),
            'admin_finance': admin_finance,
            'nombre_ventes': total_ventes,
            'quantite_totale': quantite_totale,
            'evolution_ventes': list(evolution_ventes),
            'repartition_paiements': list(repartition_paiements),
            'top_produits': list(top_produits),
            'classement_vendeurs': classement_vendeurs,
        })


class MediaBuyerCommissionConfigView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        config = MediaBuyerCommission.objects.filter(is_active=True).first()
        if not config:
            config = MediaBuyerCommission.objects.create(
                cout_pub=Decimal('0.00'),
                regle_ca=Decimal('10.00'),
                regle_benefice=Decimal('30.00'),
                seuil_marge=Decimal('40.00'),
                base_recouvrement='benefice',
                is_active=True
            )
            fb_wa = Provenance.objects.filter(label__iregex=r'(facebook|whatsapp)')
            if fb_wa.exists():
                config.provenances.set(fb_wa)
        return config

    def get(self, request):
        config = self.get_object()
        serializer = MediaBuyerCommissionSerializer(config)
        return Response(serializer.data)

    def put(self, request):
        user = request.user
        is_admin = (
            user.is_staff or 
            user.is_superuser or 
            (user.role and user.role.point >= 50) or 
            (user.role and user.role.nom == 'admin')
        )
        if not is_admin:
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut modifier la configuration de commission."},
                status=status.HTTP_403_FORBIDDEN
            )
        config = self.get_object()
        serializer = MediaBuyerCommissionSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        return self.put(request)


class SyncDatabaseView(APIView):
    """
    Endpoint de synchronisation entre la base locale PostgreSQL et la base distante Neon.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Vérifie le statut de la connexion distante à Neon."""
        from django.db import connections
        has_remote = 'remote' in connections
        remote_ok = False
        if has_remote:
            try:
                with connections['remote'].cursor() as cursor:
                    cursor.execute("SELECT 1;")
                remote_ok = True
            except Exception:
                remote_ok = False

        return Response({
            "configured": has_remote,
            "connected": remote_ok,
            "message": "Base distante Neon accessible" if remote_ok else "Base distante non accessible"
        })

    def post(self, request):
        """
        Déclenche la synchronisation.
        direction: 'both' (défaut), 'pull' (Neon -> Local), 'push' (Local -> Neon)
        """
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut déclencher une synchronisation."},
                status=status.HTTP_403_FORBIDDEN
            )
        from django.db import connections
        from .management.commands.sync_db import sync_records

        direction = request.data.get('direction', 'both')
        if 'remote' not in connections:
            return Response(
                {"error": "La base distante Neon n'est pas configurée dans settings.DATABASES."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            results = {}
            if direction in ('pull', 'both'):
                results['pull'] = sync_records('remote', 'default')

            if direction in ('push', 'both'):
                results['push'] = sync_records('default', 'remote')

            total_synced = sum(results.get('pull', {}).values()) + sum(results.get('push', {}).values())

            return Response({
                "status": "success",
                "direction": direction,
                "message": f"Synchronisation réussie ! ({total_synced} objets synchronisés)",
                "details": results
            })
        except Exception as e:
            return Response({
                "status": "error",
                "message": f"Erreur lors de la synchronisation : {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GoogleSheetSyncView(APIView):
    """
    Gestion et déclenchement de la synchronisation vers Google Sheets (Marge nette - MB Commission).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.conf import settings
        from .google_sheets import calculate_month_financials

        webhook_url = getattr(settings, 'GOOGLE_SHEET_WEBHOOK_URL', '')
        now = timezone.now()
        financials = calculate_month_financials(now.year, now.month)

        masked_url = ""
        if webhook_url:
            if len(webhook_url) > 25:
                masked_url = webhook_url[:15] + "..." + webhook_url[-8:]
            else:
                masked_url = "***"

        return Response({
            "configured": bool(webhook_url),
            "webhook_url_configured": bool(webhook_url),
            "webhook_url_preview": masked_url,
            "current_month_label": now.strftime("%B %Y"),
            "financials": financials,
        })

    def post(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut synchroniser vers Google Sheets."},
                status=status.HTTP_403_FORBIDDEN
            )
        from .google_sheets import sync_month_to_google_sheet, sync_all_months

        year = request.data.get('year')
        month = request.data.get('month')

        if year and month:
            result = sync_month_to_google_sheet(year=int(year), month=int(month))
        else:
            start_month = int(request.data.get('start_month', 9))
            start_year = int(request.data.get('start_year', 2026))
            result = sync_all_months(start_year=start_year, start_month=start_month)

        http_status = status.HTTP_200_OK if result.get('status') == 'success' else status.HTTP_400_BAD_REQUEST
        return Response(result, status=http_status)


def _get_sqlite_path():
    db_conf = settings.DATABASES.get('default', {})
    if db_conf.get('ENGINE') != 'django.db.backends.sqlite3':
        return None
    raw_name = db_conf.get('NAME')
    if not raw_name:
        return None
    name_str = str(raw_name)
    if name_str == ':memory:' or name_str.startswith('file::memory:'):
        return None
    return Path(name_str)


def _get_backups_dir():
    return Path(settings.BASE_DIR) / 'backups'


class BackupDatabaseView(APIView):
    """
    Endpoint d'administration pour créer une sauvegarde atomique à chaud de la base SQLite.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut consulter les sauvegardes."},
                status=status.HTTP_403_FORBIDDEN,
            )

        src_path = _get_sqlite_path()
        backups_dir = _get_backups_dir()
        db_size_bytes = src_path.stat().st_size if (src_path and src_path.exists()) else None

        backup_files = []
        if backups_dir.exists() and backups_dir.is_dir():
            backup_files = sorted(
                (p for p in backups_dir.glob('*.sqlite3') if p.is_file()),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )

        last_backup = None
        if backup_files:
            latest = backup_files[0]
            latest_stat = latest.stat()
            last_backup = {
                'filename': latest.name,
                'size_bytes': latest_stat.st_size,
                'created_at': datetime.fromtimestamp(latest_stat.st_mtime, tz=dt_timezone.utc).isoformat(),
            }

        return Response({
            'is_sqlite': src_path is not None,
            'db_size_bytes': db_size_bytes,
            'backups_dir': str(backups_dir),
            'backup_count': len(backup_files),
            'last_backup': last_backup,
        })

    def post(self, request):
        if not _is_sales_admin(request.user):
            return Response(
                {"error": "Permission refusée. Seul un administrateur peut créer une sauvegarde."},
                status=status.HTTP_403_FORBIDDEN,
            )

        src_path = _get_sqlite_path()
        if src_path is None or not src_path.exists():
            return Response(
                {"error": "La sauvegarde SQLite directe n'est pas disponible (base non SQLite ou fichier introuvable)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        backups_dir = _get_backups_dir()
        backups_dir.mkdir(parents=True, exist_ok=True)

        timestamp = timezone.localtime(timezone.now()).strftime('%Y-%m-%d_%H%M%S')
        base_name = f"licence_pro_backup_{timestamp}"
        filename = f"{base_name}.sqlite3"
        dst_path = backups_dir / filename
        counter = 1
        while dst_path.exists():
            filename = f"{base_name}_{counter}.sqlite3"
            dst_path = backups_dir / filename
            counter += 1

        src = None
        dst = None
        backup_ok = False
        try:
            src = sqlite3.connect(str(src_path))
            dst = sqlite3.connect(str(dst_path))
            src.backup(dst)
            check_row = dst.execute("PRAGMA integrity_check").fetchone()
            if not check_row or str(check_row[0]).lower() != 'ok':
                detail = check_row[0] if check_row else "no result"
                raise sqlite3.DatabaseError(f"Vérification d'intégrité échouée : {detail}")
            backup_ok = True
        except Exception as exc:
            return Response(
                {"error": f"Échec de la sauvegarde : {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        finally:
            if dst is not None:
                dst.close()
            if src is not None:
                src.close()
            if not backup_ok and dst_path.exists():
                try:
                    dst_path.unlink()
                except OSError:
                    pass

        stat = dst_path.stat()
        created_at = datetime.fromtimestamp(stat.st_mtime, tz=dt_timezone.utc).isoformat()
        return Response(
            {
                'status': 'success',
                'filename': filename,
                'path': str(dst_path),
                'size_bytes': stat.st_size,
                'created_at': created_at,
                'message': f"Sauvegarde créée : {filename}",
            },
            status=status.HTTP_201_CREATED,
        )



