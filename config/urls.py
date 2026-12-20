from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from pagos.views import notificacion, simular
from pedidos.views import inicio

urlpatterns = [
    path('', inicio, name='inicio'),
    path('c/<slug:slug>/', include('pedidos.urls_cliente')),
    path('panel/productos/', include('comercios.urls_panel')),
    path('panel/', include('pedidos.urls_panel')),
    path('api/pagos/notificacion', notificacion, name='pagos-notificacion'),
    path('pagos/simular/<slug:numero>/', simular, name='pagos-simular'),
    path('admin/', admin.site.urls),
]

# static() solo actúa con DEBUG; en producción las fotos las sirve el servidor web.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
