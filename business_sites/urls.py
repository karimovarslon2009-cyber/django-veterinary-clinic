"""Sayt sahifalarining URL manzillari."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.site_home, name="site_home"),
    path("katalog/", views.catalog, name="catalog"),
    path("aloqa/", views.contact, name="contact"),
    path("staff/payment-proof/<int:inquiry_id>/", views.payment_proof, name="payment_proof"),
    path("robots.txt", views.robots, name="robots"),
    path("sitemap.xml", views.sitemap, name="sitemap"),
    # Eski havolalar (/s/<slug>/...) yangi manzillarga yo‘naltiriladi.
    path("s/<slug:slug>/", views.legacy_redirect, {"target": "site_home"}),
    path("s/<slug:slug>/catalog/", views.legacy_redirect, {"target": "catalog"}),
    path("s/<slug:slug>/contact/", views.legacy_redirect, {"target": "contact"}),
]
