"""
URL configuration for Nyra project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from products import views as prod_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', prod_views.dashboard, name='home'),
    path('policies/', prod_views.policies_view, name='policies_root'),
    path('track-activity/', prod_views.track_activity, name='track_activity_root'),
    path('', include('accounts.urls')),
    path('products/', include('products.urls')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
