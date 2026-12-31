from django.core.management.base import BaseCommand
from django.utils import timezone
from sales.google_sheets import sync_month_to_google_sheet, sync_all_months, calculate_month_financials


class Command(BaseCommand):
    help = "Synchronise le montant mensuel éligible (Marge nette - MB) avec Google Sheets."

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true', help='Synchroniser tous les mois depuis septembre 2026')
        parser.add_argument('--start-month', type=int, default=9, help='Mois de début (défaut: 9 pour septembre)')
        parser.add_argument('--month', type=int, help='Numéro du mois (1-12)')
        parser.add_argument('--year', type=int, help='Année (ex: 2026)')
        parser.add_argument('--url', type=str, help='URL du webhook Google Sheet (facultatif)')

    def handle(self, *args, **options):
        now = timezone.now()
        sync_all_flag = options.get('all')
        url = options.get('url')

        if sync_all_flag or (not options.get('month') and not options.get('year')):
            start_m = options.get('start_month', 9)
            start_y = options.get('year', 2026) or 2026
            self.stdout.write(self.style.NOTICE(f"Synchronisation de tous les mois à partir de {start_m:02d}/{start_y}..."))
            res = sync_all_months(start_year=start_y, start_month=start_m, webhook_url=url)
            if res.get('status') == 'success':
                self.stdout.write(self.style.SUCCESS(f"[OK] {res.get('synced_count')} mois synchronisés avec succès !"))
                self.stdout.write(f"Réponse Google: {res.get('sheet_response')}")
            else:
                self.stdout.write(self.style.WARNING(f"[!] Résultat : {res}"))
            return

        year = options.get('year') or now.year
        month = options.get('month') or now.month

        self.stdout.write(self.style.NOTICE(f"Calcul des données pour {month:02d}/{year}..."))
        financials = calculate_month_financials(year, month)
        self.stdout.write(f"  * Chiffre d'affaires : {financials['ca_total']:,.2f} Ar")
        self.stdout.write(f"  * Marge nette        : {financials['marge_nette']:,.2f} Ar")
        self.stdout.write(f"  * Commission MB      : {financials['commission_mb']:,.2f} Ar")
        self.stdout.write(self.style.SUCCESS(f"  -> Revenu Net à envoyer : {financials['revenu_net']:,.2f} Ar"))

        self.stdout.write(self.style.NOTICE("Envoi vers Google Sheet..."))
        res = sync_month_to_google_sheet(year=year, month=month, webhook_url=url)

        if res.get('status') == 'success':
            self.stdout.write(self.style.SUCCESS(f"[OK] Données synchronisées avec succès ! Réponse Google: {res.get('sheet_response')}"))
        else:
            self.stdout.write(self.style.WARNING(f"[!] Résultat : {res}"))

