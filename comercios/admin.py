from django.contrib import admin

from .models import Comercio, Producto


@admin.register(Comercio)
class ComercioAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'slug', 'tasa_bs', 'activo']
    prepopulated_fields = {'slug': ['nombre']}


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'comercio', 'precio', 'disponible']
    list_filter = ['comercio', 'disponible']
    list_editable = ['disponible']
    search_fields = ['nombre']
