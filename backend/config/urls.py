"""
URL configuration for config project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from django.http import JsonResponse

def home_view(request):
    return JsonResponse({
        "status": "online",
        "app": "Licence Pro Madagascar API",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/api/auth/",
            "produits": "/api/produits/",
            "clients": "/api/clients/",
            "ventes": "/api/ventes/",
            "admin": "/admin/"
        }
    })

from rest_framework.routers import DefaultRouter
from sales.views import MethodePaiementViewSet, FournisseurViewSet, SyncDatabaseView, BackupDatabaseView

payment_router = DefaultRouter()
payment_router.register(r'', MethodePaiementViewSet, basename='methode-paiement-direct')

fournisseur_router = DefaultRouter()
fournisseur_router.register(r'', FournisseurViewSet, basename='fournisseur-direct')

urlpatterns = [
    path('', home_view, name='home'),
    path('api/', home_view, name='api-home'),
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/auth/', include('accounts.urls')),
    path('api/accounts/', include('accounts.urls')),
    path('api/clients/', include('clients.urls')),
    path('api/produits/', include('catalog.urls')),
    path('api/ventes/', include('sales.urls')),
    path('api/sync/', include([
        path('', SyncDatabaseView.as_view(), name='sync-database-root')
    ])),
    path('api/backup-db/', BackupDatabaseView.as_view(), name='backup-database'),
    path('api/methodes-paiement/', include(payment_router.urls)),
    path('api/fournisseurs/', include(fournisseur_router.urls)),
]

# Media files serving
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
