from django.contrib import admin

from .models import Pago


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    """Solo lectura: los pagos entran únicamente por la notificación firmada."""

    list_display = ['referencia', 'pedido', 'monto', 'creado_en']
    search_fields = ['referencia', 'pedido__numero']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
