import json
import logging
import os
import re
import threading
import unicodedata
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

logger = logging.getLogger(__name__)

_wallet_timer = None
_wallet_timer_lock = threading.Lock()
_wallet_write_lock = threading.Lock()


def normalize_wallet_code(label):
    """
    Normalise un libellé de méthode de paiement vers un code Wallet canonique.
    """
    if not label:
        return 'AUTRE'
    normalized = unicodedata.normalize('NFKD', str(label))
    ascii_text = ''.join(ch for ch in normalized if not unicodedata.combining(ch))
    lowered = ascii_text.lower()

    if 'mvola' in lowered or 'telma' in lowered:
        return 'MVOLA'
    if 'orange' in lowered:
        return 'ORANGE_MONEY'
    if 'airtel' in lowered:
        return 'AIRTEL_MONEY'
    if any(k in lowered for k in ('baobab', 'banque', 'carte', 'virement', 'mastercard')):
        return 'BAOBAB'
    if any(k in lowered for k in ('especes', 'espece', 'cash', 'main propre', 'liquide')):
        return 'CASH'

    cleaned = re.sub(r'[^A-Z0-9]+', '_', ascii_text.upper()).strip('_')
    return cleaned or 'AUTRE'


def _to_number(value):
    d = value if isinstance(value, Decimal) else Decimal(str(value))
    rounded = d.quantize(Decimal('0.01'))
    if rounded == rounded.to_integral_value():
        return int(rounded)
    return round(float(rounded), 2)


def build_wallet_benefits_payload(min_vente_id=None):
    """
    Construit le payload JSON v2 des ventes et bénéfices nets (en MGA) à partir des
    ventes en base (à partir de `min_vente_id` / `WALLET_EXPORT_MIN_VENTE_ID`),
    en honorant les remises ligne et commande.
    """
    from sales.models import Vente

    now_local = timezone.localtime()
    mois_courant = now_local.strftime('%Y-%m')

    benefice_total = Decimal('0.00')
    par_mois = defaultdict(lambda: Decimal('0.00'))
    par_mois[mois_courant] = Decimal('0.00')
    par_mode_paiement = defaultdict(lambda: Decimal('0.00'))
    items = []

    effective_min_id = (
        getattr(settings, 'WALLET_EXPORT_MIN_VENTE_ID', 0)
        if min_vente_id is None
        else min_vente_id
    )

    ventes = Vente.objects.all()
    if effective_min_id and effective_min_id > 0:
        ventes = ventes.filter(id__gte=effective_min_id)

    ventes = (
        ventes
        .select_related('methode_paiement', 'client')
        .prefetch_related('commandes__produit')
        .order_by('date', 'id')
    )

    for vente in ventes:
        commandes = list(vente.commandes.all())
        cout_achat = sum(
            (c.quantite * c.prix_achat for c in commandes),
            Decimal('0.00'),
        )
        vente_total = vente.total
        benefice_vente = vente_total - cout_achat
        benefice_total += benefice_vente

        local_dt = timezone.localtime(vente.date) if vente.date else now_local
        if vente.date:
            month_key = local_dt.strftime('%Y-%m')
            par_mois[month_key] += benefice_vente

        mode_label = (
            vente.methode_paiement.label
            if vente.methode_paiement_id and vente.methode_paiement
            else 'Autre'
        )
        wallet_code = normalize_wallet_code(mode_label)
        par_mode_paiement[wallet_code] += benefice_vente

        product_parts = []
        for c in commandes:
            prod_name = c.produit.nom if c.produit_id and c.produit else 'Produit'
            product_parts.append(f"{c.quantite}x {prod_name}" if c.quantite > 1 else prod_name)
        products_summary = ', '.join(product_parts) if product_parts else 'Vente'
        client_name = (
            vente.client.nom
            if vente.client_id and vente.client and vente.client.nom
            else ''
        )
        note = f"{products_summary} — {client_name}" if client_name else products_summary

        items.append({
            'external_ref': f"LPM-VENTE-{vente.id}",
            'date': local_dt.strftime('%Y-%m-%d'),
            'amount_mga': _to_number(vente_total),
            'benefice_mga': _to_number(benefice_vente),
            'wallet_code': wallet_code,
            'note': note,
        })

    benefice_mois_courant = par_mois.get(mois_courant, Decimal('0.00'))

    sorted_par_mois = {
        k: _to_number(v)
        for k, v in sorted(par_mois.items(), key=lambda kv: kv[0])
    }
    sorted_par_mode = {
        k: _to_number(v)
        for k, v in sorted(par_mode_paiement.items(), key=lambda kv: (-kv[1], kv[0]))
    }

    return {
        'source': 'licence_pro_madagascar',
        'currency': 'MGA',
        'updated_at': now_local.isoformat(),
        'benefice_total': _to_number(benefice_total),
        'mois_courant': mois_courant,
        'benefice_mois_courant': _to_number(benefice_mois_courant),
        'par_mois': sorted_par_mois,
        'par_mode_paiement': sorted_par_mode,
        'items': items,
    }


def export_wallet_benefits(output_path=None, min_vente_id=None):
    """
    Écrit le fichier JSON `wallet_benefits.json` de façon atomique via un fichier
    temporaire voisin puis `os.replace`. Retourne `(target_path, payload)`.
    """
    raw_path = (
        output_path
        or getattr(settings, 'WALLET_EXPORT_PATH', '')
        or (settings.BASE_DIR / 'exports' / 'wallet_benefits.json')
    )
    target_path = Path(raw_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    payload = build_wallet_benefits_payload(min_vente_id=min_vente_id)
    tmp_path = target_path.with_name(f'.{target_path.name}.tmp')

    with _wallet_write_lock:
        try:
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
                f.write('\n')
            os.replace(tmp_path, target_path)
        except Exception:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
            raise

    return target_path, payload


def _debounced_wallet_export():
    global _wallet_timer
    try:
        close_old_connections()
        target_path, _ = export_wallet_benefits()
        logger.info(f"Export Wallet mis à jour : {target_path}")
    except Exception as e:
        logger.warning(f"Erreur lors de l'export automatique Wallet : {e}")
    finally:
        close_old_connections()
        with _wallet_timer_lock:
            _wallet_timer = None


def trigger_async_wallet_export(delay=0.5):
    """
    Déclenche l'export Wallet en arrière-plan avec un debounce de `delay` seconde(s)
    pour regrouper les rafales de signaux (ex: création/mise à jour d'une vente
    avec plusieurs lignes de commande).
    """
    global _wallet_timer
    with _wallet_timer_lock:
        if _wallet_timer is not None:
            try:
                _wallet_timer.cancel()
            except Exception:
                pass
        timer = threading.Timer(delay, _debounced_wallet_export)
        timer.daemon = True
        _wallet_timer = timer
        timer.start()
