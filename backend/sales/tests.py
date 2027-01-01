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
        now = timezone.localtime()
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


class VenteTotalFilterAndSortTests(TestCase):
    def setUp(self):
        self.role_admin = Role.objects.create(nom='admin', label='Administrateur', point=100)
        self.admin = Utilisateur.objects.create_user(
            email='total_admin@test.com',
            password='password123',
            nom='Total',
            prenom='Admin',
            role=self.role_admin,
        )
        self.client_api = APIClient()
        self.client_api.force_authenticate(user=self.admin)

        self.prov = Provenance.objects.create(label='Facebook')
        self.client_alpha = Client.objects.create(nom='Alpha Search', numero='0341000001', provenance=self.prov)
        self.client_beta = Client.objects.create(nom='Alpha Two', numero='0341000002', provenance=self.prov)
        self.methode = MethodePaiement.objects.create(label='MVola')

        self.prod_a = Produit.objects.create(nom='Prod A', prix_achat=Decimal('5000.00'))
        self.prod_b = Produit.objects.create(nom='Prod B', prix_achat=Decimal('5000.00'))

        # Vente 1: 10,000
        self.v1 = self._create_vente(self.client_alpha, [(self.prod_a, 1, '10000.00')])
        # Vente 2: 2 lines -> 2 * 10,000 + 1 * 15,000 = 35,000 (tests no JOIN multiplication)
        self.v2 = self._create_vente(self.client_alpha, [
            (self.prod_a, 2, '10000.00'),
            (self.prod_b, 1, '15000.00'),
        ])
        # Vente 3: 50,000
        self.v3 = self._create_vente(self.client_beta, [(self.prod_a, 2, '25000.00')])

    def _create_vente(self, client_obj, lines):
        v = Vente.objects.create(
            client=client_obj,
            user_affilie=self.admin,
            methode_paiement=self.methode,
        )
        for produit, qty, unit_price in lines:
            Commande.objects.create(
                vente=v,
                produit=produit,
                quantite=qty,
                prix_unitaire=Decimal(unit_price),
                prix_achat=produit.prix_achat,
            )
        return v

    def _extract_results(self, data):
        return data['results'] if isinstance(data, dict) and 'results' in data else data

    def test_filter_montant_min_and_max(self):
        res = self.client_api.get('/api/ventes/?montant_min=20000&montant_max=40000')
        self.assertEqual(res.status_code, 200, res.data)
        ids = [item['id'] for item in self._extract_results(res.data)]
        self.assertEqual(ids, [self.v2.id])

        # Non-finite / invalid decimal values are ignored without crashing
        for bad in ('NaN', 'Infinity', '-Infinity', 'abc'):
            bad_res = self.client_api.get(f'/api/ventes/?montant_min={bad}&montant_max={bad}')
            self.assertEqual(bad_res.status_code, 200, bad_res.data)
            self.assertEqual(len(self._extract_results(bad_res.data)), 3)

    def test_ordering_by_total_with_search_and_produit_filter(self):
        asc = self.client_api.get('/api/ventes/?ordering=total')
        self.assertEqual(asc.status_code, 200, asc.data)
        self.assertEqual(
            [item['id'] for item in self._extract_results(asc.data)],
            [self.v1.id, self.v2.id, self.v3.id],
        )

        desc = self.client_api.get('/api/ventes/?ordering=-total')
        self.assertEqual(desc.status_code, 200, desc.data)
        self.assertEqual(
            [item['id'] for item in self._extract_results(desc.data)],
            [self.v3.id, self.v2.id, self.v1.id],
        )

        # Combined with search and produit filter (v2 has 2 commandes, total must remain 35000)
        combined = self.client_api.get(
            f'/api/ventes/?search=Alpha&produit={self.prod_a.id}&montant_min=30000&montant_max=40000&ordering=-total'
        )
        self.assertEqual(combined.status_code, 200, combined.data)
        self.assertEqual(
            [item['id'] for item in self._extract_results(combined.data)],
            [self.v2.id],
        )

    def test_dashboard_montant_min_and_max_filters_kpis(self):
        res = self.client_api.get('/api/ventes/dashboard/?montant_min=20000&montant_max=40000')
        self.assertEqual(res.status_code, 200, res.data)
        kpis = res.data['kpis']
        self.assertEqual(kpis['nombre_ventes'], 1)
        self.assertEqual(kpis['chiffre_affaires'], 35000.0)
        self.assertEqual(kpis['quantite_totale'], 3)
        # Cost: 2*5000 + 1*5000 = 15000 => margin = 20000
        self.assertEqual(res.data['admin_finance']['marge_nette'], 20000.0)


class SalesLogicAndSecurityTests(TestCase):
    def setUp(self):
        self.role_admin, _ = Role.objects.get_or_create(nom='admin', defaults={'label': 'Administrateur', 'point': 100})
        self.role_vendeur, _ = Role.objects.get_or_create(nom='vendeur', defaults={'label': 'Vendeur', 'point': 10})
        self.role_cm, _ = Role.objects.get_or_create(nom='community_manager', defaults={'label': 'CM', 'point': 20})
        self.admin = Utilisateur.objects.create_user(
            email='sec_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Sec',
            role=self.role_admin,
        )
        self.vendeur = Utilisateur.objects.create_user(
            email='sec_vendeur@test.com',
            password='password123',
            nom='Vendeur',
            prenom='Sec',
            role=self.role_vendeur,
        )
        self.other_vendeur = Utilisateur.objects.create_user(
            email='sec_other@test.com',
            password='password123',
            nom='Other',
            prenom='Sec',
            role=self.role_vendeur,
        )
        self.cm_user = Utilisateur.objects.create_user(
            email='sec_cm@test.com',
            password='password123',
            nom='CM',
            prenom='Sec',
            role=self.role_cm,
        )
        self.admin_api = APIClient()
        self.admin_api.force_authenticate(user=self.admin)
        self.vendeur_api = APIClient()
        self.vendeur_api.force_authenticate(user=self.vendeur)
        self.cm_api = APIClient()
        self.cm_api.force_authenticate(user=self.cm_user)

        self.prov = Provenance.objects.create(label='Facebook')
        self.client_obj = Client.objects.create(nom='Client Sec', numero='0342222222', provenance=self.prov)
        self.methode = MethodePaiement.objects.create(label='MVola')
        from sales.models import Fournisseur
        self.fournisseur = Fournisseur.objects.create(nom='Fournisseur A')
        self.prod_a = Produit.objects.create(nom='Prod A', prix_achat=Decimal('10000.00'))
        self.prod_b = Produit.objects.create(nom='Prod B', prix_achat=Decimal('5000.00'))
        Prix.objects.create(produit=self.prod_a, prix=Decimal('25000.00'), is_active=True)
        Prix.objects.create(produit=self.prod_b, prix=Decimal('15000.00'), is_active=True)

    def test_nonexistent_produit_id_returns_400(self):
        res = self.admin_api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [{'produit_id': 999999, 'quantite': 1}],
        }, format='json')
        self.assertEqual(res.status_code, 400, res.data)

    def test_duplicate_product_preserves_per_line_prix_achat_on_update(self):
        vente = Vente.objects.create(
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.methode,
        )
        Commande.objects.create(
            vente=vente, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('8000.00'),
        )
        Commande.objects.create(
            vente=vente, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('12000.00'),
        )

        # Update without specifying prix_achat; product's current prix_achat is 10000
        res = self.admin_api.put(f'/api/ventes/{vente.id}/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [
                {'produit_id': self.prod_a.id, 'quantite': 2, 'prix_unitaire': '25000.00'},
                {'produit_id': self.prod_a.id, 'quantite': 3, 'prix_unitaire': '25000.00'},
                {'produit_id': self.prod_a.id, 'quantite': 1, 'prix_unitaire': '25000.00'},
            ],
        }, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        cmds = list(vente.commandes.order_by('id'))
        self.assertEqual([c.prix_achat for c in cmds], [Decimal('8000.00'), Decimal('12000.00'), Decimal('10000.00')])

    def test_non_admin_cannot_reassign_user_affilie_id_on_update(self):
        vente = Vente.objects.create(
            client=self.client_obj,
            user_affilie=self.vendeur,
            methode_paiement=self.methode,
        )
        Commande.objects.create(
            vente=vente, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('10000.00'),
        )

        # Non-admin owner tries to reassign user_affilie_id to other_vendeur
        res = self.vendeur_api.patch(f'/api/ventes/{vente.id}/', {
            'user_affilie_id': self.other_vendeur.id,
        }, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        vente.refresh_from_db()
        self.assertEqual(vente.user_affilie_id, self.vendeur.id)

        # Missing request in context defaults to non-reassign
        from sales.serializers import VenteCreateSerializer
        ser = VenteCreateSerializer(vente, data={'user_affilie_id': self.other_vendeur.id}, partial=True)
        self.assertTrue(ser.is_valid(), ser.errors)
        ser.save()
        vente.refresh_from_db()
        self.assertEqual(vente.user_affilie_id, self.vendeur.id)

        # Admin can reassign
        res_admin = self.admin_api.patch(f'/api/ventes/{vente.id}/', {
            'user_affilie_id': self.other_vendeur.id,
        }, format='json')
        self.assertEqual(res_admin.status_code, 200, res_admin.data)
        vente.refresh_from_db()
        self.assertEqual(vente.user_affilie_id, self.other_vendeur.id)

    def test_non_admin_forbidden_on_admin_endpoints(self):
        # Reads remain accessible
        self.assertEqual(self.vendeur_api.get('/api/fournisseurs/').status_code, 200)
        self.assertEqual(self.vendeur_api.get('/api/methodes-paiement/').status_code, 200)
        self.assertEqual(self.vendeur_api.get('/api/sync/').status_code, 200)

        # Writes forbidden
        self.assertEqual(self.vendeur_api.post('/api/fournisseurs/', {'nom': 'New'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.patch(f'/api/fournisseurs/{self.fournisseur.id}/', {'nom': 'Edit'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.delete(f'/api/fournisseurs/{self.fournisseur.id}/').status_code, 403)
        self.assertEqual(self.vendeur_api.post(f'/api/fournisseurs/{self.fournisseur.id}/toggle-active/').status_code, 403)

        self.assertEqual(self.vendeur_api.post('/api/methodes-paiement/', {'label': 'Cash'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.patch(f'/api/methodes-paiement/{self.methode.id}/', {'label': 'Cash2'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.delete(f'/api/methodes-paiement/{self.methode.id}/').status_code, 403)
        self.assertEqual(self.vendeur_api.post(f'/api/methodes-paiement/{self.methode.id}/toggle-active/').status_code, 403)

        self.assertEqual(self.vendeur_api.post('/api/sync/', {'direction': 'both'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.post('/api/ventes/google-sheet-sync/', {}, format='json').status_code, 403)

    def test_dashboard_masks_finance_for_non_admin_non_cm_and_filters_classement(self):
        v1 = Vente.objects.create(client=self.client_obj, user_affilie=self.vendeur, methode_paiement=self.methode)
        Commande.objects.create(vente=v1, produit=self.prod_a, quantite=1, prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('10000.00'))
        Commande.objects.create(vente=v1, produit=self.prod_b, quantite=2, prix_unitaire=Decimal('15000.00'), prix_achat=Decimal('5000.00'))

        # Regular vendeur gets masked finance
        res_v = self.vendeur_api.get('/api/ventes/dashboard/')
        self.assertEqual(res_v.status_code, 200)
        self.assertEqual(res_v.data['kpis']['marge_nette'], 0.0)
        self.assertEqual(res_v.data['marge_nette'], 0.0)
        self.assertIsNone(res_v.data['commission_media_buyer'])
        self.assertIsNone(res_v.data['commission_cm'])

        # CM still receives commission_cm
        res_cm = self.cm_api.get('/api/ventes/dashboard/')
        self.assertEqual(res_cm.status_code, 200)
        self.assertIsNotNone(res_cm.data['commission_cm'])

        # classement_vendeurs honors produit_ids filter
        res_admin = self.admin_api.get(f'/api/ventes/dashboard/?produit={self.prod_a.id}')
        self.assertEqual(res_admin.status_code, 200)
        vendeur_row = next(r for r in res_admin.data['classement_vendeurs'] if r['id'] == self.vendeur.id)
        self.assertEqual(vendeur_row['chiffre_affaires'], 25000.0)
        self.assertEqual(vendeur_row['nombre_ventes'], 1)

    def test_google_sheets_financials_uses_vente_date_and_empty_provenances_and_sync_all_cm(self):
        from unittest.mock import patch, MagicMock
        from sales.models import MediaBuyerCommission
        from sales.google_sheets import sync_all_months

        dt_vente = timezone.make_aware(datetime(2026, 8, 15, 10, 0, 0))
        dt_cmd_other_month = timezone.make_aware(datetime(2026, 9, 2, 10, 0, 0))
        vente = Vente.objects.create(
            date=dt_vente, client=self.client_obj, user_affilie=self.admin, methode_paiement=self.methode,
        )
        Commande.objects.create(
            vente=vente, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('10000.00'), date=dt_cmd_other_month,
        )
        # MB rule with NO provenances should match all commandes
        MediaBuyerCommission.objects.create(
            cout_pub=Decimal('0.00'), regle_ca=Decimal('10.00'), regle_benefice=Decimal('30.00'),
            seuil_marge=Decimal('40.00'), base_recouvrement='benefice', is_active=True,
        )

        fin_aug = calculate_month_financials(year=2026, month=8)
        fin_sep = calculate_month_financials(year=2026, month=9)
        self.assertEqual(fin_aug['ca_total'], 25000.0)
        self.assertEqual(fin_aug['marge_nette'], 15000.0)
        self.assertEqual(fin_aug['commission_mb'], 2500.0)  # 15000/25000 = 60% > 40% => 10% CA
        self.assertEqual(fin_sep['ca_total'], 0.0)

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {'ok': True}
        with patch('sales.google_sheets.requests.post', return_value=mock_resp) as mock_post:
            sync_res = sync_all_months(start_year=2026, start_month=8, webhook_url='https://example.com/hook')
            self.assertEqual(sync_res['status'], 'success')
            sent_payload = mock_post.call_args.kwargs['json']
            self.assertIn('commission_cm', sent_payload['months'][0]['details'])


class FournisseurCrudAndMergeTests(TestCase):
    def setUp(self):
        from sales.models import Fournisseur
        self.Fournisseur = Fournisseur
        self.role_admin, _ = Role.objects.get_or_create(nom='admin', defaults={'label': 'Administrateur', 'point': 100})
        self.role_vendeur, _ = Role.objects.get_or_create(nom='vendeur', defaults={'label': 'Vendeur', 'point': 10})
        self.admin = Utilisateur.objects.create_user(
            email='fourn_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Fourn',
            role=self.role_admin,
        )
        self.vendeur = Utilisateur.objects.create_user(
            email='fourn_vendeur@test.com',
            password='password123',
            nom='Vendeur',
            prenom='Fourn',
            role=self.role_vendeur,
        )
        self.admin_api = APIClient()
        self.admin_api.force_authenticate(user=self.admin)
        self.vendeur_api = APIClient()
        self.vendeur_api.force_authenticate(user=self.vendeur)

        self.prov = Provenance.objects.create(label='Facebook')
        self.client_obj = Client.objects.create(nom='Client Fourn', numero='0343333333', provenance=self.prov)
        self.methode = MethodePaiement.objects.create(label='MVola')
        self.produit = Produit.objects.create(nom='Licence Test', prix_achat=Decimal('10000.00'))

        self.target = Fournisseur.objects.create(
            nom='Kinguin',
            contact='support@kinguin.net',
            site_web='',
            notes='',
        )
        self.source = Fournisseur.objects.create(
            nom='kinguin',
            contact='other@example.com',
            site_web='https://kinguin.net',
            notes='Anciennes notes source',
        )

    def _create_sale_with_supplier(self, vente_fournisseur, cmd_fournisseur):
        v = Vente.objects.create(
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.methode,
            fournisseur=vente_fournisseur,
        )
        cmd = Commande.objects.create(
            vente=v,
            produit=self.produit,
            fournisseur=cmd_fournisseur,
            quantite=1,
            prix_unitaire=Decimal('25000.00'),
            prix_achat=Decimal('10000.00'),
        )
        return v, cmd

    def test_case_insensitive_nom_validation_create_and_update(self):
        other = self.Fournisseur.objects.create(nom='G2A')

        # Duplicate with different case & whitespace on create
        res_create = self.admin_api.post('/api/fournisseurs/', {'nom': '  g2a  '}, format='json')
        self.assertEqual(res_create.status_code, 400, res_create.data)

        # Empty/whitespace-only nom on create
        res_empty = self.admin_api.post('/api/fournisseurs/', {'nom': '   '}, format='json')
        self.assertEqual(res_empty.status_code, 400, res_empty.data)

        # Duplicate with different case on update
        res_update = self.admin_api.patch(f'/api/fournisseurs/{other.id}/', {'nom': 'KINGUIN'}, format='json')
        self.assertEqual(res_update.status_code, 400, res_update.data)

        # Renaming self to different case is allowed
        res_self = self.admin_api.patch(f'/api/fournisseurs/{other.id}/', {'nom': 'g2a'}, format='json')
        self.assertEqual(res_self.status_code, 200, res_self.data)
        other.refresh_from_db()
        self.assertEqual(other.nom, 'g2a')

    def test_merge_transfers_relations_preserves_blank_metadata_and_enforces_rules(self):
        v1, c1 = self._create_sale_with_supplier(self.source, self.source)
        v2, c2 = self._create_sale_with_supplier(self.target, self.source)

        # Non-admin forbidden
        res_forbid = self.vendeur_api.post(
            f'/api/fournisseurs/{self.source.id}/merge/',
            {'target_id': self.target.id},
            format='json',
        )
        self.assertEqual(res_forbid.status_code, 403)

        # Self-merge rejected
        res_self = self.admin_api.post(
            f'/api/fournisseurs/{self.source.id}/merge/',
            {'target_id': self.source.id},
            format='json',
        )
        self.assertEqual(res_self.status_code, 400)

        # Missing / invalid / non-existent target_id rejected
        for bad_payload in ({}, {'target_id': 'abc'}, {'target_id': 999999}, {'target_id': True}):
            res_bad = self.admin_api.post(
                f'/api/fournisseurs/{self.source.id}/merge/',
                bad_payload,
                format='json',
            )
            self.assertEqual(res_bad.status_code, 400, bad_payload)

        # Valid merge
        res_merge = self.admin_api.post(
            f'/api/fournisseurs/{self.source.id}/merge/',
            {'target_id': self.target.id},
            format='json',
        )
        self.assertEqual(res_merge.status_code, 200, res_merge.data)
        self.assertEqual(res_merge.data['status'], 'success')
        self.assertEqual(res_merge.data['reassigned_ventes'], 1)
        self.assertEqual(res_merge.data['reassigned_commandes'], 2)
        self.assertEqual(res_merge.data['merged_into']['id'], self.target.id)
        self.assertIn('kinguin', res_merge.data['message'])
        self.assertIn('Kinguin', res_merge.data['message'])

        # Source deleted
        self.assertFalse(self.Fournisseur.objects.filter(pk=self.source.id).exists())

        # Relations reassigned
        v1.refresh_from_db()
        v2.refresh_from_db()
        c1.refresh_from_db()
        c2.refresh_from_db()
        self.assertEqual(v1.fournisseur_id, self.target.id)
        self.assertEqual(v2.fournisseur_id, self.target.id)
        self.assertEqual(c1.fournisseur_id, self.target.id)
        self.assertEqual(c2.fournisseur_id, self.target.id)

        # Target metadata: non-empty preserved, blank filled from source
        self.target.refresh_from_db()
        self.assertEqual(self.target.contact, 'support@kinguin.net')
        self.assertEqual(self.target.site_web, 'https://kinguin.net')
        self.assertEqual(self.target.notes, 'Anciennes notes source')

    def test_delete_with_reassign_to_transfers_and_deletes(self):
        v, c = self._create_sale_with_supplier(self.source, self.source)

        # Delete without reassign_to fails with 400 and mentions merge/reassign
        res_block = self.admin_api.delete(f'/api/fournisseurs/{self.source.id}/')
        self.assertEqual(res_block.status_code, 400)
        self.assertIn('fusionner', res_block.data['error'].lower())

        # Self-reassign rejected
        res_self = self.admin_api.delete(f'/api/fournisseurs/{self.source.id}/?reassign_to={self.source.id}')
        self.assertEqual(res_self.status_code, 400)

        # Delete with reassign_to succeeds with 204
        res_ok = self.admin_api.delete(f'/api/fournisseurs/{self.source.id}/?reassign_to={self.target.id}')
        self.assertEqual(res_ok.status_code, 204)

        self.assertFalse(self.Fournisseur.objects.filter(pk=self.source.id).exists())
        v.refresh_from_db()
        c.refresh_from_db()
        self.assertEqual(v.fournisseur_id, self.target.id)
        self.assertEqual(c.fournisseur_id, self.target.id)
        self.target.refresh_from_db()
        self.assertEqual(self.target.site_web, 'https://kinguin.net')
        self.assertEqual(self.target.notes, 'Anciennes notes source')


class DiscountCalculationTests(TestCase):
    def setUp(self):
        self.role_admin, _ = Role.objects.get_or_create(nom='admin', defaults={'label': 'Administrateur', 'point': 100})
        self.admin = Utilisateur.objects.create_user(
            email='disc_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Disc',
            role=self.role_admin,
        )
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)

        self.prov = Provenance.objects.create(label='Facebook')
        self.client_obj = Client.objects.create(nom='Client Disc', numero='0344444444', provenance=self.prov)
        self.methode = MethodePaiement.objects.create(label='MVola')

        self.prod_a = Produit.objects.create(nom='Licence A', prix_achat=Decimal('10000.00'))
        self.prod_b = Produit.objects.create(nom='Licence B', prix_achat=Decimal('5000.00'))
        Prix.objects.create(produit=self.prod_a, prix=Decimal('50000.00'), is_active=True)
        Prix.objects.create(produit=self.prod_b, prix=Decimal('20000.00'), is_active=True)

    def _extract_results(self, data):
        return data['results'] if isinstance(data, dict) and 'results' in data else data

    def test_default_none_discount(self):
        res = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [{'produit_id': self.prod_a.id, 'quantite': 2}],
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data['remise_type'], 'none')
        self.assertEqual(Decimal(str(res.data['remise_valeur'])), Decimal('0.00'))
        self.assertEqual(Decimal(str(res.data['remise_montant'])), Decimal('0.00'))
        self.assertIsNone(res.data['remise_motif'])
        self.assertEqual(Decimal(str(res.data['sous_total_brut'])), Decimal('100000.00'))
        self.assertEqual(Decimal(str(res.data['sous_total'])), Decimal('100000.00'))
        self.assertEqual(Decimal(str(res.data['total_remises'])), Decimal('0.00'))
        self.assertEqual(Decimal(str(res.data['total'])), Decimal('100000.00'))
        cmd = res.data['commandes'][0]
        self.assertEqual(cmd['remise_type'], 'none')
        self.assertEqual(Decimal(str(cmd['remise_montant'])), Decimal('0.00'))
        self.assertEqual(Decimal(str(cmd['sous_total_brut'])), Decimal('100000.00'))
        self.assertEqual(Decimal(str(cmd['sous_total'])), Decimal('100000.00'))

    def test_per_line_percent_and_manual_total_and_fixed(self):
        res = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [
                # 2 * 50000 = 100000, -10% = 10000 => 90000
                {'produit_id': self.prod_a.id, 'quantite': 2, 'remise_type': 'percent', 'remise_valeur': '10'},
                # 1 * 20000 = 20000, manual_total = 15000 => remise 5000 => 15000
                {'produit_id': self.prod_b.id, 'quantite': 1, 'remise_type': 'manual_total', 'remise_valeur': '15000'},
                # 1 * 20000 = 20000, fixed = 3000 => 17000
                {'produit_id': self.prod_b.id, 'quantite': 1, 'remise_type': 'fixed', 'remise_valeur': '3000'},
            ],
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(Decimal(str(res.data['sous_total_brut'])), Decimal('140000.00'))
        self.assertEqual(Decimal(str(res.data['sous_total'])), Decimal('122000.00'))
        self.assertEqual(Decimal(str(res.data['total_remises'])), Decimal('18000.00'))
        self.assertEqual(Decimal(str(res.data['total'])), Decimal('122000.00'))

        cmds = res.data['commandes']
        self.assertEqual(Decimal(str(cmds[0]['remise_montant'])), Decimal('10000.00'))
        self.assertEqual(Decimal(str(cmds[0]['sous_total'])), Decimal('90000.00'))
        self.assertEqual(Decimal(str(cmds[1]['remise_montant'])), Decimal('5000.00'))
        self.assertEqual(Decimal(str(cmds[1]['sous_total'])), Decimal('15000.00'))
        self.assertEqual(Decimal(str(cmds[2]['remise_montant'])), Decimal('3000.00'))
        self.assertEqual(Decimal(str(cmds[2]['sous_total'])), Decimal('17000.00'))

    def test_order_level_percent_and_manual_total_with_motif(self):
        # Percent
        res1 = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'remise_type': 'percent',
            'remise_valeur': '15',
            'remise_motif': 'Client fidèle',
            'articles': [{'produit_id': self.prod_a.id, 'quantite': 2}],  # 100000
        }, format='json')
        self.assertEqual(res1.status_code, 201, res1.data)
        self.assertEqual(res1.data['remise_type'], 'percent')
        self.assertEqual(Decimal(str(res1.data['remise_montant'])), Decimal('15000.00'))
        self.assertEqual(res1.data['remise_motif'], 'Client fidèle')
        self.assertEqual(Decimal(str(res1.data['total'])), Decimal('85000.00'))

        # Manual total
        res2 = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'remise_type': 'manual_total',
            'remise_valeur': '80000',
            'remise_motif': 'Offre pack',
            'articles': [{'produit_id': self.prod_a.id, 'quantite': 2}],  # 100000
        }, format='json')
        self.assertEqual(res2.status_code, 201, res2.data)
        self.assertEqual(res2.data['remise_type'], 'manual_total')
        self.assertEqual(Decimal(str(res2.data['remise_montant'])), Decimal('20000.00'))
        self.assertEqual(Decimal(str(res2.data['total'])), Decimal('80000.00'))

    def test_combined_line_and_order_discount_create_and_update(self):
        # Gross: 2*50000 (line -10% -> 90000, rem 10000) + 1*20000 (20000) = 120000 brut / 110000 sous_total
        # Order: -10% of 110000 = 11000 => total 99000, total_remises 21000
        create_res = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'remise_type': 'percent',
            'remise_valeur': '10',
            'remise_motif': 'Promo combinée',
            'articles': [
                {'produit_id': self.prod_a.id, 'quantite': 2, 'remise_type': 'percent', 'remise_valeur': '10'},
                {'produit_id': self.prod_b.id, 'quantite': 1},
            ],
        }, format='json')
        self.assertEqual(create_res.status_code, 201, create_res.data)
        vente_id = create_res.data['id']
        self.assertEqual(Decimal(str(create_res.data['sous_total_brut'])), Decimal('120000.00'))
        self.assertEqual(Decimal(str(create_res.data['sous_total'])), Decimal('110000.00'))
        self.assertEqual(Decimal(str(create_res.data['remise_montant'])), Decimal('11000.00'))
        self.assertEqual(Decimal(str(create_res.data['total_remises'])), Decimal('21000.00'))
        self.assertEqual(Decimal(str(create_res.data['total'])), Decimal('99000.00'))

        # PATCH order discount only (articles omitted) -> manual_total 100000 on sous_total 110000 => remise 10000
        patch_res = self.api.patch(f'/api/ventes/{vente_id}/', {
            'remise_type': 'manual_total',
            'remise_valeur': '100000',
            'remise_motif': 'Ajustement',
        }, format='json')
        self.assertEqual(patch_res.status_code, 200, patch_res.data)
        self.assertEqual(Decimal(str(patch_res.data['remise_montant'])), Decimal('10000.00'))
        self.assertEqual(Decimal(str(patch_res.data['total'])), Decimal('100000.00'))
        self.assertEqual(Decimal(str(patch_res.data['total_remises'])), Decimal('20000.00'))

        # PUT articles shrinking subtotal to 20000 WITHOUT sending discount -> existing manual_total 100000 clamped to 20000 (remise 0)
        put_shrink = self.api.put(f'/api/ventes/{vente_id}/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [{'produit_id': self.prod_b.id, 'quantite': 1}],
        }, format='json')
        self.assertEqual(put_shrink.status_code, 200, put_shrink.data)
        self.assertEqual(Decimal(str(put_shrink.data['sous_total'])), Decimal('20000.00'))
        self.assertEqual(Decimal(str(put_shrink.data['remise_valeur'])), Decimal('20000.00'))
        self.assertEqual(Decimal(str(put_shrink.data['remise_montant'])), Decimal('0.00'))
        self.assertEqual(Decimal(str(put_shrink.data['total'])), Decimal('20000.00'))

        # Clear order discount via PATCH remise_type='none'
        patch_clear = self.api.patch(f'/api/ventes/{vente_id}/', {'remise_type': 'none'}, format='json')
        self.assertEqual(patch_clear.status_code, 200, patch_clear.data)
        self.assertEqual(patch_clear.data['remise_type'], 'none')
        self.assertEqual(Decimal(str(patch_clear.data['remise_valeur'])), Decimal('0.00'))
        self.assertEqual(Decimal(str(patch_clear.data['remise_montant'])), Decimal('0.00'))

        # Invalid order discount with valid articles rolls back cleanly
        put_bad = self.api.put(f'/api/ventes/{vente_id}/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'remise_type': 'fixed',
            'remise_valeur': '999999',
            'articles': [{'produit_id': self.prod_a.id, 'quantite': 2}],
        }, format='json')
        self.assertEqual(put_bad.status_code, 400)
        vente_db = Vente.objects.get(pk=vente_id)
        self.assertEqual(vente_db.commandes.count(), 1)
        self.assertEqual(vente_db.commandes.first().produit_id, self.prod_b.id)

    def test_discount_validation_errors(self):
        from rest_framework import serializers as drf_serializers
        from sales.serializers import compute_discount

        bad_cases = [
            # Line percent > 100
            {'articles': [{'produit_id': self.prod_a.id, 'quantite': 1, 'remise_type': 'percent', 'remise_valeur': '101'}]},
            # Line negative
            {'articles': [{'produit_id': self.prod_a.id, 'quantite': 1, 'remise_type': 'fixed', 'remise_valeur': '-500'}]},
            # Line manual_total > gross
            {'articles': [{'produit_id': self.prod_a.id, 'quantite': 1, 'remise_type': 'manual_total', 'remise_valeur': '60000'}]},
            # Line fixed > gross
            {'articles': [{'produit_id': self.prod_a.id, 'quantite': 1, 'remise_type': 'fixed', 'remise_valeur': '60000'}]},
            # Order percent > 100
            {'remise_type': 'percent', 'remise_valeur': '150', 'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}]},
            # Order negative
            {'remise_type': 'percent', 'remise_valeur': '-10', 'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}]},
            # Order manual_total > subtotal
            {'remise_type': 'manual_total', 'remise_valeur': '50001', 'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}]},
            # Order fixed > subtotal
            {'remise_type': 'fixed', 'remise_valeur': '50001', 'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}]},
            # Unknown remise_type
            {'remise_type': 'bogus', 'remise_valeur': '10', 'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}]},
        ]
        for extra in bad_cases:
            payload = {'client_id': self.client_obj.id, 'methode_paiement_id': self.methode.id}
            payload.update(extra)
            res = self.api.post('/api/ventes/', payload, format='json')
            self.assertEqual(res.status_code, 400, f"Expected 400 for {extra}, got {res.status_code}: {res.data}")

        # Direct compute_discount checks for NaN / Infinity / unknown
        for bad_val in ('NaN', 'Infinity', '-Infinity'):
            with self.assertRaises(drf_serializers.ValidationError):
                compute_discount(Decimal('10000.00'), 'fixed', bad_val)
        with self.assertRaises(drf_serializers.ValidationError):
            compute_discount(Decimal('10000.00'), 'unknown', '10')

    def test_annotate_filter_sort_dashboard_and_google_sheets(self):
        # Vente 1: prod_a x1 (50000, line -10% -> 45000, cost 10000), prod_b x1 (20000, cost 5000)
        # sous_total = 65000, order fixed 13000 (20% of 65000) => net total = 52000, total_remises = 18000
        # total cost = 15000 => net margin = 37000
        r1 = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'remise_type': 'fixed',
            'remise_valeur': '13000',
            'articles': [
                {'produit_id': self.prod_a.id, 'quantite': 1, 'remise_type': 'percent', 'remise_valeur': '10'},
                {'produit_id': self.prod_b.id, 'quantite': 1},
            ],
        }, format='json')
        self.assertEqual(r1.status_code, 201, r1.data)
        v1_id = r1.data['id']

        # Vente 2: prod_a x1 (50000, no discount) => net total = 50000, cost = 10000, margin = 40000
        r2 = self.api.post('/api/ventes/', {
            'client_id': self.client_obj.id,
            'methode_paiement_id': self.methode.id,
            'articles': [{'produit_id': self.prod_a.id, 'quantite': 1}],
        }, format='json')
        self.assertEqual(r2.status_code, 201, r2.data)
        v2_id = r2.data['id']

        # Ordering by net total: v2 (50000) < v1 (52000) despite v1 gross being 70000
        asc = self.api.get('/api/ventes/?ordering=total')
        self.assertEqual(asc.status_code, 200)
        self.assertEqual([x['id'] for x in self._extract_results(asc.data)], [v2_id, v1_id])

        # Filter montant_min/max on net total (exclude gross 70000 confusion)
        flt = self.api.get('/api/ventes/?montant_min=51000&montant_max=55000')
        self.assertEqual(flt.status_code, 200)
        self.assertEqual([x['id'] for x in self._extract_results(flt.data)], [v1_id])

        # Dashboard unfiltered: CA = 52000 + 50000 = 102000, marge = 37000 + 40000 = 77000, total_remises = 18000
        dash = self.api.get('/api/ventes/dashboard/')
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.data['kpis']['chiffre_affaires'], 102000.0)
        self.assertEqual(dash.data['kpis']['marge_nette'], 77000.0)
        self.assertEqual(dash.data['kpis']['total_remises'], 18000.0)
        self.assertEqual(dash.data['total_remises'], 18000.0)
        # top_produits prod_a net line CA: 45000 + 50000 = 95000
        top_a = next(p for p in dash.data['top_produits'] if p['produit__id'] == self.prod_a.id)
        self.assertEqual(Decimal(str(top_a['total_ca'])), Decimal('95000.00'))
        # classement_vendeurs CA matches net CA (102000)
        admin_row = next(r for r in dash.data['classement_vendeurs'] if r['id'] == self.admin.id)
        self.assertEqual(admin_row['chiffre_affaires'], 102000.0)

        # Dashboard filtered by prod_a: v1 order discount allocated proportionally = 13000 * (45000/65000) = 9000
        # CA = (45000 - 9000) + 50000 = 86000; marge = (35000 - 9000) + 40000 = 66000; remises = 5000 + 9000 = 14000
        dash_a = self.api.get(f'/api/ventes/dashboard/?produit={self.prod_a.id}')
        self.assertEqual(dash_a.status_code, 200)
        self.assertEqual(dash_a.data['kpis']['chiffre_affaires'], 86000.0)
        self.assertEqual(dash_a.data['kpis']['marge_nette'], 66000.0)
        self.assertEqual(dash_a.data['kpis']['total_remises'], 14000.0)
        admin_row_a = next(r for r in dash_a.data['classement_vendeurs'] if r['id'] == self.admin.id)
        self.assertEqual(admin_row_a['chiffre_affaires'], 86000.0)

        # calculate_month_financials matches Dashboard net CA & margin
        now = timezone.localtime()
        fin = calculate_month_financials(year=now.year, month=now.month)
        self.assertEqual(fin['ca_total'], 102000.0)
        self.assertEqual(fin['marge_nette'], 77000.0)


class BackupDatabaseTests(TestCase):
    def setUp(self):
        self.role_admin, _ = Role.objects.get_or_create(nom='admin', defaults={'label': 'Administrateur', 'point': 100})
        self.role_vendeur, _ = Role.objects.get_or_create(nom='vendeur', defaults={'label': 'Vendeur', 'point': 10})
        self.admin = Utilisateur.objects.create_user(
            email='bkp_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Backup',
            role=self.role_admin,
        )
        self.vendeur = Utilisateur.objects.create_user(
            email='bkp_vendeur@test.com',
            password='password123',
            nom='Vendeur',
            prenom='Backup',
            role=self.role_vendeur,
        )
        self.admin_api = APIClient()
        self.admin_api.force_authenticate(user=self.admin)
        self.vendeur_api = APIClient()
        self.vendeur_api.force_authenticate(user=self.vendeur)

    def _create_temp_sqlite(self, path):
        import sqlite3
        conn = sqlite3.connect(str(path))
        try:
            conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, label TEXT)")
            conn.execute("INSERT INTO sample (label) VALUES ('ok')")
            conn.commit()
        finally:
            conn.close()

    def test_non_admin_forbidden_get_and_post(self):
        self.assertEqual(self.vendeur_api.get('/api/backup-db/').status_code, 403)
        self.assertEqual(self.vendeur_api.post('/api/backup-db/', {}, format='json').status_code, 403)

    def test_admin_get_and_post_creates_valid_sqlite_backup(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            backups_dir = tmp_path / 'backups'
            temp_db = tmp_path / 'test_source.sqlite3'
            self._create_temp_sqlite(temp_db)

            with patch('sales.views._get_backups_dir', return_value=backups_dir), \
                 patch('sales.views._get_sqlite_path', return_value=temp_db):
                get_before = self.admin_api.get('/api/backup-db/')
                self.assertEqual(get_before.status_code, 200, get_before.data)
                self.assertTrue(get_before.data['is_sqlite'])
                self.assertEqual(get_before.data['backup_count'], 0)
                self.assertIsNone(get_before.data['last_backup'])
                self.assertEqual(get_before.data['backups_dir'], str(backups_dir))
                self.assertGreater(get_before.data['db_size_bytes'], 0)

                post_res = self.admin_api.post('/api/backup-db/', {}, format='json')
                self.assertEqual(post_res.status_code, 201, post_res.data)
                self.assertEqual(post_res.data['status'], 'success')
                self.assertTrue(post_res.data['filename'].endswith('.sqlite3'))
                self.assertIn(post_res.data['filename'], post_res.data['message'])

                backup_path = Path(post_res.data['path'])
                self.assertTrue(backup_path.exists())
                self.assertEqual(backup_path.parent, backups_dir)

                conn = sqlite3.connect(str(backup_path))
                try:
                    check = conn.execute("PRAGMA integrity_check").fetchone()
                    self.assertEqual(check[0].lower(), 'ok')
                    row = conn.execute("SELECT label FROM sample").fetchone()
                    self.assertEqual(row[0], 'ok')
                finally:
                    conn.close()

                get_after = self.admin_api.get('/api/backup-db/')
                self.assertEqual(get_after.status_code, 200, get_after.data)
                self.assertTrue(get_after.data['is_sqlite'])
                self.assertEqual(get_after.data['backup_count'], 1)
                self.assertIsNotNone(get_after.data['last_backup'])
                self.assertEqual(get_after.data['last_backup']['filename'], post_res.data['filename'])
                self.assertEqual(get_after.data['last_backup']['size_bytes'], post_res.data['size_bytes'])
                self.assertIsNotNone(get_after.data['last_backup']['created_at'])


class WalletBenefitsExportTests(TestCase):
    def setUp(self):
        self.role_admin, _ = Role.objects.get_or_create(nom='admin', defaults={'label': 'Administrateur', 'point': 100})
        self.admin = Utilisateur.objects.create_user(
            email='wallet_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Wallet',
            role=self.role_admin,
        )
        self.prov = Provenance.objects.create(label='Facebook')
        self.client_obj = Client.objects.create(nom='Client Wallet', numero='0345555555', provenance=self.prov)
        self.mvola = MethodePaiement.objects.create(label='MVola (Telma)')
        self.orange = MethodePaiement.objects.create(label='Orange Money')
        self.cash = MethodePaiement.objects.create(label='Espèces')
        self.baobab = MethodePaiement.objects.create(label='Carte Mastercard / Baobab')
        self.prod_a = Produit.objects.create(nom='Windows 11', prix_achat=Decimal('10000.00'))
        self.prod_b = Produit.objects.create(nom='Office 2021', prix_achat=Decimal('5000.00'))

    def test_normalize_wallet_code(self):
        from sales.wallet_export import normalize_wallet_code

        self.assertEqual(normalize_wallet_code('MVola (Telma)'), 'MVOLA')
        self.assertEqual(normalize_wallet_code('Telma Mobile'), 'MVOLA')
        self.assertEqual(normalize_wallet_code('Orange Money'), 'ORANGE_MONEY')
        self.assertEqual(normalize_wallet_code('Airtel Money'), 'AIRTEL_MONEY')
        self.assertEqual(normalize_wallet_code('Baobab Banque'), 'BAOBAB')
        self.assertEqual(normalize_wallet_code('Virement bancaire'), 'BAOBAB')
        self.assertEqual(normalize_wallet_code('Carte Mastercard'), 'BAOBAB')
        self.assertEqual(normalize_wallet_code('Espèces'), 'CASH')
        self.assertEqual(normalize_wallet_code('espèce'), 'CASH')
        self.assertEqual(normalize_wallet_code('Cash / Main propre'), 'CASH')
        self.assertEqual(normalize_wallet_code('Paiement liquide'), 'CASH')
        self.assertEqual(normalize_wallet_code('Café-Chèque!'), 'CAFE_CHEQUE')
        self.assertEqual(normalize_wallet_code(''), 'AUTRE')
        self.assertEqual(normalize_wallet_code(None), 'AUTRE')
        self.assertEqual(normalize_wallet_code('   ---   '), 'AUTRE')

    def test_par_mois_includes_current_month_when_zero(self):
        from sales.wallet_export import build_wallet_benefits_payload

        now_local = timezone.localtime()
        current_month_key = now_local.strftime('%Y-%m')

        payload = build_wallet_benefits_payload()
        self.assertEqual(payload['mois_courant'], current_month_key)
        self.assertIn(current_month_key, payload['par_mois'])
        self.assertEqual(payload['par_mois'][current_month_key], 0)
        self.assertIsInstance(payload['par_mois'][current_month_key], int)
        self.assertEqual(payload['benefice_mois_courant'], 0)
        self.assertEqual(payload['items'], [])

    def test_export_wallet_benefits_schema_discounts_and_sorting(self):
        import json
        import tempfile
        from pathlib import Path
        from django.test import override_settings
        from sales.wallet_export import export_wallet_benefits

        now_local = timezone.localtime()
        current_month_key = now_local.strftime('%Y-%m')

        # Sale 1 (2026-10, MVola):
        # Line 1: 2 * 25000 = 50000, line discount fixed 5000 => 45000 (cost 2*10000 = 20000)
        # Line 2: 1 * 20000 = 20000 (cost 5000)
        # Subtotal = 65000, order discount 10000 => total = 55000
        # Net benefit = 55000 - 25000 = 30000
        dt_oct = timezone.make_aware(datetime(2026, 10, 15, 10, 30, 0))
        v1 = Vente.objects.create(
            date=dt_oct,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.mvola,
            remise_type='fixed',
            remise_valeur=Decimal('10000.00'),
            remise_montant=Decimal('10000.00'),
        )
        Commande.objects.create(
            vente=v1, produit=self.prod_a, quantite=2,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('10000.00'),
            remise_type='fixed', remise_valeur=Decimal('5000.00'), remise_montant=Decimal('5000.00'),
            date=dt_oct,
        )
        Commande.objects.create(
            vente=v1, produit=self.prod_b, quantite=1,
            prix_unitaire=Decimal('20000.00'), prix_achat=Decimal('5000.00'),
            date=dt_oct,
        )

        # Sale 2 (current month, Orange Money):
        # 1 * 25000.50, cost 10000 => net benefit = 15000.5
        v2 = Vente.objects.create(
            date=now_local,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.orange,
        )
        Commande.objects.create(
            vente=v2, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.50'), prix_achat=Decimal('10000.00'),
            date=now_local,
        )

        # Sale 3 (2026-09, MVola):
        # 1 * 20000, cost 10000 => net benefit = 10000 (ensures par_mois chronological sort)
        dt_sep = timezone.make_aware(datetime(2026, 9, 5, 9, 0, 0))
        v3 = Vente.objects.create(
            date=dt_sep,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.mvola,
        )
        Commande.objects.create(
            vente=v3, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('20000.00'), prix_achat=Decimal('10000.00'),
            date=dt_sep,
        )

        # Sale 4 (2026-10, Espèces -> CASH):
        # 1 * 18000, cost 10000 => amount 18000, benefit 8000
        dt_oct_cash = timezone.make_aware(datetime(2026, 10, 20, 14, 0, 0))
        v4 = Vente.objects.create(
            date=dt_oct_cash,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.cash,
        )
        Commande.objects.create(
            vente=v4, produit=self.prod_b, quantite=1,
            prix_unitaire=Decimal('18000.00'), prix_achat=Decimal('10000.00'),
            date=dt_oct_cash,
        )

        # Sale 5 (2026-10, Carte Mastercard / Baobab -> BAOBAB):
        # 1 * 12000, cost 5000 => amount 12000, benefit 7000
        dt_oct_baobab = timezone.make_aware(datetime(2026, 10, 25, 16, 0, 0))
        v5 = Vente.objects.create(
            date=dt_oct_baobab,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.baobab,
        )
        Commande.objects.create(
            vente=v5, produit=self.prod_b, quantite=1,
            prix_unitaire=Decimal('12000.00'), prix_achat=Decimal('5000.00'),
            date=dt_oct_baobab,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / 'nested' / 'wallet_benefits.json'
            with override_settings(WALLET_EXPORT_PATH=str(out_file), WALLET_EXPORT_MIN_VENTE_ID=0):
                target_path, payload = export_wallet_benefits()

            self.assertEqual(target_path, out_file)
            self.assertTrue(out_file.exists())
            data = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(data, payload)

            self.assertEqual(data['source'], 'licence_pro_madagascar')
            self.assertEqual(data['currency'], 'MGA')
            self.assertIn('updated_at', data)
            self.assertEqual(data['mois_courant'], current_month_key)
            self.assertEqual(data['benefice_total'], 70000.5)
            self.assertEqual(data['benefice_mois_courant'], 15000.5)

            expected_mois_keys = sorted(['2026-09', '2026-10', current_month_key])
            self.assertEqual(list(data['par_mois'].keys()), expected_mois_keys)
            self.assertEqual(data['par_mois']['2026-09'], 10000)
            self.assertEqual(data['par_mois']['2026-10'], 45000)
            self.assertEqual(data['par_mois'][current_month_key], 15000.5)

            # Canonical codes sorted by descending benefit:
            # MVOLA: 30000 + 10000 = 40000
            # ORANGE_MONEY: 15000.5
            # CASH: 8000
            # BAOBAB: 7000
            self.assertEqual(list(data['par_mode_paiement'].items()), [
                ('MVOLA', 40000),
                ('ORANGE_MONEY', 15000.5),
                ('CASH', 8000),
                ('BAOBAB', 7000),
            ])
            # Whole numbers are ints, fractional is float
            self.assertIsInstance(data['par_mois']['2026-10'], int)
            self.assertIsInstance(data['par_mode_paiement']['MVOLA'], int)
            self.assertIsInstance(data['benefice_total'], float)

            # Verify items[] ordered chronologically by (date, id)
            self.assertEqual(data['items'], [
                {
                    'external_ref': f'LPM-VENTE-{v3.id}',
                    'date': '2026-09-05',
                    'amount_mga': 20000,
                    'benefice_mga': 10000,
                    'wallet_code': 'MVOLA',
                    'note': 'Windows 11 — Client Wallet',
                },
                {
                    'external_ref': f'LPM-VENTE-{v1.id}',
                    'date': '2026-10-15',
                    'amount_mga': 55000,
                    'benefice_mga': 30000,
                    'wallet_code': 'MVOLA',
                    'note': '2x Windows 11, Office 2021 — Client Wallet',
                },
                {
                    'external_ref': f'LPM-VENTE-{v4.id}',
                    'date': '2026-10-20',
                    'amount_mga': 18000,
                    'benefice_mga': 8000,
                    'wallet_code': 'CASH',
                    'note': 'Office 2021 — Client Wallet',
                },
                {
                    'external_ref': f'LPM-VENTE-{v5.id}',
                    'date': '2026-10-25',
                    'amount_mga': 12000,
                    'benefice_mga': 7000,
                    'wallet_code': 'BAOBAB',
                    'note': 'Office 2021 — Client Wallet',
                },
                {
                    'external_ref': f'LPM-VENTE-{v2.id}',
                    'date': now_local.strftime('%Y-%m-%d'),
                    'amount_mga': 25000.5,
                    'benefice_mga': 15000.5,
                    'wallet_code': 'ORANGE_MONEY',
                    'note': 'Windows 11 — Client Wallet',
                },
            ])

    def test_min_vente_id_excludes_pre_reset_sales(self):
        import json
        import tempfile
        from pathlib import Path
        from django.test import override_settings
        from sales.wallet_export import build_wallet_benefits_payload, export_wallet_benefits

        now_local = timezone.localtime()
        current_month_key = now_local.strftime('%Y-%m')

        dt_sep = timezone.make_aware(datetime(2026, 9, 5, 9, 0, 0))
        v1 = Vente.objects.create(
            date=dt_sep,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.mvola,
        )
        Commande.objects.create(
            vente=v1, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('30000.00'), prix_achat=Decimal('10000.00'),
            date=dt_sep,
        )

        dt_oct = timezone.make_aware(datetime(2026, 10, 10, 10, 0, 0))
        v2 = Vente.objects.create(
            date=dt_oct,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.orange,
        )
        Commande.objects.create(
            vente=v2, produit=self.prod_a, quantite=1,
            prix_unitaire=Decimal('25000.00'), prix_achat=Decimal('10000.00'),
            date=dt_oct,
        )

        v3 = Vente.objects.create(
            date=now_local,
            client=self.client_obj,
            user_affilie=self.admin,
            methode_paiement=self.cash,
        )
        Commande.objects.create(
            vente=v3, produit=self.prod_b, quantite=1,
            prix_unitaire=Decimal('15000.00'), prix_achat=Decimal('5000.00'),
            date=now_local,
        )

        with override_settings(WALLET_EXPORT_MIN_VENTE_ID=v2.id):
            payload = build_wallet_benefits_payload()

        expected_keys = {
            'source',
            'currency',
            'updated_at',
            'benefice_total',
            'mois_courant',
            'benefice_mois_courant',
            'par_mois',
            'par_mode_paiement',
            'items',
        }
        self.assertEqual(set(payload.keys()), expected_keys)
        self.assertEqual(
            [item['external_ref'] for item in payload['items']],
            [f'LPM-VENTE-{v2.id}', f'LPM-VENTE-{v3.id}'],
        )
        self.assertEqual(payload['benefice_total'], 25000)
        self.assertEqual(payload['benefice_mois_courant'], 10000)
        self.assertNotIn('2026-09', payload['par_mois'])
        self.assertEqual(payload['par_mois']['2026-10'], 15000)
        self.assertEqual(payload['par_mois'][current_month_key], 10000)
        self.assertEqual(
            list(payload['par_mode_paiement'].items()),
            [('ORANGE_MONEY', 15000), ('CASH', 10000)],
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / 'wallet_benefits.json'
            with override_settings(WALLET_EXPORT_PATH=str(out_file), WALLET_EXPORT_MIN_VENTE_ID=v2.id):
                _, exported = export_wallet_benefits()
                self.assertEqual(
                    [item['external_ref'] for item in exported['items']],
                    [f'LPM-VENTE-{v2.id}', f'LPM-VENTE-{v3.id}'],
                )
                _, exported_all = export_wallet_benefits(min_vente_id=0)
                self.assertEqual(
                    [item['external_ref'] for item in exported_all['items']],
                    [f'LPM-VENTE-{v1.id}', f'LPM-VENTE-{v2.id}', f'LPM-VENTE-{v3.id}'],
                )
                data_on_disk = json.loads(out_file.read_text(encoding='utf-8'))
                self.assertEqual(data_on_disk, exported_all)

    def test_signals_schedule_wallet_export_on_commit_create_and_delete(self):
        from unittest.mock import patch

        with patch('sales.signals.trigger_async_wallet_export') as mock_wallet, \
             patch('sales.signals.trigger_async_sheet_sync') as mock_sheet:
            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                v = Vente.objects.create(
                    client=self.client_obj,
                    user_affilie=self.admin,
                    methode_paiement=self.mvola,
                )
            self.assertGreaterEqual(len(callbacks), 1)
            self.assertEqual(mock_wallet.call_count, 1)
            self.assertEqual(mock_sheet.call_count, 1)

            mock_wallet.reset_mock()
            mock_sheet.reset_mock()

            with self.captureOnCommitCallbacks(execute=True) as callbacks_del:
                v.delete()
            self.assertGreaterEqual(len(callbacks_del), 1)
            self.assertEqual(mock_wallet.call_count, 1)
            self.assertEqual(mock_sheet.call_count, 1)

        # Even if instance.date is None on delete/save signal, wallet export still registers
        with patch('sales.signals.trigger_async_wallet_export') as mock_wallet_no_date, \
             patch('sales.signals.trigger_async_sheet_sync') as mock_sheet_no_date:
            from sales.signals import on_vente_change
            dummy = Vente(id=999, date=None)
            with self.captureOnCommitCallbacks(execute=True) as callbacks_no_date:
                on_vente_change(Vente, dummy)
            self.assertEqual(len(callbacks_no_date), 1)
            self.assertEqual(mock_wallet_no_date.call_count, 1)
            self.assertEqual(mock_sheet_no_date.call_count, 0)






