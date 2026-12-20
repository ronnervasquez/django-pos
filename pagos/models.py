from django.db import models


class Pago(models.Model):
    # Las dos restricciones únicas impiden duplicar pagos aunque fallara la lógica de la app.
    pedido = models.OneToOneField('pedidos.Pedido', on_delete=models.PROTECT, related_name='pago')
    referencia = models.CharField(max_length=100, unique=True)
    monto = models.DecimalField('monto (USD)', max_digits=10, decimal_places=2)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']

    def __str__(self):
        return self.referencia
