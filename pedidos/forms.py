from django import forms
from django.core.validators import RegexValidator

from .models import Pedido

CANTIDAD_MAXIMA = 50


class PedidoForm(forms.Form):
    """Datos del cliente más un campo de cantidad por cada producto disponible del comercio."""

    nombre_cliente = forms.CharField(
        label='Tu nombre', max_length=80,
        widget=forms.TextInput(attrs={'autocomplete': 'name'}),
    )
    telefono = forms.CharField(
        label='Teléfono', max_length=20,
        validators=[RegexValidator(r'^\+?[0-9][0-9 ()\-]{6,18}$', 'Escribe un teléfono válido.')],
        widget=forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}),
    )

    def __init__(self, *args, comercio, **kwargs):
        super().__init__(*args, **kwargs)
        self.lineas = []
        self.productos = list(comercio.productos.disponibles())
        for producto in self.productos:
            self.fields[f'cantidad_{producto.pk}'] = forms.IntegerField(
                label=f'Cantidad de {producto.nombre}', required=False, initial=0,
                min_value=0, max_value=CANTIDAD_MAXIMA,
                widget=forms.NumberInput(attrs={
                    'inputmode': 'numeric',
                    'data-centavos': str(int(producto.precio * 100)),
                }),
            )

    def menu(self):
        return [(producto, self[f'cantidad_{producto.pk}']) for producto in self.productos]

    def clean(self):
        datos = super().clean()
        # El menú pudo cambiar mientras el cliente elegía: avisar en vez de omitir el producto.
        for campo, valor in self.data.items():
            if (campo.startswith('cantidad_') and campo not in self.fields
                    and valor not in ('', '0')):
                raise forms.ValidationError(
                    'Un producto que elegiste ya no está disponible. Revisa tu pedido.'
                )
        self.lineas = [
            (producto, datos[f'cantidad_{producto.pk}'])
            for producto in self.productos if datos.get(f'cantidad_{producto.pk}')
        ]
        if not self.lineas and not self.errors:
            raise forms.ValidationError('Elige al menos un producto.')
        return datos


class CambiarEstadoForm(forms.Form):
    estado = forms.ChoiceField(choices=Pedido.Estado.choices)
