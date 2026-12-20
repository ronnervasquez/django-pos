import urllib.error
import urllib.request
import uuid

from django.core.management.base import BaseCommand, CommandError

from pagos.simulador import crear_aviso
from pedidos.models import Pedido


class Command(BaseCommand):
    help = 'Hace de pasarela: firma una notificación de pago y la envía al servidor en marcha.'

    def add_arguments(self, parser):
        parser.add_argument('pedido', help='Número de pedido')
        parser.add_argument('--referencia', help='Por defecto, una nueva al azar')
        parser.add_argument('--monto', help='Por defecto, el total del pedido')
        parser.add_argument('--firma', help='Envía esta firma en lugar de la correcta')
        parser.add_argument('--url', default='http://127.0.0.1:8000/api/pagos/notificacion')

    def handle(self, *args, **options):
        numero = options['pedido'].upper()
        monto = options['monto']
        if monto is None:
            pedido = Pedido.objects.filter(numero=numero).first()
            if pedido is None:
                raise CommandError(f'No existe el pedido {numero}.')
            monto = str(pedido.total)

        cuerpo, firma = crear_aviso(
            numero=numero,
            referencia=options['referencia'] or f'SIM-{uuid.uuid4().hex[:12]}',
            monto=monto,
        )
        firma = options['firma'] or firma
        peticion = urllib.request.Request(
            options['url'], data=cuerpo, method='POST',
            headers={'Content-Type': 'application/json', 'X-Firma': firma},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=10) as respuesta:
                status, texto = respuesta.status, respuesta.read().decode()
        except urllib.error.HTTPError as error:
            status, texto = error.code, error.read().decode()
        except urllib.error.URLError as error:
            raise CommandError(f'No se pudo conectar ({error.reason}). ¿Está runserver activo?')

        self.stdout.write(f'Enviado: {cuerpo.decode()}')
        self.stdout.write(f'X-Firma: {firma}')
        self.stdout.write(f'Respuesta {status}: {texto}')
