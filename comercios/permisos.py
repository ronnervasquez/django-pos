from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def comercio_requerido(vista):
    """Exige sesión y fija request.comercio, el único comercio que la vista puede consultar."""
    @wraps(vista)
    @login_required
    def envoltura(request, *args, **kwargs):
        if request.user.comercio is None:
            raise PermissionDenied('Tu usuario no está asignado a ningún comercio.')
        request.comercio = request.user.comercio
        return vista(request, *args, **kwargs)
    return envoltura
