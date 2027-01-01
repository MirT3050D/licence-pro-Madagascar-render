from django.core.management.base import BaseCommand
from sales.wallet_export import export_wallet_benefits


class Command(BaseCommand):
    help = "Exporte les bénéfices nets (en MGA) vers wallet_benefits.json pour l'app Wallet."

    def handle(self, *args, **options):
        target_path, payload = export_wallet_benefits()
        self.stdout.write(self.style.SUCCESS(
            f"Export Wallet généré : {target_path} | "
            f"benefice_total={payload['benefice_total']} {payload['currency']} | "
            f"benefice_mois_courant ({payload['mois_courant']})={payload['benefice_mois_courant']} {payload['currency']}"
        ))
