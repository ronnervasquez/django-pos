from django.db import IntegrityError, transaction

from pedidos.models import Pedido

from .models import Pago


class PagoRechazado(Exception):
    def __init__(self, codigo, mensaje, status):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.status = status


@transaction.atomic
def registrar_pago(*, numero, referencia, monto):
    """Marca el pedido como pagado. Devuelve False si la notificación ya estaba procesada."""
    try:
        # El bloqueo serializa notificaciones simultáneas del mismo pedido.
        pedido = Pedido.objects.select_for_update().get(numero=numero)
    except Pedido.DoesNotExist:
        raise PagoRechazado('pedido_no_encontrado', 'El pedido no existe.', 404) from None

    if monto != pedido.total:
        raise PagoRechazado('monto_no_coincide', 'El monto no coincide con el pedido.', 422)

    pago = Pago.objects.filter(pedido=pedido).first()
    if pago:
        if pago.referencia == referencia:
            return False
        raise PagoRechazado('pedido_ya_pagado', 'El pedido ya se pagó con otra referencia.', 409)

    try:
        with transaction.atomic():
            Pago.objects.create(pedido=pedido, referencia=referencia, monto=monto)
    except IntegrityError:
        raise PagoRechazado(
            'referencia_en_uso', 'La referencia pertenece a otro pedido.', 409,
        ) from None

    pedido.pagado = True
    pedido.save(update_fields=['pagado'])
    return True
