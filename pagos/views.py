import json
import logging

from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.crypto import get_random_string
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from pedidos.models import Pedido

from .firma import firma_valida
from .forms import NotificacionForm, SimularPagoForm
from .services import PagoRechazado, registrar_pago
from .simulador import crear_aviso

logger = logging.getLogger(__name__)


def _error(codigo, mensaje, status, **extra):
    return JsonResponse({'error': codigo, 'mensaje': mensaje, **extra}, status=status)


@csrf_exempt  # La llama un servidor, no un navegador: la autenticación es la firma.
@require_POST
def notificacion(request):
    return _procesar(request.body, request.headers.get('X-Firma', ''))


@require_http_methods(['GET', 'POST'])
def simular(request, numero):
    """Pantalla de demostración que hace de pasarela. Solo existe con DEBUG."""
    if not settings.DEBUG:
        raise Http404
    pedido = get_object_or_404(Pedido.objects.select_related('comercio'), numero=numero)
    contexto = {'pedido': pedido}
    if request.method == 'POST':
        form = SimularPagoForm(request.POST)
        if form.is_valid():
            cuerpo, firma = crear_aviso(
                numero=numero,
                referencia=form.cleaned_data['referencia'],
                monto=form.cleaned_data['monto'],
            )
            if form.cleaned_data['firma_invalida']:
                firma = '0' * 64
            respuesta = _procesar(cuerpo, firma)
            contexto |= {
                'cuerpo': cuerpo.decode(),
                'firma': firma,
                'status': respuesta.status_code,
                'respuesta': json.dumps(json.loads(respuesta.content), ensure_ascii=False, indent=2),
            }
            pedido.refresh_from_db()
    else:
        form = SimularPagoForm(initial={
            'referencia': f'SIM-{get_random_string(8).upper()}', 'monto': pedido.total,
        })
    return render(request, 'pagos/simular.html', {**contexto, 'form': form})


def _procesar(cuerpo, firma):
    # La firma se comprueba sobre los bytes recibidos, antes de interpretar el JSON.
    if not firma_valida(cuerpo, firma):
        logger.warning('Notificación de pago con firma inválida')
        return _error('firma_invalida', 'La firma no es válida.', 401)

    try:
        # parse_float=str conserva el monto exacto, sin pasar por float.
        datos = json.loads(cuerpo, parse_float=str)
    except ValueError:
        datos = None
    if not isinstance(datos, dict):
        return _error('json_invalido', 'El cuerpo debe ser un objeto JSON.', 400)

    form = NotificacionForm(datos)
    if not form.is_valid():
        return _error('datos_invalidos', 'Faltan datos o no son válidos.', 400, campos=form.errors)

    pedido = form.cleaned_data['pedido']
    referencia = form.cleaned_data['referencia']
    try:
        nuevo = registrar_pago(
            numero=pedido, referencia=referencia, monto=form.cleaned_data['monto'],
        )
    except PagoRechazado as rechazo:
        logger.warning('Pago %r rechazado para el pedido %r: %s', referencia, pedido, rechazo.codigo)
        return _error(rechazo.codigo, rechazo.mensaje, rechazo.status)

    return JsonResponse({'pedido': pedido, 'pagado': True, 'repetida': not nuevo})
