from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Comercio(models.Model):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, help_text='Identifica el menú público: /c/slug/')
    activo = models.BooleanField(default=True)
    tasa_bs = models.DecimalField(
        'tasa (Bs por USD)', max_digits=12, decimal_places=4, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.0001'))],
        help_text='Déjala vacía para mostrar los precios solo en USD.',
    )

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class ProductoQuerySet(models.QuerySet):
    def disponibles(self):
        return self.filter(disponible=True)


class Producto(models.Model):
    comercio = models.ForeignKey(Comercio, on_delete=models.CASCADE, related_name='productos')
    nombre = models.CharField(max_length=120)
    precio = models.DecimalField(
        'precio (USD)', max_digits=8, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    foto = models.ImageField(upload_to='productos/', blank=True)
    disponible = models.BooleanField(default=True)

    objects = ProductoQuerySet.as_manager()

    class Meta:
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                fields=['comercio', 'nombre'], name='producto_unico_por_comercio',
            ),
            models.CheckConstraint(
                condition=models.Q(precio__gt=0), name='producto_precio_positivo',
            ),
        ]

    def __str__(self):
        return self.nombre
