from django.contrib import admin

from .models import ItemPedido, Pedido


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    can_delete = False
    readonly_fields = ['producto', 'nombre', 'precio_unitario', 'cantidad']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ['numero', 'comercio', 'nombre_cliente', 'total', 'estado', 'pagado', 'creado_en']
    list_filter = ['comercio', 'estado', 'pagado']
    search_fields = ['numero', 'nombre_cliente', 'telefono']
    readonly_fields = ['numero', 'comercio', 'total', 'tasa_bs', 'pagado', 'creado_en']
    inlines = [ItemPedidoInline]

    def has_add_permission(self, request):
        return False
