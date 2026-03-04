

from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),          # Dashboard view
    path('sell/', views.sell_by_barcode, name='sell_by_barcode'),  # Sell view
]
