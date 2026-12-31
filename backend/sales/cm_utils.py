from decimal import Decimal
from django.utils import timezone
from clients.models import Provenance
from .models import CommunityManagerCommission


def ensure_default_cm_rule():
    """
    Crée une règle CM par défaut uniquement s'il n'existe aucune règle en base.
    Si des règles existent déjà (même inactives ou clôturées), on les conserve telles quelles.
    """
    if CommunityManagerCommission.objects.exists():
        return
    config = CommunityManagerCommission.objects.create(
        nom="Gestionnaire de Communauté",
        taux_commission=Decimal('20.00'),
        date_debut=timezone.now().date(),
        date_fin=None,
        is_active=True,
        notes="Commission 20% sur la marge pour la Gestionnaire de Communauté"
    )
    fb_wa = Provenance.objects.filter(label__iregex=r'(facebook|whatsapp|reseaux|instagram|tiktok)')
    if fb_wa.exists():
        config.provenances.set(fb_wa)


def serialize_cm_rule_summary(rule):
    return {
        'id': rule.id,
        'nom': rule.nom or f"Règle CM #{rule.id}",
        'taux_commission': float(rule.taux_commission),
        'date_debut': rule.date_debut.isoformat() if rule.date_debut else None,
        'date_fin': rule.date_fin.isoformat() if rule.date_fin else None,
        'provenances': list(rule.provenances.values('id', 'label')),
        'is_active': rule.is_active,
        'notes': rule.notes or '',
    }


def get_primary_cm_rule(rules=None):
    """
    Retourne la règle CM principale à afficher par défaut :
    1. La règle active couvrant la date d'aujourd'hui
    2. Sinon la règle active la plus récente (par date_debut)
    3. Sinon la règle la plus récente toutes règles confondues
    """
    if rules is None:
        rules = list(CommunityManagerCommission.objects.prefetch_related('provenances').order_by('-date_debut', '-id'))
    if not rules:
        return None

    today = timezone.localdate()
    active_rules = [r for r in rules if r.is_active]

    for r in active_rules:
        if r.applies_to_date(today):
            return r

    if active_rules:
        return active_rules[0]

    return rules[0]


def compute_cm_commissions(commandes_qs, include_details=True):
    """
    Calcule les commissions Gestionnaire de Communauté (CM) sur un queryset de Commandes,
    en appliquant automatiquement pour chaque commande la règle CM active correspondant à sa date
    (date_debut <= date_commande <= date_fin) et à ses provenances éligibles.
    """
    ensure_default_cm_rule()

    all_rules = list(
        CommunityManagerCommission.objects.prefetch_related('provenances').order_by('-date_debut', '-id')
    )
    active_rules = [r for r in all_rules if r.is_active]

    # Pré-calcul des métadonnées par règle active
    active_rule_meta = []
    rule_stats = {}
    for r in all_rules:
        rule_stats[r.id] = {
            'id': r.id,
            'nom': r.nom or f"Règle CM #{r.id}",
            'taux_commission': float(r.taux_commission),
            'date_debut': r.date_debut.isoformat() if r.date_debut else None,
            'date_fin': r.date_fin.isoformat() if r.date_fin else None,
            'provenances': list(r.provenances.values('id', 'label')),
            'is_active': r.is_active,
            'notes': r.notes or '',
            'commission_due': 0.0,
            'ca_eligible': 0.0,
            'marge_eligible': 0.0,
            'nb_articles': 0,
            'ventes_ids': set(),
        }

    for r in active_rules:
        active_rule_meta.append({
            'rule': r,
            'id': r.id,
            'nom': r.nom or f"Règle CM #{r.id}",
            'taux_pct': float(r.taux_commission),
            'taux': float(r.taux_commission) / 100.0,
            'date_debut': r.date_debut,
            'date_fin': r.date_fin,
            'prov_ids': set(r.provenances.values_list('id', flat=True)),
        })

    cm_ca_eligible = 0.0
    cm_marge_eligible = 0.0
    cm_commission_due = 0.0
    cm_articles_count = 0
    cm_ventes_ids = set()
    cm_details_lignes = []

    if active_rule_meta:
        qs = commandes_qs.select_related('produit', 'vente__client', 'vente__client__provenance').order_by('-date', '-id')
        for cmd in qs:
            if not cmd.date:
                continue
            cmd_date = timezone.localtime(cmd.date).date() if timezone.is_aware(cmd.date) else cmd.date.date()
            prov_id = (
                cmd.vente.client.provenance_id
                if cmd.vente and cmd.vente.client
                else None
            )

            matched_meta = None
            for meta in active_rule_meta:
                if cmd_date < meta['date_debut']:
                    continue
                if meta['date_fin'] is not None and cmd_date > meta['date_fin']:
                    continue
                if meta['prov_ids'] and prov_id not in meta['prov_ids']:
                    continue
                matched_meta = meta
                break

            if not matched_meta:
                continue

            ca_l = float(cmd.quantite * cmd.prix_unitaire)
            cout_l = float(cmd.quantite * cmd.prix_achat)
            marge_l = ca_l - cout_l
            comm_l = max(0.0, marge_l) * matched_meta['taux']

            cm_ca_eligible += ca_l
            cm_marge_eligible += marge_l
            cm_commission_due += comm_l
            cm_articles_count += cmd.quantite
            cm_ventes_ids.add(cmd.vente_id)

            rs = rule_stats[matched_meta['id']]
            rs['ca_eligible'] += ca_l
            rs['marge_eligible'] += marge_l
            rs['commission_due'] += comm_l
            rs['nb_articles'] += cmd.quantite
            rs['ventes_ids'].add(cmd.vente_id)

            if include_details:
                cm_details_lignes.append({
                    'id': cmd.id,
                    'vente_id': cmd.vente_id,
                    'date': cmd.date.strftime('%Y-%m-%d %H:%M') if cmd.date else None,
                    'client': cmd.vente.client.nom if cmd.vente and cmd.vente.client else "Client",
                    'provenance': (
                        cmd.vente.client.provenance.label
                        if cmd.vente and cmd.vente.client and cmd.vente.client.provenance
                        else "Direct"
                    ),
                    'produit': cmd.produit.nom if cmd.produit else "Produit",
                    'quantite': cmd.quantite,
                    'prix_unitaire': float(cmd.prix_unitaire),
                    'prix_achat': float(cmd.prix_achat),
                    'ca': round(ca_l, 2),
                    'marge': round(marge_l, 2),
                    'commission': round(comm_l, 2),
                    'rule_id': matched_meta['id'],
                    'rule_nom': matched_meta['nom'],
                    'taux': matched_meta['taux_pct'],
                })

    rules_list = []
    applied_rules = []
    for r in all_rules:
        rs = rule_stats[r.id]
        entry = {
            'id': rs['id'],
            'nom': rs['nom'],
            'taux_commission': rs['taux_commission'],
            'date_debut': rs['date_debut'],
            'date_fin': rs['date_fin'],
            'provenances': rs['provenances'],
            'is_active': rs['is_active'],
            'notes': rs['notes'],
            'commission_due': round(rs['commission_due'], 2),
            'ca_eligible': round(rs['ca_eligible'], 2),
            'marge_eligible': round(rs['marge_eligible'], 2),
            'nb_ventes': len(rs['ventes_ids']),
            'nb_articles': rs['nb_articles'],
        }
        rules_list.append(entry)
        if entry['nb_ventes'] > 0:
            applied_rules.append(entry)

    primary_rule = get_primary_cm_rule(all_rules)
    primary_config = serialize_cm_rule_summary(primary_rule) if primary_rule else None

    return {
        'config': primary_config,
        'rules': rules_list,
        'applied_rules': applied_rules,
        'commission_due': round(cm_commission_due, 2),
        'ca_eligible': round(cm_ca_eligible, 2),
        'marge_eligible': round(cm_marge_eligible, 2),
        'nb_ventes': len(cm_ventes_ids),
        'nb_articles': cm_articles_count,
        'taux': float(primary_rule.taux_commission) if primary_rule else 20.0,
        'details': cm_details_lignes[:100] if include_details else [],
    }
