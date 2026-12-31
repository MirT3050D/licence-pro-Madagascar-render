from decimal import Decimal
from datetime import datetime
from unittest import skipUnless
from django.db import connections
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Role, Utilisateur
from catalog.models import Produit, Prix
from clients.models import Client, Provenance
from sales.models import MethodePaiement, Vente, Commande, CommunityManagerCommission
from sales.google_sheets import calculate_month_financials
from sales.management.commands.sync_db import sync_records


class DenormalizedPriceStatsTests(TestCase):
    def setUp(self):
        self.role_admin = Role.objects.create(nom='admin', label='Administrateur', point=100)
        self.admin = Utilisateur.objects.create_user(
            email='admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Test',
            role=self.role_admin,
        )
        self.client_api = APIClient()
        self.client_api.force_authenticate(user=self.admin)

        self.provenance = Provenance.objects.create(label='Facebook')
        self.client_obj = Client.objects.create(
            nom='Client Test',
            numero='0340000000',
            provenance=self.provenance,
        )
        self.methode = MethodePaiement.objects.create(label='MVola')
        self.produit = Produit.objects.create(
            nom='Licence Windows 11',
            prix_achat=Decimal('10000.00'),
        )
        Prix.objects.create(produit=self.produit, prix=Decimal('25000.00'), is_active=True)

    def test_historical_stats_unaffected_by_price_changes(self):
        # 1. Créer une vente au prix initial (achat 10000, vente 25000)
        res = self.client_api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [
                {'produit_id': self.produit.id, 'quantite': 2}
            ],
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)

        vente_id = res.data['id']
        cmd = Commande.objects.get(vente_id=vente_id)
        self.assertEqual(cmd.prix_unitaire, Decimal('25000.00'))
        self.assertEqual(cmd.prix_achat, Decimal('10000.00'))

        # 2. Modifier le prix d'achat et le prix de vente du produit
        patch_res = self.client_api.patch(f'/api/produits/{self.produit.id}/', {
            'prix_achat': '18000.00',
            'prix_vente': '40000.00',
        }, format='json')
        self.assertEqual(patch_res.status_code, 200, patch_res.data)

        # 3. Vérifier que la commande historique conserve ses prix d'origine
        cmd.refresh_from_db()
        self.assertEqual(cmd.prix_unitaire, Decimal('25000.00'))
        self.assertEqual(cmd.prix_achat, Decimal('10000.00'))

        # 4. Vérifier que les statistiques et financials utilisent les prix figés
        now = timezone.now()
        financials = calculate_month_financials(year=now.year, month=now.month)
        self.assertEqual(financials['ca_total'], 50000.0)
        self.assertEqual(financials['marge_nette'], 30000.0)

        dash_res = self.client_api.get('/api/ventes/dashboard/')
        self.assertEqual(dash_res.status_code, 200)
        self.assertEqual(dash_res.data['kpis']['chiffre_affaires'], 50000.0)
        self.assertEqual(dash_res.data['admin_finance']['marge_nette'], 30000.0)

        # 5. Modifier la vente (quantité) sans repasser prix_achat doit conserver prix_achat=10000
        put_res = self.client_api.put(f'/api/ventes/{vente_id}/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [
                {'produit_id': self.produit.id, 'quantite': 3, 'prix_unitaire': '25000.00'}
            ],
        }, format='json')
        self.assertEqual(put_res.status_code, 200, put_res.data)
        cmd_updated = Commande.objects.get(vente_id=vente_id)
        self.assertEqual(cmd_updated.prix_achat, Decimal('10000.00'))
        self.assertEqual(cmd_updated.quantite, 3)


class SyncPriceConflictTests(TestCase):
    databases = '__all__'

    @skipUnless('remote' in connections, "Base 'remote' non configurée")
    def test_sync_both_preserves_admin_modified_prices(self):
        role = Role.objects.create(nom='admin', label='Admin', point=100)
        admin = Utilisateur.objects.create_user(
            email='sync@test.com',
            password='password123',
            nom='Sync',
            prenom='Admin',
            role=role,
        )
        client_api = APIClient()
        client_api.force_authenticate(user=admin)

        produit = Produit.objects.create(nom='Office 365', prix_achat=Decimal('12000.00'))
        prix_initial = Prix.objects.create(produit=produit, prix=Decimal('30000.00'), is_active=True)

        # Synchroniser vers remote pour avoir l'état initial des deux côtés
        sync_records('default', 'remote')

        # L'admin modifie le prix d'achat et le prix de vente en local (default)
        res = client_api.patch(f'/api/produits/{produit.id}/', {
            'prix_achat': '15000.00',
            'prix_vente': '35000.00',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.data)

        # Déclencher la synchronisation bidirectionnelle (pull puis push)
        sync_res = client_api.post('/api/sync/', {'direction': 'both'}, format='json')
        self.assertEqual(sync_res.status_code, 200, sync_res.data)

        # Vérifier que default ET remote ont bien les nouveaux prix modifiés par l'admin
        for db_alias in ('default', 'remote'):
            p_db = Produit.objects.using(db_alias).get(id=produit.id)
            self.assertEqual(p_db.prix_achat, Decimal('15000.00'))
            self.assertEqual(p_db.prix_actif, Decimal('35000.00'))
            old_prix = Prix.objects.using(db_alias).get(id=prix_initial.id)
            self.assertFalse(old_prix.is_active)


class CommunityManagerMultiRulesTests(TestCase):
    def setUp(self):
        self.role_admin = Role.objects.create(nom='admin', label='Administrateur', point=100)
        self.admin = Utilisateur.objects.create_user(
            email='admin_cm@test.com',
            password='password123',
            nom='Admin',
            prenom='CM',
            role=self.role_admin,
        )
        self.client_api = APIClient()
        self.client_api.force_authenticate(user=self.admin)

        self.prov_fb = Provenance.objects.create(label='Facebook')
        self.prov_direct = Provenance.objects.create(label='Direct')
        self.client_fb = Client.objects.create(nom='Client FB', numero='0341111111', provenance=self.prov_fb)
        self.methode = MethodePaiement.objects.create(label='MVola')
        self.produit = Produit.objects.create(nom='Windows Pro', prix_achat=Decimal('10000.00'))
        Prix.objects.create(produit=self.produit, prix=Decimal('20000.00'), is_active=True)

    def _create_sale(self, year, month, day, quantite=1):
        dt = timezone.make_aware(datetime(year, month, day, 12, 0, 0))
        v = Vente.objects.create(
            date=dt,
            client=self.client_fb,
            user_affilie=self.admin,
            methode_paiement=self.methode,
        )
        Commande.objects.create(
            vente=v,
            produit=self.produit,
            quantite=quantite,
            prix_unitaire=Decimal('20000.00'),
            prix_achat=Decimal('10000.00'),
            date=dt,
        )
        return v

    def test_multi_rules_history_date_fin_and_overlap(self):
        # 1. Créer règle CM 1 : 20% du 01/10/2026 au 15/10/2026
        r1 = self.client_api.post('/api/ventes/commission-cm/rules/', {
            'nom': 'CM 1 - Sarah',
            'taux_commission': '20.00',
            'date_debut': '2026-10-01',
            'date_fin': '2026-10-15',
            'provenances': [self.prov_fb.id],
            'is_active': True,
        }, format='json')
        self.assertEqual(r1.status_code, 201, r1.data)

        # 2. Tenter une règle chevauchante (10/10 -> sans fin) doit échouer
        r_overlap = self.client_api.post('/api/ventes/commission-cm/rules/', {
            'nom': 'CM Overlap',
            'taux_commission': '15.00',
            'date_debut': '2026-10-10',
            'date_fin': None,
            'provenances': [self.prov_fb.id],
            'is_active': True,
        }, format='json')
        self.assertEqual(r_overlap.status_code, 400)

        # 3. Date de fin < date de début doit échouer
        r_invalid_dates = self.client_api.post('/api/ventes/commission-cm/rules/', {
            'nom': 'CM Invalid',
            'taux_commission': '15.00',
            'date_debut': '2026-10-20',
            'date_fin': '2026-10-19',
            'provenances': [self.prov_fb.id],
            'is_active': True,
        }, format='json')
        self.assertEqual(r_invalid_dates.status_code, 400)

        # 4. Créer règle CM 2 : 15% à partir du 20/10/2026 (sans fin) -> laisse un trou du 16 au 19
        r2 = self.client_api.post('/api/ventes/commission-cm/rules/', {
            'nom': 'CM 2 - Nadia',
            'taux_commission': '15.00',
            'date_debut': '2026-10-20',
            'date_fin': None,
            'provenances': [self.prov_fb.id],
            'is_active': True,
        }, format='json')
        self.assertEqual(r2.status_code, 201, r2.data)

        # 5. Créer 3 ventes (marge 10000 chacune) :
        # - 10/10 -> CM 1 (20% = 2000)
        # - 17/10 -> Trou (0)
        # - 25/10 -> CM 2 (15% = 1500)
        self._create_sale(2026, 10, 10)
        self._create_sale(2026, 10, 17)
        self._create_sale(2026, 10, 25)

        # Vérifier Dashboard sur octobre 2026
        dash = self.client_api.get('/api/ventes/dashboard/?date_debut=2026-10-01&date_fin=2026-10-31')
        self.assertEqual(dash.status_code, 200)
        cm_data = dash.data['commission_cm']
        self.assertEqual(cm_data['commission_due'], 3500.0)
        self.assertEqual(cm_data['nb_ventes'], 2)
        self.assertEqual(len(cm_data['rules']), 2)
        self.assertEqual(len(cm_data['applied_rules']), 2)

        # Vérifier Google Sheets financials sur octobre 2026
        fin = calculate_month_financials(year=2026, month=10)
        self.assertEqual(fin['commission_cm'], 3500.0)

        # Vérifier la liste complète des règles
        list_res = self.client_api.get('/api/ventes/commission-cm/rules/')
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.data), 2)

