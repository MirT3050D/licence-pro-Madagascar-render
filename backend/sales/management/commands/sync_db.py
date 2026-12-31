import sys
from django.core.management.base import BaseCommand
from django.db import transaction, connections
from accounts.models import Role, Utilisateur
from catalog.models import Produit, Prix, Activation
from clients.models import Provenance, Client
from sales.models import MethodePaiement, Fournisseur, Vente, Commande, MediaBuyerCommission, CommunityManagerCommission

SYNC_MODELS = [
    Role,
    Utilisateur,
    Produit,
    Prix,
    Activation,
    Provenance,
    Client,
    MethodePaiement,
    Fournisseur,
    Vente,
    Commande,
    MediaBuyerCommission,
    CommunityManagerCommission,
]


def sync_records(source_db, target_db, stdout=None):
    """
    Synchronise les enregistrements d'une base source vers une base cible.
    Utilise bulk_create avec update_conflicts=True pour des performances maximales.
    """
    stats = {}

    for model in SYNC_MODELS:
        model_name = model.__name__
        table_name = model._meta.db_table
        source_qs = list(model.objects.using(source_db).all().order_by('id'))
        count_synced = len(source_qs)

        if not source_qs:
            stats[model_name] = 0
            if stdout:
                stdout.write(f"  * {model_name:<22}: 0 synchronise(s)")
            continue

        field_names = [f.attname for f in model._meta.fields if f.attname != 'id']
        has_updated_at = 'updated_at' in field_names

        target_updated_map = {}
        if has_updated_at:
            target_updated_map = dict(
                model.objects.using(target_db).values_list('id', 'updated_at')
            )

        with transaction.atomic(using=target_db):
            objs_to_sync = []
            for src_obj in source_qs:
                if has_updated_at:
                    target_updated = target_updated_map.get(src_obj.id)
                    src_updated = getattr(src_obj, 'updated_at', None)
                    if target_updated is not None and src_updated is not None and src_updated <= target_updated:
                        continue
                obj_data = {f.attname: getattr(src_obj, f.attname) for f in model._meta.fields}
                objs_to_sync.append(model(**obj_data))

            if not objs_to_sync:
                stats[model_name] = 0
                if stdout:
                    stdout.write(f"  * {model_name:<22}: 0 synchronise(s)")
                continue

            model.objects.using(target_db).bulk_create(
                objs_to_sync,
                update_conflicts=True,
                update_fields=field_names,
                unique_fields=['id']
            )

            # Traitement spécial pour les relations Many-to-Many
            if model == MediaBuyerCommission:
                for obj in source_qs:
                    target_mb = MediaBuyerCommission.objects.using(target_db).filter(id=obj.id).first()
                    if target_mb:
                        prov_ids = list(obj.provenances.values_list('id', flat=True))
                        target_mb.provenances.set(prov_ids)
            elif model == CommunityManagerCommission:
                for obj in source_qs:
                    target_cm = CommunityManagerCommission.objects.using(target_db).filter(id=obj.id).first()
                    if target_cm:
                        prov_ids = list(obj.provenances.values_list('id', flat=True))
                        target_cm.provenances.set(prov_ids)

            # Mise à jour des séquences d'auto-incrément PostgreSQL
            try:
                with connections[target_db].cursor() as cursor:
                    cursor.execute(
                        f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), COALESCE((SELECT MAX(id) FROM {table_name}), 1), true);"
                    )
            except Exception:
                pass

        count_synced = len(objs_to_sync)
        stats[model_name] = count_synced
        if stdout:
            stdout.write(f"  * {model_name:<22}: {count_synced} synchronise(s)")

    return stats


class Command(BaseCommand):
    help = "Synchronise la base de donnees locale avec la base de donnees distante Neon.tech."

    def add_arguments(self, parser):
        parser.add_argument(
            '--pull',
            action='store_true',
            help='Telecharge les donnees de Neon (remote) vers la base locale (default).',
        )
        parser.add_argument(
            '--push',
            action='store_true',
            help='Envoie les donnees locales (default) vers Neon (remote).',
        )

    def handle(self, *args, **options):
        pull = options.get('pull')
        push = options.get('push')

        # Par defaut sans argument : pull (telechargement) pour initialiser ou mettre a jour
        if not pull and not push:
            pull = True

        if 'remote' not in connections:
            self.stderr.write(self.style.ERROR("Erreur: La base 'remote' (Neon) n'est pas configuree dans settings.DATABASES."))
            sys.exit(1)

        if pull:
            self.stdout.write(self.style.MIGRATE_HEADING("[PULL] Synchronisation Neon (remote) -> Local (default)..."))
            stats = sync_records('remote', 'default', stdout=self.stdout)
            self.stdout.write(self.style.SUCCESS("[OK] Telechargement et synchronisation locale termines avec succes !"))

        if push:
            self.stdout.write(self.style.MIGRATE_HEADING("[PUSH] Synchronisation Local (default) -> Neon (remote)..."))
            stats = sync_records('default', 'remote', stdout=self.stdout)
            self.stdout.write(self.style.SUCCESS("[OK] Envoi et mise a jour de Neon termines avec succes !"))
