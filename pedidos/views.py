from django.conf import settings
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from comercios.models import Comercio
from comercios.permisos import comercio_requerido

from .forms import CambiarEstadoForm, PedidoForm
from .models import Pedido
from .services import cambiar_estado, crear_pedido


@require_GET
def inicio(request):
    return render(request, 'inicio.html', {'comercios': Comercio.objects.filter(activo=True)})


# --- Cliente (sin registro) ---

@require_http_methods(['GET', 'POST'])
def menu(request, slug):
    comercio = get_object_or_404(Comercio, slug=slug, activo=True)
    form = PedidoForm(request.POST if request.method == 'POST' else None, comercio=comercio)
    if form.is_valid():
        pedido = crear_pedido(
            comercio=comercio,
            nombre_cliente=form.cleaned_data['nombre_cliente'],
            telefono=form.cleaned_data['telefono'],
            lineas=form.lineas,
        )
        return redirect(pedido)
    return render(request, 'cliente/menu.html', {'comercio': comercio, 'form': form})


@require_GET
def buscar_pedido(request, slug):
    comercio = get_object_or_404(Comercio, slug=slug)
    numero = request.GET.get('numero', '').replace('\x00', '').strip().upper()
    pedido = comercio.pedidos.filter(numero=numero).first() if numero else None
    if pedido:
        return redirect(pedido)
    return render(request, 'cliente/buscar.html', {'comercio': comercio, 'numero': numero})


@require_GET
def ver_pedido(request, slug, numero):
    pedido = get_object_or_404(
        Pedido.objects.select_related('comercio').con_items(),
        comercio__slug=slug, numero=numero,
    )
    return render(request, 'cliente/pedido.html', {
        'comercio': pedido.comercio, 'pedido': pedido, 'estados': list(Pedido.Estado),
        'puede_simular_pago': settings.DEBUG and not pedido.pagado,
    })


# --- Panel del comercio ---

@require_GET
@comercio_requerido
def panel_pedidos(request):
    pedidos = request.comercio.pedidos.con_items()
    estado = request.GET.get('estado', '')
    if estado in Pedido.Estado.values:
        pedidos = pedidos.filter(estado=estado)
    else:
        estado = ''
        pedidos = pedidos.activos()
    return render(request, 'panel/pedidos.html', {
        'comercio': request.comercio,
        'pagina': Paginator(pedidos, 30).get_page(request.GET.get('pagina')),
        'estado_actual': estado,
        'estados': list(Pedido.Estado),
    })


@require_POST
@comercio_requerido
def panel_cambiar_estado(request, numero):
    # Se busca dentro del comercio: un pedido ajeno responde 404, como si no existiera.
    pedido = get_object_or_404(request.comercio.pedidos, numero=numero)
    form = CambiarEstadoForm(request.POST)
    if form.is_valid():
        cambiar_estado(pedido=pedido, estado=form.cleaned_data['estado'])
    volver = request.POST.get('volver', '')
    if url_has_allowed_host_and_scheme(volver, allowed_hosts={request.get_host()}):
        return redirect(volver)
    return redirect('panel:pedidos')
