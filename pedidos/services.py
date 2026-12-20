from django.db import transaction

from .models import ItemPedido, Pedido


@transaction.atomic
def crear_pedido(*, comercio, nombre_cliente, telefono, lineas):
    """Crea el pedido con sus ítems. `lineas` es una lista de (producto, cantidad)."""
    if not lineas:
        raise ValueError('El pedido necesita al menos un producto.')
    if any(producto.comercio_id != comercio.pk for producto, _ in lineas):
        raise ValueError('Todos los productos deben ser del mismo comercio.')

    pedido = Pedido.objects.create(
        comercio=comercio,
        nombre_cliente=nombre_cliente,
        telefono=telefono,
        tasa_bs=comercio.tasa_bs,
        total=sum(producto.precio * cantidad for producto, cantidad in lineas),
    )
    ItemPedido.objects.bulk_create(
        ItemPedido(
            pedido=pedido, producto=producto, nombre=producto.nombre,
            precio_unitario=producto.precio, cantidad=cantidad,
        )
        for producto, cantidad in lineas
    )
    return pedido


def cambiar_estado(*, pedido, estado):
    pedido.estado = estado
    # update_fields evita pisar `pagado` si la pasarela notifica al mismo tiempo.
    pedido.save(update_fields=['estado'])
