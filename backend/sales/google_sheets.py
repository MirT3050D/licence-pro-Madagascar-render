import logging
import threading
from datetime import datetime
from decimal import Decimal
import requests
from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone
from django.db.models import Sum

logger = logging.getLogger(__name__)


def calculate_month_financials(year=None, month=None):
    """
    Calcule pour un mois donné :
    - CA total
    - Marge nette (CA - Coût achat)
    - Commission Media Buyer due (si applicable < oct 2026)
    - Commission Gestionnaire de Communauté due (20% de la marge sur canaux éligibles à partir de date_debut)
    - Revenu Net éligible = Marge nette - Commission Media Buyer - Commission Gestionnaire de Communauté
    """
    from sales.models import Vente, Commande, MediaBuyerCommission, CommunityManagerCommission

    now = timezone.localtime()
    if year is None:
        year = now.year
    if month is None:
        month = now.month

    # Commandes du mois (basé sur la date de la vente pour cohérence avec DashboardView)
    commandes_mois = Commande.objects.filter(
        vente__date__year=year,
        vente__date__month=month
    ).select_related('produit', 'vente__client')

    ca_total = 0.0
    marge_nette = 0.0

    for cmd in commandes_mois:
        ca_l = float(cmd.sous_total)
        cout_l = float(cmd.quantite * cmd.prix_achat)
        ca_total += ca_l
        marge_nette += (ca_l - cout_l)

    order_remises = float(
        Vente.objects.filter(date__year=year, date__month=month)
        .aggregate(total=Sum('remise_montant'))['total'] or 0
    )
    ca_total = max(0.0, ca_total - order_remises)
    marge_nette -= order_remises

    # 1. Configuration Media Buyer (applicable uniquement avant octobre 2026)
    is_mb_applicable = (year < 2026) or (year == 2026 and month < 10)
    commission_due = 0.0

    if is_mb_applicable:
        mb_config = MediaBuyerCommission.objects.filter(is_active=True).first()
    else:
        mb_config = None

    if mb_config:
        eligible_prov_ids = list(mb_config.provenances.values_list('id', flat=True))
        if eligible_prov_ids:
            mb_commandes = commandes_mois.filter(
                vente__client__provenance_id__in=eligible_prov_ids
            ).order_by('date', 'id')
        else:
            mb_commandes = commandes_mois.order_by('date', 'id')

        seuil_marge_val = float(mb_config.seuil_marge)
        pct_ca = float(mb_config.regle_ca) / 100.0
        pct_benefice = float(mb_config.regle_benefice) / 100.0
        cout_pub_val = float(mb_config.cout_pub)

        cumul_recouvrement = 0.0
        comm_regle_ca = 0.0
        comm_regle_benefice = 0.0

        for cmd in mb_commandes:
            ca_l = float(cmd.sous_total)
            cout_l = float(cmd.quantite * cmd.prix_achat)
            benef_l = ca_l - cout_l

            val_recouvrement = benef_l if mb_config.base_recouvrement == 'benefice' else ca_l

            if cout_pub_val <= 0:
                ratio_surplus = 1.0
            else:
                cumul_avant = cumul_recouvrement
                cumul_apres = cumul_avant + max(0.0, val_recouvrement)
                cumul_recouvrement = cumul_apres

                if cumul_apres <= cout_pub_val:
                    ratio_surplus = 0.0
                elif cumul_avant >= cout_pub_val:
                    ratio_surplus = 1.0
                else:
                    surplus = cumul_apres - cout_pub_val
                    ratio_surplus = (surplus / val_recouvrement) if val_recouvrement > 0 else 0.0
                    ratio_surplus = max(0.0, min(1.0, ratio_surplus))

            taux_marge = (benef_l / ca_l * 100.0) if ca_l > 0 else 0.0
            is_haute_marge = (taux_marge > seuil_marge_val)

            if ratio_surplus > 0:
                if is_haute_marge:
                    base_ca_part = ca_l * ratio_surplus
                    comm_regle_ca += (base_ca_part * pct_ca)
                else:
                    base_benef_part = max(0.0, benef_l) * ratio_surplus
                    comm_regle_benefice += (base_benef_part * pct_benefice)

        commission_due = comm_regle_ca + comm_regle_benefice

    # 2. Configuration Gestionnaire de Communauté (CM) - Multi-règles historiques avec date_debut / date_fin
    from sales.cm_utils import compute_cm_commissions
    cm_result = compute_cm_commissions(commandes_mois, include_details=False)
    commission_cm = cm_result['commission_due']

    commission_due = round(commission_due, 2)
    commission_cm = round(commission_cm, 2)
    marge_nette = round(marge_nette, 2)
    ca_total = round(ca_total, 2)

    # Le revenu net envoyé à Google Sheet est la marge nette déduite des commissions (MB + CM)
    revenu_net = round(marge_nette - commission_due - commission_cm, 2)

    return {
        'year': year,
        'month': month,
        'ca_total': ca_total,
        'marge_nette': marge_nette,
        'commission_mb': commission_due,
        'commission_cm': commission_cm,
        'revenu_net': revenu_net,
    }


def sync_month_to_google_sheet(year=None, month=None, webhook_url=None):
    """
    Envoie le montant calculé (Marge - Commission MB - Commission CM) vers le Webhook Google Sheet.
    Format du mois : "October 2026" (nom complet en anglais du mois + année).
    """
    now = timezone.localtime()
    if year is None:
        year = now.year
    if month is None:
        month = now.month

    url = webhook_url or getattr(settings, 'GOOGLE_SHEET_WEBHOOK_URL', '')
    if not url:
        logger.warning("GOOGLE_SHEET_WEBHOOK_URL n'est pas configuré. Synchronisation ignorée.")
        return {'status': 'skipped', 'message': 'URL du webhook Google Sheet non configurée'}

    financials = calculate_month_financials(year=year, month=month)
    month_date = datetime(year, month, 1)
    month_name = month_date.strftime("%B %Y")  # Ex: "October 2026"

    payload = {
        'month': month_name,
        'amount': financials['revenu_net'],
        'date': now.strftime("%Y-%m-%d"),
        'description': 'Licence Pro Madagascar',
        'details': {
            'marge_nette': financials['marge_nette'],
            'commission_cm': financials['commission_cm'],
            'commission_mb': financials['commission_mb'],
            'ca_total': financials['ca_total']
        },
        'months': [
            {
                'month': month_name,
                'amount': financials['revenu_net'],
                'date': now.strftime("%Y-%m-%d"),
                'description': 'Licence Pro Madagascar'
            }
        ]
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        logger.info(f"Google Sheet Sync ({month_name}) : HTTP {response.status_code}")
        try:
            res_data = response.json()
        except Exception:
            res_data = {'raw': response.text}

        return {
            'status': 'success' if response.status_code in (200, 201, 302) else 'error',
            'http_code': response.status_code,
            'financials': financials,
            'sheet_response': res_data
        }
    except Exception as e:
        logger.error(f"Erreur lors de la synchronisation Google Sheet : {e}")
        return {
            'status': 'error',
            'message': str(e),
            'financials': financials
        }


def sync_all_months(start_year=2026, start_month=9, webhook_url=None):
    """
    Synchronise tous les mois commençant par un mois donné (par défaut septembre 2026)
    jusqu'au mois courant vers le Webhook Google Sheet en un seul lot (batch).
    """
    import calendar
    now = timezone.localtime()
    url = webhook_url or getattr(settings, 'GOOGLE_SHEET_WEBHOOK_URL', '')
    if not url:
        logger.warning("GOOGLE_SHEET_WEBHOOK_URL n'est pas configuré. Synchronisation ignorée.")
        return {'status': 'skipped', 'message': 'URL du webhook Google Sheet non configurée'}

    months_list = []
    curr_y = start_year
    curr_m = start_month
    while (curr_y < now.year) or (curr_y == now.year and curr_m <= now.month):
        months_list.append((curr_y, curr_m))
        curr_m += 1
        if curr_m > 12:
            curr_m = 1
            curr_y += 1

    payload_months = []
    all_financials = []

    for y, m in months_list:
        fin = calculate_month_financials(year=y, month=m)
        month_name = datetime(y, m, 1).strftime("%B %Y")

        if y == now.year and m == now.month:
            date_str = now.strftime("%Y-%m-%d")
        else:
            last_day = calendar.monthrange(y, m)[1]
            date_str = f"{y:04d}-{m:02d}-{last_day:02d}"

        payload_months.append({
            'month': month_name,
            'amount': fin['revenu_net'],
            'date': date_str,
            'description': 'Licence Pro Madagascar',
            'details': {
                'marge_nette': fin['marge_nette'],
                'commission_cm': fin['commission_cm'],
                'commission_mb': fin['commission_mb'],
                'ca_total': fin['ca_total']
            }
        })
        all_financials.append(fin)

    batch_payload = {
        'months': payload_months
    }

    try:
        response = requests.post(url, json=batch_payload, timeout=35)
        logger.info(f"Google Sheet Batch Sync ({len(payload_months)} mois) : HTTP {response.status_code}")
        try:
            res_data = response.json()
        except Exception:
            res_data = {'raw': response.text}

        return {
            'status': 'success' if response.status_code in (200, 201, 302) else 'error',
            'http_code': response.status_code,
            'synced_count': len(payload_months),
            'financials': all_financials,
            'sheet_response': res_data
        }
    except Exception as e:
        logger.error(f"Erreur lors de la synchronisation batch Google Sheet : {e}")
        return {
            'status': 'error',
            'message': str(e),
            'financials': all_financials
        }


_sync_timers = {}
_sync_lock = threading.Lock()


def _debounced_sync(year, month):
    try:
        close_old_connections()
        sync_month_to_google_sheet(year=year, month=month)
    finally:
        close_old_connections()
        with _sync_lock:
            _sync_timers.pop((year, month), None)


def trigger_async_sheet_sync(year=None, month=None, delay=1.0):
    """
    Déclenche la synchronisation en arrière-plan sans bloquer la requête en cours.
    Utilise un debounce de `delay` seconde(s) pour regrouper les rafales de signaux
    (ex: création d'une vente avec plusieurs lignes de commande).
    """
    now = timezone.localtime()
    y = year or now.year
    m = month or now.month

    with _sync_lock:
        existing = _sync_timers.get((y, m))
        if existing:
            try:
                existing.cancel()
            except Exception:
                pass
        timer = threading.Timer(delay, _debounced_sync, args=(y, m))
        timer.daemon = True
        _sync_timers[(y, m)] = timer
        timer.start()

