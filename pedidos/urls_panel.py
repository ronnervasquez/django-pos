from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

app_name = 'panel'

urlpatterns = [
    path('', views.panel_pedidos, name='pedidos'),
    path('pedidos/<slug:numero>/estado/', views.panel_cambiar_estado, name='cambiar-estado'),
    path('login/', LoginView.as_view(template_name='panel/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
]
