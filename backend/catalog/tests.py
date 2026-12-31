import tempfile
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import Role, Utilisateur
from catalog.models import Produit, Prix, Activation
from catalog.serializers import ProduitSerializer


class CatalogLogicAndSecurityTests(TestCase):
    def setUp(self):
        self.role_admin = Role.objects.create(nom='admin', label='Administrateur', point=100)
        self.role_vendeur = Role.objects.create(nom='vendeur', label='Vendeur', point=10)
        self.admin = Utilisateur.objects.create_user(
            email='cat_admin@test.com',
            password='password123',
            nom='Admin',
            prenom='Catalog',
            role=self.role_admin,
        )
        self.vendeur = Utilisateur.objects.create_user(
            email='cat_vendeur@test.com',
            password='password123',
            nom='Vendeur',
            prenom='Catalog',
            role=self.role_vendeur,
        )
        self.admin_api = APIClient()
        self.admin_api.force_authenticate(user=self.admin)
        self.vendeur_api = APIClient()
        self.vendeur_api.force_authenticate(user=self.vendeur)

        self.produit = Produit.objects.create(
            nom='Windows 11 Pro',
            description='Licence Pro',
            prix_achat=Decimal('10000.00'),
        )
        self.prix = Prix.objects.create(
            produit=self.produit,
            prix=Decimal('25000.00'),
            is_active=True,
        )

    def test_produit_serializer_accepts_both_prix_vente_and_prix_initial(self):
        # Create with both keys must not raise TypeError and prefers prix_vente
        ser = ProduitSerializer(data={
            'nom': 'Office 2024',
            'prix_achat': '12000.00',
            'prix_vente': '40000.00',
            'prix_initial': '30000.00',
        })
        self.assertTrue(ser.is_valid(), ser.errors)
        created = ser.save()
        self.assertEqual(created.prix_actif, Decimal('40000.00'))

        # Update with both keys must not raise TypeError and prefers prix_vente
        upd = ProduitSerializer(created, data={
            'prix_vente': '45000.00',
            'prix_initial': '35000.00',
        }, partial=True)
        self.assertTrue(upd.is_valid(), upd.errors)
        updated = upd.save()
        self.assertEqual(updated.prix_actif, Decimal('45000.00'))

    def test_changer_prix_validation(self):
        for bad in ('NaN', 'Infinity', '-Infinity', '-100', 'abc', ''):
            res = self.admin_api.post(
                f'/api/produits/{self.produit.id}/changer-prix/',
                {'prix': bad},
                format='json',
            )
            self.assertEqual(res.status_code, 400, f"Expected 400 for prix={bad!r}, got {res.status_code}")

        ok = self.admin_api.post(
            f'/api/produits/{self.produit.id}/changer-prix/',
            {'prix': '35000.50'},
            format='json',
        )
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual(Decimal(str(ok.data['prix'])), Decimal('35000.50'))
        self.assertEqual(self.produit.prix_actif, Decimal('35000.50'))

    def test_activation_update_safe_with_duplicate_rows(self):
        a1 = Activation.objects.create(produit=self.produit, description_activation='First')
        a2 = Activation.objects.create(produit=self.produit, description_activation='Second')

        # Via guide_activation POST
        res = self.admin_api.post(
            f'/api/produits/{self.produit.id}/activation/',
            {'description_activation': 'Updated via endpoint'},
            format='json',
        )
        self.assertEqual(res.status_code, 200, res.data)
        a1.refresh_from_db()
        a2.refresh_from_db()
        self.assertEqual(a1.description_activation, 'Updated via endpoint')
        self.assertEqual(a2.description_activation, 'Second')

        # Via ProduitSerializer.update()
        ser = ProduitSerializer(
            self.produit,
            data={'description_activation': 'Updated via serializer'},
            partial=True,
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        ser.save()
        a1.refresh_from_db()
        self.assertEqual(a1.description_activation, 'Updated via serializer')

    def test_upload_image_validation(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tempfile.Path(tmp_media) if hasattr(tempfile, 'Path') else __import__('pathlib').Path(tmp_media)):
                # Disallowed extensions (.exe, .svg, no ext)
                for fname in ('malware.exe', 'xss.svg', 'noext'):
                    f = SimpleUploadedFile(fname, b'\x89PNG\r\n\x1a\n1234', content_type='application/octet-stream')
                    res = self.admin_api.post(
                        f'/api/produits/{self.produit.id}/upload-image/',
                        {'image': f},
                        format='multipart',
                    )
                    self.assertEqual(res.status_code, 400, f"Expected 400 for {fname}")

                # > 5MB
                big_content = b'\x89PNG\r\n\x1a\n' + (b'0' * (5 * 1024 * 1024 + 1))
                big_file = SimpleUploadedFile('big.png', big_content, content_type='image/png')
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image': big_file},
                    format='multipart',
                )
                self.assertEqual(res.status_code, 400)

                # Fake magic bytes
                fake_png = SimpleUploadedFile('fake.png', b'not a real png file', content_type='image/png')
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image': fake_png},
                    format='multipart',
                )
                self.assertEqual(res.status_code, 400)

                # javascript: URL rejected
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image_url': 'javascript:alert(1)'},
                    format='json',
                )
                self.assertEqual(res.status_code, 400)

                # data: URL rejected
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image_url': 'data:image/svg+xml,<svg></svg>'},
                    format='json',
                )
                self.assertEqual(res.status_code, 400)

                # Valid PNG accepted
                valid_png = SimpleUploadedFile('ok.png', b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', content_type='image/png')
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image': valid_png},
                    format='multipart',
                )
                self.assertEqual(res.status_code, 200, res.data)
                self.assertTrue(res.data['image'].startswith('/media/produits/'))

                # Valid https:// URL accepted
                res = self.admin_api.post(
                    f'/api/produits/{self.produit.id}/upload-image/',
                    {'image_url': 'https://example.com/image.png'},
                    format='json',
                )
                self.assertEqual(res.status_code, 200, res.data)
                self.assertEqual(res.data['image'], 'https://example.com/image.png')

    def test_non_admin_forbidden_on_catalog_writes_but_can_read(self):
        # Reads allowed
        self.assertEqual(self.vendeur_api.get('/api/produits/').status_code, 200)
        self.assertEqual(self.vendeur_api.get(f'/api/produits/{self.produit.id}/').status_code, 200)
        self.assertEqual(self.vendeur_api.get(f'/api/produits/{self.produit.id}/activation/').status_code, 200)
        self.assertEqual(self.vendeur_api.get('/api/produits/prix/').status_code, 200)
        self.assertEqual(self.vendeur_api.get('/api/produits/activations/').status_code, 200)

        # Writes forbidden
        self.assertEqual(self.vendeur_api.post('/api/produits/', {'nom': 'X', 'prix_achat': '100'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.patch(f'/api/produits/{self.produit.id}/', {'nom': 'Y'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.delete(f'/api/produits/{self.produit.id}/').status_code, 403)
        self.assertEqual(self.vendeur_api.post(f'/api/produits/{self.produit.id}/changer-prix/', {'prix': '999'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.post(f'/api/produits/{self.produit.id}/activation/', {'description_activation': 'nope'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.post(f'/api/produits/{self.produit.id}/upload-image/', {'image_url': 'https://example.com/a.png'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.post('/api/produits/prix/', {'produit': self.produit.id, 'prix': '100'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.patch(f'/api/produits/prix/{self.prix.id}/', {'prix': '100'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.delete(f'/api/produits/prix/{self.prix.id}/').status_code, 403)
        act = Activation.objects.create(produit=self.produit, description_activation='guide')
        self.assertEqual(self.vendeur_api.post('/api/produits/activations/', {'produit': self.produit.id, 'description_activation': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.patch(f'/api/produits/activations/{act.id}/', {'description_activation': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.vendeur_api.delete(f'/api/produits/activations/{act.id}/').status_code, 403)
