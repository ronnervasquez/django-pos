from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from comercios.models import Comercio, Producto

COMERCIOS = [
    {
        'nombre': 'La Arepera',
        'slug': 'la-arepera',
        'usuario': 'arepera',
        'productos': [
            ('Arepa reina pepiada', '4.50', True),
            ('Arepa de carne mechada', '5.00', True),
            ('Tequeños (6 unidades)', '3.75', True),
            ('Jugo de parchita', '2.00', True),
            ('Cachapa con queso', '6.00', False),
        ],
    },
    {
        'nombre': 'Burger Norte',
        'slug': 'burger-norte',
        'usuario': 'burger',
        'productos': [
            ('Hamburguesa clásica', '6.50', True),
            ('Hamburguesa doble', '8.90', True),
            ('Papas fritas', '2.80', True),
            ('Refresco', '1.50', True),
        ],
    },
]


class Command(BaseCommand):
    help = 'Crea 2 comercios con productos y un usuario por comercio. Se puede repetir sin duplicar.'

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEMO_PASSWORD:
            raise CommandError('Define DEMO_PASSWORD en el archivo .env.')

        for datos in COMERCIOS:
            comercio, _ = Comercio.objects.get_or_create(
                slug=datos['slug'], defaults={'nombre': datos['nombre']},
            )
            for nombre, precio, disponible in datos['productos']:
                Producto.objects.get_or_create(
                    comercio=comercio, nombre=nombre,
                    defaults={'precio': Decimal(precio), 'disponible': disponible},
                )
            usuario, _ = get_user_model().objects.get_or_create(
                username=datos['usuario'], defaults={'comercio': comercio},
            )
            usuario.set_password(settings.DEMO_PASSWORD)
            usuario.save(update_fields=['password'])
            self.stdout.write(f'{comercio.nombre}: /c/{comercio.slug}/  usuario: {usuario.username}')

        self.stdout.write(self.style.SUCCESS('Listo. La contraseña es el valor de DEMO_PASSWORD.'))
