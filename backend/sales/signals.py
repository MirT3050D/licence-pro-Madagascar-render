import logging
from django.db import transaction
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from sales.models import Commande, Vente, MediaBuyerCommission, CommunityManagerCommission
from sales.google_sheets import trigger_async_sheet_sync
from sales.wallet_export import trigger_async_wallet_export

logger = logging.getLogger(__name__)


def schedule_sheet_sync(year=None, month=None):
    """
    Planifie la synchronisation Google Sheet UNIQUEMENT après la validation (commit)
    de la transaction en cours. Si aucune transaction n'est active, s'exécute immédiatement.
    """
    try:
        transaction.on_commit(lambda: trigger_async_sheet_sync(year=year, month=month))
    except Exception:
        trigger_async_sheet_sync(year=year, month=month)


def schedule_wallet_export():
    """
    Planifie l'export wallet_benefits.json UNIQUEMENT après la validation (commit)
    de la transaction en cours. Si aucune transaction n'est active, s'exécute immédiatement.
    """
    try:
        transaction.on_commit(lambda: trigger_async_wallet_export())
    except Exception:
        trigger_async_wallet_export()


@receiver(post_save, sender=Commande)
@receiver(post_delete, sender=Commande)
def on_commande_change(sender, instance, **kwargs):
    try:
        dt = instance.date or (instance.vente.date if instance.vente_id else None)
        if dt:
            schedule_sheet_sync(year=dt.year, month=dt.month)
    except Exception as e:
        logger.warning(f"Impossible de planifier la synchro Google Sheet sur Commande #{instance.id}: {e}")
    try:
        schedule_wallet_export()
    except Exception as e:
        logger.warning(f"Impossible de planifier l'export Wallet sur Commande #{instance.id}: {e}")


@receiver(post_save, sender=Vente)
@receiver(post_delete, sender=Vente)
def on_vente_change(sender, instance, **kwargs):
    try:
        dt = instance.date
        if dt:
            schedule_sheet_sync(year=dt.year, month=dt.month)
    except Exception as e:
        logger.warning(f"Impossible de planifier la synchro Google Sheet sur Vente #{instance.id}: {e}")
    try:
        schedule_wallet_export()
    except Exception as e:
        logger.warning(f"Impossible de planifier l'export Wallet sur Vente #{instance.id}: {e}")


@receiver(post_save, sender=MediaBuyerCommission)
def on_media_buyer_change(sender, instance, **kwargs):
    try:
        schedule_sheet_sync()
    except Exception as e:
        logger.warning(f"Impossible de planifier la synchro Google Sheet sur MediaBuyerCommission: {e}")


@receiver(post_save, sender=CommunityManagerCommission)
def on_cm_commission_change(sender, instance, **kwargs):
    try:
        schedule_sheet_sync()
    except Exception as e:
        logger.warning(f"Impossible de planifier la synchro Google Sheet sur CommunityManagerCommission: {e}")

