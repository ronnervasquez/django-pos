from django.urls import path

from . import views

app_name = 'cliente'

urlpatterns = [
    path('', views.menu, name='menu'),
    path('pedido/', views.buscar_pedido, name='buscar'),
    path('pedido/<slug:numero>/', views.ver_pedido, name='pedido'),
]
