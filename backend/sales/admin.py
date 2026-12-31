from django.contrib import admin
from .models import MethodePaiement, Fournisseur, Vente, Commande, MediaBuyerCommission, CommunityManagerCommission


class CommandeInline(admin.TabularInline):
    model = Commande
    extra = 1
    fields = ('produit', 'fournisseur', 'numero_commande_fournisseur', 'quantite', 'prix_unitaire', 'prix_achat', 'date')


@admin.register(MethodePaiement)
class MethodePaiementAdmin(admin.ModelAdmin):
    list_display = ('id', 'label', 'details', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('label', 'details')


@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ('id', 'nom', 'contact', 'site_web', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('nom', 'contact', 'site_web', 'notes')


@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ('id', 'fournisseur', 'numero_commande_fournisseur', 'date', 'client', 'user_affilie', 'methode_paiement', 'get_total')
    list_filter = ('date', 'fournisseur', 'methode_paiement', 'user_affilie')
    search_fields = ('client__nom', 'user_affilie__email', 'user_affilie__nom', 'fournisseur__nom', 'numero_commande_fournisseur')
    inlines = [CommandeInline]

    @admin.display(description='Total')
    def get_total(self, obj):
        return f"{obj.total} Ar"


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ('id', 'vente', 'produit', 'fournisseur', 'numero_commande_fournisseur', 'quantite', 'prix_unitaire', 'prix_achat', 'get_sous_total', 'date')
    list_filter = ('date', 'produit', 'fournisseur')
    search_fields = ('produit__nom', 'vente__client__nom', 'fournisseur__nom', 'numero_commande_fournisseur')

    @admin.display(description='Sous-total')
    def get_sous_total(self, obj):
        return f"{obj.sous_total} Ar"


@admin.register(MediaBuyerCommission)
class MediaBuyerCommissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'cout_pub', 'regle_ca', 'regle_benefice', 'seuil_marge', 'base_recouvrement', 'is_active', 'updated_at')
    filter_horizontal = ('provenances',)


@admin.register(CommunityManagerCommission)
class CommunityManagerCommissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'nom', 'taux_commission', 'date_debut', 'date_fin', 'is_active', 'updated_at')
    list_filter = ('is_active', 'date_debut', 'date_fin')
    search_fields = ('nom', 'notes')
    filter_horizontal = ('provenances',)
