from rest_framework import serializers
from django.db import transaction
from django.utils import timezone
from .models import Produit, Prix, Activation


class PrixSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prix
        fields = ['id', 'produit', 'prix', 'created_at', 'is_active']
        read_only_fields = ['created_at']


class ActivationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Activation
        fields = ['id', 'produit', 'description_activation']


class ProduitSerializer(serializers.ModelSerializer):
    prix_actif = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    prix_initial = serializers.DecimalField(max_digits=12, decimal_places=2, write_only=True, required=False)
    prix_vente = serializers.DecimalField(max_digits=12, decimal_places=2, write_only=True, required=False)
    description_activation = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    # Detail fields
    prix_historique = PrixSerializer(source='prix_set', many=True, read_only=True)
    activations = ActivationSerializer(many=True, read_only=True)

    class Meta:
        model = Produit
        fields = [
            'id', 'nom', 'description', 'image', 'lien_achat',
            'prix_achat', 'prix_actif', 'prix_initial', 'prix_vente', 'description_activation',
            'prix_historique', 'activations', 'created_at'
        ]

    def create(self, validated_data):
        prix_vente = validated_data.pop('prix_vente', None)
        prix_init = validated_data.pop('prix_initial', None)
        prix_final = prix_vente if prix_vente is not None else prix_init
        desc_activation = validated_data.pop('description_activation', None)

        with transaction.atomic():
            produit = Produit.objects.create(**validated_data)
            
            # Initial active price
            if prix_final is not None:
                Prix.objects.create(
                    produit=produit,
                    prix=prix_final,
                    is_active=True
                )
            
            # Initial activation guide
            if desc_activation:
                Activation.objects.create(
                    produit=produit,
                    description_activation=desc_activation
                )

        return produit

    def update(self, instance, validated_data):
        prix_vente = validated_data.pop('prix_vente', None)
        prix_init = validated_data.pop('prix_initial', None)
        prix_final = prix_vente if prix_vente is not None else prix_init
        desc_activation = validated_data.pop('description_activation', None)

        with transaction.atomic():
            # Update Produit scalar fields
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

            # Update active selling price if provided and different
            if prix_final is not None:
                current_price = instance.prix_actif
                if current_price is None or float(current_price) != float(prix_final):
                    Prix.objects.filter(produit=instance, is_active=True).update(
                        is_active=False,
                        updated_at=timezone.now()
                    )
                    Prix.objects.create(
                        produit=instance,
                        prix=prix_final,
                        is_active=True
                    )

            # Update or create activation guide if provided (safe against duplicate rows)
            if desc_activation is not None:
                existing_activation = Activation.objects.filter(produit=instance).order_by('id').first()
                if existing_activation:
                    existing_activation.description_activation = desc_activation
                    existing_activation.save(update_fields=['description_activation'])
                else:
                    Activation.objects.create(
                        produit=instance,
                        description_activation=desc_activation
                    )

        # Clear prefetched cache to return fresh relations
        if hasattr(instance, '_prefetched_objects_cache'):
            instance._prefetched_objects_cache.clear()

        return instance
