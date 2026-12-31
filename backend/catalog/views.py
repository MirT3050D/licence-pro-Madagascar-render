from decimal import Decimal, InvalidOperation
import os
import uuid
from django.conf import settings
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from .models import Produit, Prix, Activation
from .serializers import ProduitSerializer, PrixSerializer, ActivationSerializer


ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB


def _is_catalog_admin(user):
    return bool(
        user and (
            user.is_staff or
            user.is_superuser or
            (user.role and user.role.point >= 50) or
            (user.role and user.role.nom == 'admin')
        )
    )


class IsCatalogAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return _is_catalog_admin(request.user)


def _has_valid_image_magic(ext, header):
    if ext == 'png':
        return header.startswith(b'\x89PNG')
    if ext in ('jpg', 'jpeg'):
        return header.startswith(b'\xff\xd8\xff')
    if ext == 'webp':
        return len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP'
    return False


class ProduitViewSet(viewsets.ModelViewSet):
    queryset = Produit.objects.all().prefetch_related('prix_set', 'activations')
    serializer_class = ProduitSerializer
    permission_classes = [IsCatalogAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        query = self.request.query_params.get('search')
        if query:
            qs = qs.filter(nom__icontains=query) | qs.filter(description__icontains=query)
        return qs.order_by('-created_at')

    @action(detail=True, methods=['post'], url_path='changer-prix')
    def changer_prix(self, request, pk=None):
        produit = self.get_object()
        nouveau_prix = request.data.get('prix')

        if nouveau_prix is None:
            return Response({'error': 'Le champ prix est obligatoire.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            val_prix = Decimal(str(nouveau_prix).strip())
            if not val_prix.is_finite() or val_prix < 0:
                raise ValueError()
        except (InvalidOperation, ValueError, TypeError):
            return Response({'error': 'Prix invalide.'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # Désactiver tous les prix précédents pour ce produit
            Prix.objects.filter(produit=produit, is_active=True).update(
                is_active=False,
                updated_at=timezone.now()
            )

            # Créer le nouveau prix actif
            prix_obj = Prix.objects.create(
                produit=produit,
                prix=val_prix,
                is_active=True
            )

        return Response(PrixSerializer(prix_obj).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='activation')
    def guide_activation(self, request, pk=None):
        produit = self.get_object()
        if request.method == 'GET':
            activation = produit.activations.first()
            if not activation:
                return Response({'description_activation': ''})
            return Response(ActivationSerializer(activation).data)

        desc = request.data.get('description_activation', '')
        activation = Activation.objects.filter(produit=produit).order_by('id').first()
        if activation:
            activation.description_activation = desc
            activation.save(update_fields=['description_activation'])
        else:
            activation = Activation.objects.create(
                produit=produit,
                description_activation=desc
            )
        return Response(ActivationSerializer(activation).data)

    @action(detail=True, methods=['post'], url_path='upload-image')
    def upload_image(self, request, pk=None):
        produit = self.get_object()
        file_obj = request.FILES.get('image')
        image_url = request.data.get('image_url') or request.data.get('image')

        if file_obj:
            filename_orig = file_obj.name or ''
            if '.' not in filename_orig:
                return Response(
                    {'error': 'Extension de fichier non autorisée. Utilisez PNG, JPG, JPEG ou WebP.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ext = filename_orig.rsplit('.', 1)[-1].lower()
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                return Response(
                    {'error': 'Extension de fichier non autorisée. Utilisez PNG, JPG, JPEG ou WebP.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if file_obj.size > MAX_IMAGE_SIZE:
                return Response(
                    {'error': 'Fichier trop volumineux (maximum 5 Mo).'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            header = file_obj.read(12)
            file_obj.seek(0)
            if not _has_valid_image_magic(ext, header):
                return Response(
                    {'error': 'Contenu du fichier image invalide ou corrompu.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            filename = f"prod_{produit.id}_{uuid.uuid4().hex[:6]}.{ext}"
            save_dir = settings.MEDIA_ROOT / 'produits'
            os.makedirs(save_dir, exist_ok=True)
            file_path = save_dir / filename
            with open(file_path, 'wb+') as destination:
                for chunk in file_obj.chunks():
                    destination.write(chunk)
            produit.image = f"/media/produits/{filename}"
            produit.save()
            return Response(ProduitSerializer(produit).data)
        elif image_url:
            if not isinstance(image_url, str):
                return Response({'error': 'URL d\'image invalide.'}, status=status.HTTP_400_BAD_REQUEST)
            cleaned_url = image_url.strip()
            if not cleaned_url.lower().startswith(('http://', 'https://')):
                return Response(
                    {'error': 'L\'URL de l\'image doit commencer par http:// ou https://.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            produit.image = cleaned_url
            produit.save()
            return Response(ProduitSerializer(produit).data)
        else:
            return Response({'error': 'Aucun fichier image ou URL fourni.'}, status=status.HTTP_400_BAD_REQUEST)


class PrixViewSet(viewsets.ModelViewSet):
    queryset = Prix.objects.all()
    serializer_class = PrixSerializer
    permission_classes = [IsCatalogAdminOrReadOnly]


class ActivationViewSet(viewsets.ModelViewSet):
    queryset = Activation.objects.all()
    serializer_class = ActivationSerializer
    permission_classes = [IsCatalogAdminOrReadOnly]
