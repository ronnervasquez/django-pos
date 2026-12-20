from django.db import models
from django.urls import reverse
from django.utils.crypto import get_random_string

# Sin 0/O ni 1/I/L, que se confunden al dictarlos o copiarlos.
ALFABETO_NUMERO = '23456789ABCDEFGHJKMNPQRSTUVWXYZ'


def generar_numero():
    """Número aleatorio: quien no lo tiene no puede adivinar pedidos ajenos."""
    return get_random_string(8, ALFABETO_NUMERO)


class PedidoQuerySet(models.QuerySet):
    def activos(self):
        return self.exclude(estado=Pedido.Estado.ENTREGADO)

    def con_items(self):
        return self.prefetch_related('items')


class Pedido(models.Model):
    class Estado(models.TextChoices):
        RECIBIDO = 'recibido', 'Recibido'
        EN_PREPARACION = 'en_preparacion', 'En preparación'
        LISTO = 'listo', 'Listo'
        ENTREGADO = 'entregado', 'Entregado'

    comercio = models.ForeignKey(
        'comercios.Comercio', on_delete=models.PROTECT, related_name='pedidos',
    )
    numero = models.CharField(
        'número', max_length=8, unique=True, default=generar_numero, editable=False,
    )
    nombre_cliente = models.CharField(max_length=80)
    telefono = models.CharField('teléfono', max_length=20)
    estado = models.CharField(max_length=20, choices=Estado, default=Estado.RECIBIDO)
    total = models.DecimalField('total (USD)', max_digits=10, decimal_places=2)
    tasa_bs = models.DecimalField(
        'tasa (Bs por USD)', max_digits=12, decimal_places=4, null=True, blank=True,
        help_text='Tasa del comercio al hacer el pedido. Solo informativa: se cobra en USD.',
    )
    pagado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = PedidoQuerySet.as_manager()

    class Meta:
        ordering = ['-creado_en', '-pk']
        indexes = [models.Index(fields=['comercio', 'estado', '-creado_en'])]

    def __str__(self):
        return self.numero

    def get_absolute_url(self):
        return reverse('cliente:pedido', args=[self.comercio.slug, self.numero])

    def _estado_vecino(self, paso):
        estados = list(self.Estado)
        posicion = estados.index(self.estado) + paso
        return estados[posicion] if 0 <= posicion < len(estados) else None

    @property
    def estado_siguiente(self):
        return self._estado_vecino(1)

    @property
    def estado_anterior(self):
        return self._estado_vecino(-1)


class ItemPedido(models.Model):
    """Guarda nombre y precio del momento: editar el menú no altera pedidos ya hechos."""

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey('comercios.Producto', on_delete=models.SET_NULL, null=True)
    nombre = models.CharField(max_length=120)
    precio_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    cantidad = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['pk']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0), name='item_cantidad_positiva',
            ),
        ]

    def __str__(self):
        return f'{self.cantidad} x {self.nombre}'

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad
