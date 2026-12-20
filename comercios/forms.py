from django import forms

from .models import Comercio, Producto

FOTO_MAXIMA_MB = 5


class TasaForm(forms.ModelForm):
    class Meta:
        model = Comercio
        fields = ['tasa_bs']


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'precio', 'foto', 'disponible']
        labels = {'disponible': 'Disponible en el menú'}

    def __init__(self, *args, comercio, **kwargs):
        super().__init__(*args, **kwargs)
        # El comercio lo fija la sesión, nunca los datos enviados.
        self.instance.comercio = comercio

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        repetidos = self.instance.comercio.productos.filter(nombre=nombre)
        if repetidos.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Ya tienes un producto con ese nombre.')
        return nombre

    def clean_foto(self):
        foto = self.cleaned_data['foto']
        if 'foto' in self.changed_data and foto and foto.size > FOTO_MAXIMA_MB * 1024 * 1024:
            raise forms.ValidationError(f'La foto no puede pesar más de {FOTO_MAXIMA_MB} MB.')
        return foto
