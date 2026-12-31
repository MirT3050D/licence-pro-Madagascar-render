from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MethodePaiementViewSet,
    FournisseurViewSet,
    VenteViewSet,
    DashboardView,
    MediaBuyerCommissionConfigView,
    CommunityManagerCommissionConfigView,
    CommunityManagerCommissionRuleListCreateView,
    CommunityManagerCommissionRuleDetailView,
    SyncDatabaseView,
    GoogleSheetSyncView,
)

router = DefaultRouter()
router.register(r'methodes-paiement', MethodePaiementViewSet, basename='methode-paiement')
router.register(r'fournisseurs', FournisseurViewSet, basename='fournisseur')
router.register(r'', VenteViewSet, basename='vente')

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='dashboard-stats'),
    path('sync/', SyncDatabaseView.as_view(), name='sync-database'),
    path('google-sheet-sync/', GoogleSheetSyncView.as_view(), name='google-sheet-sync'),
    path('commission-cm/rules/', CommunityManagerCommissionRuleListCreateView.as_view(), name='commission-cm-rules-list'),
    path('commission-cm/rules/<int:pk>/', CommunityManagerCommissionRuleDetailView.as_view(), name='commission-cm-rules-detail'),
    path('commission-cm/', CommunityManagerCommissionConfigView.as_view(), name='commission-cm-config'),
    path('cm-commission/', CommunityManagerCommissionConfigView.as_view(), name='cm-commission-config'),
    path('commission-media-buyer/', MediaBuyerCommissionConfigView.as_view(), name='commission-media-buyer-config'),
    path('media-buyer-commission/', MediaBuyerCommissionConfigView.as_view(), name='media-buyer-commission-config'),
    path('', include(router.urls)),
]

