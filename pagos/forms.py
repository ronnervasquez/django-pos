from django import forms


class NotificacionForm(forms.Form):
    """Valida los datos del JSON de la pasarela; no genera HTML."""

    pedido = forms.CharField(max_length=8)
    referencia = forms.CharField(max_length=100)
    monto = forms.DecimalField(max_digits=10, decimal_places=2)


class SimularPagoForm(forms.Form):
    """No valida los valores a propósito: así se ve cómo responde el sistema a datos erróneos."""

    referencia = forms.CharField(label='Referencia', required=False)
    monto = forms.CharField(label='Monto (USD)', required=False)
    firma_invalida = forms.BooleanField(label='Enviar con una firma inválida', required=False)
