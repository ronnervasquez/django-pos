from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import ProductoForm
from .permisos import comercio_requerido


@require_GET
@comercio_requerido
def lista(request):
    return render(request, 'panel/productos.html', {
        'comercio': request.comercio, 'productos': request.comercio.productos.all(),
    })


@require_http_methods(['GET', 'POST'])
@comercio_requerido
def editar(request, pk=None):
    """Crea un producto, o edita uno si llega `pk`. Uno de otro comercio responde 404."""
    producto = get_object_or_404(request.comercio.productos, pk=pk) if pk else None
    form = ProductoForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=producto, comercio=request.comercio,
    )
    if form.is_valid():
        guardado = form.save()
        messages.success(request, f'{guardado.nombre}: cambios guardados.')
        return redirect('productos:lista')
    return render(request, 'panel/producto_form.html', {
        'comercio': request.comercio, 'form': form, 'es_nuevo': producto is None,
    })
