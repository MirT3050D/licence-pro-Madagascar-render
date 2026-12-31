from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Role, Utilisateur
from clients.models import Client
from sales.models import MethodePaiement, Vente


class AccountSecurityTests(TestCase):
    def setUp(self):
        self.role_admin = Role.objects.create(nom='admin', label='Administrateur', point=50)
        self.role_mb = Role.objects.create(nom='media_buyer', label='Media Buyer', point=10)
        self.admin = Utilisateur.objects.create_user(
            email='admin@example.com',
            password='AdminPassword123!',
            nom='Admin',
            prenom='Root',
            role=self.role_admin,
            is_staff=True,
            is_superuser=True,
            is_active=True,
        )
        self.member = Utilisateur.objects.create_user(
            email='member@example.com',
            password='MemberPassword123!',
            nom='Member',
            prenom='Alice',
            role=self.role_mb,
            is_active=True,
        )
        self.inactive = Utilisateur.objects.create_user(
            email='pending@example.com',
            password='PendingPassword123!',
            nom='Pending',
            prenom='Bob',
            role=self.role_mb,
            is_active=False,
        )
        self.client_api = APIClient()

    def test_create_and_update_user_hashes_password_and_ignores_is_superuser(self):
        self.client_api.force_authenticate(user=self.admin)

        create_res = self.client_api.post('/api/auth/users/', {
            'nom': 'Rakoto',
            'prenom': 'Jean',
            'numero': '0341234567',
            'email': 'jean@example.com',
            'password': 'PlainPassword123!',
            'role_id': self.role_mb.id,
            'is_superuser': True,
            'is_staff': True,
        }, format='json')
        self.assertEqual(create_res.status_code, 201, create_res.data)

        created = Utilisateur.objects.get(email='jean@example.com')
        self.assertTrue(created.check_password('PlainPassword123!'))
        self.assertNotEqual(created.password, 'PlainPassword123!')
        self.assertFalse(created.is_superuser)
        self.assertFalse(created.is_staff)

        patch_res = self.client_api.patch(f'/api/auth/users/{created.id}/', {
            'password': 'NewPassword456!',
            'is_superuser': True,
            'is_staff': True,
        }, format='json')
        self.assertEqual(patch_res.status_code, 200, patch_res.data)

        created.refresh_from_db()
        self.assertTrue(created.check_password('NewPassword456!'))
        self.assertFalse(created.check_password('PlainPassword123!'))
        self.assertNotEqual(created.password, 'NewPassword456!')
        self.assertFalse(created.is_superuser)
        self.assertFalse(created.is_staff)

    def test_login_generic_error_and_inactive_check_after_password(self):
        unknown_res = self.client_api.post('/api/auth/login/', {
            'email': 'unknown@example.com',
            'password': 'WrongPassword!',
        }, format='json')
        self.assertEqual(unknown_res.status_code, 400)
        self.assertEqual(str(unknown_res.data['detail'][0]), "Email ou mot de passe incorrect.")

        wrong_pwd_res = self.client_api.post('/api/auth/login/', {
            'email': 'member@example.com',
            'password': 'WrongPassword!',
        }, format='json')
        self.assertEqual(wrong_pwd_res.status_code, 400)
        self.assertEqual(str(wrong_pwd_res.data['detail'][0]), "Email ou mot de passe incorrect.")

        # Wrong password on inactive account must NOT leak pending-approval status
        inactive_wrong_pwd = self.client_api.post('/api/auth/login/', {
            'email': 'pending@example.com',
            'password': 'WrongPassword!',
        }, format='json')
        self.assertEqual(inactive_wrong_pwd.status_code, 400)
        self.assertEqual(str(inactive_wrong_pwd.data['detail'][0]), "Email ou mot de passe incorrect.")

        # Correct password on inactive account reveals pending-approval message
        inactive_right_pwd = self.client_api.post('/api/auth/login/', {
            'email': 'PENDING@example.com',
            'password': 'PendingPassword123!',
        }, format='json')
        self.assertEqual(inactive_right_pwd.status_code, 400)
        self.assertIn("en attente d'approbation", str(inactive_right_pwd.data['detail'][0]))

        # Case-insensitive email login succeeds for active user
        ok_res = self.client_api.post('/api/auth/login/', {
            'email': 'MEMBER@EXAMPLE.COM',
            'password': 'MemberPassword123!',
        }, format='json')
        self.assertEqual(ok_res.status_code, 200, ok_res.data)
        self.assertIn('access', ok_res.data)

    def test_non_admin_user_list_restricted_to_self(self):
        self.client_api.force_authenticate(user=self.member)

        res = self.client_api.get('/api/auth/users/')
        self.assertEqual(res.status_code, 200)
        results = res.data.get('results', res.data) if isinstance(res.data, dict) else res.data
        self.assertEqual([u['id'] for u in results], [self.member.id])

        # Search parameter must not widen queryset to other users
        search_res = self.client_api.get('/api/auth/users/?search=Admin')
        self.assertEqual(search_res.status_code, 200)
        search_results = search_res.data.get('results', search_res.data) if isinstance(search_res.data, dict) else search_res.data
        self.assertEqual(search_results, [])

    def test_register_bootstrap_checks_any_existing_user(self):
        # Remove active users, leaving only inactive user
        Utilisateur.objects.exclude(id=self.inactive.id).delete()

        res = self.client_api.post('/api/auth/register/', {
            'nom': 'Second',
            'prenom': 'User',
            'numero': '0349999999',
            'email': 'second@example.com',
            'password': 'Password123!',
            'password_confirm': 'Password123!',
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        user = Utilisateur.objects.get(email='second@example.com')
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_active)


class ProfileSelfUpdateTests(TestCase):
    def setUp(self):
        self.role_mb = Role.objects.create(nom='media_buyer', label='Media Buyer', point=10)
        self.user = Utilisateur.objects.create_user(
            email='alice@example.com',
            password='OldPassword123!',
            nom='Rakoto',
            prenom='Alice',
            numero='0341111111',
            role=self.role_mb,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )
        self.other = Utilisateur.objects.create_user(
            email='bob@example.com',
            password='BobPassword123!',
            nom='Rabe',
            prenom='Bob',
            role=self.role_mb,
            is_active=True,
        )
        self.client_api = APIClient()
        self.client_api.force_authenticate(user=self.user)

    def test_patch_profile_and_me_update_fields_and_ignore_privileges(self):
        res = self.client_api.patch('/api/auth/profile/', {
            'nom': '  Rasoanirina  ',
            'prenom': '  Alicia  ',
            'numero': '  0342222222  ',
            'email': '  ALICIA@EXAMPLE.COM  ',
            'is_superuser': True,
            'is_staff': True,
            'is_active': False,
            'role': None,
        }, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['status'], 'success')
        self.assertEqual(res.data['message'], 'Profil mis à jour avec succès.')

        self.user.refresh_from_db()
        self.assertEqual(self.user.nom, 'Rasoanirina')
        self.assertEqual(self.user.prenom, 'Alicia')
        self.assertEqual(self.user.numero, '0342222222')
        self.assertEqual(self.user.email, 'alicia@example.com')
        self.assertFalse(self.user.is_superuser)
        self.assertFalse(self.user.is_staff)
        self.assertTrue(self.user.is_active)
        self.assertEqual(self.user.role, self.role_mb)

        me_res = self.client_api.patch('/api/auth/me/', {
            'nom': 'Randria',
            'prenom': 'Alice',
            'numero': '0343333333',
            'email': 'alice.new@example.com',
            'is_superuser': True,
        }, format='json')
        self.assertEqual(me_res.status_code, 200, me_res.data)
        self.assertEqual(me_res.data['user']['nom'], 'Randria')

        self.user.refresh_from_db()
        self.assertEqual(self.user.nom, 'Randria')
        self.assertEqual(self.user.prenom, 'Alice')
        self.assertEqual(self.user.numero, '0343333333')
        self.assertEqual(self.user.email, 'alice.new@example.com')
        self.assertFalse(self.user.is_superuser)

    def test_patch_profile_rejects_duplicate_email_case_insensitive(self):
        res = self.client_api.patch('/api/auth/profile/', {
            'email': 'BOB@EXAMPLE.COM',
        }, format='json')
        self.assertEqual(res.status_code, 400, res.data)

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'alice@example.com')

        # Empty required fields also return 400
        for field in ('nom', 'prenom', 'email'):
            empty_res = self.client_api.patch('/api/auth/profile/', {field: '   '}, format='json')
            self.assertEqual(empty_res.status_code, 400, empty_res.data)

    def test_patch_profile_password_change_validation(self):
        # Missing old_password
        res_missing = self.client_api.patch('/api/auth/profile/', {
            'new_password': 'NewPassword456!',
        }, format='json')
        self.assertEqual(res_missing.status_code, 400, res_missing.data)

        # Wrong old_password
        res_wrong = self.client_api.patch('/api/auth/profile/', {
            'old_password': 'WrongPassword!',
            'new_password': 'NewPassword456!',
        }, format='json')
        self.assertEqual(res_wrong.status_code, 400, res_wrong.data)

        # Short new_password
        res_short = self.client_api.patch('/api/auth/profile/', {
            'old_password': 'OldPassword123!',
            'new_password': '12345',
        }, format='json')
        self.assertEqual(res_short.status_code, 400, res_short.data)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldPassword123!'))

        # Valid password change
        res_ok = self.client_api.patch('/api/auth/profile/', {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword456!',
        }, format='json')
        self.assertEqual(res_ok.status_code, 200, res_ok.data)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewPassword456!'))
        self.assertFalse(self.user.check_password('OldPassword123!'))

    def test_get_profile_returns_total_clients_and_up_to_10_recent_sales(self):
        client_a = Client.objects.create(nom='Client A')
        client_b = Client.objects.create(nom='Client B')
        methode = MethodePaiement.objects.create(label='MVola')

        now = timezone.now()
        for i in range(12):
            Vente.objects.create(
                client=client_a if i % 2 == 0 else client_b,
                user_affilie=self.user,
                methode_paiement=methode,
                date=now - timedelta(minutes=i),
            )

        res = self.client_api.get('/api/auth/profile/')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['statistiques']['total_clients'], 2)
        self.assertEqual(res.data['statistiques']['total_ventes'], 12)
        self.assertEqual(len(res.data['ventes_recentes']), 10)
        dates = [sale['date'] for sale in res.data['ventes_recentes']]
        self.assertEqual(dates, sorted(dates, reverse=True))

