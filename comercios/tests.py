import tempfile
from decimal import Decimal
from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from .models import Comercio, Producto


class CargarDemoTests(TestCase):
    @override_settings(DEMO_PASSWORD='clave-demo')
    def test_crea_los_datos_y_se_puede_repetir(self):
        call_command('cargar_demo', stdout=StringIO())
        productos = Producto.objects.count()
        call_command('cargar_demo', stdout=StringIO())

        self.assertEqual(Comercio.objects.count(), 2)
        self.assertEqual(Producto.objects.count(), productos)
        for comercio in Comercio.objects.all():
            self.assertTrue(comercio.productos.exists())
            self.assertEqual(comercio.usuarios.count(), 1)
        self.assertTrue(get_user_model().objects.get(username='arepera').check_password('clave-demo'))


class PanelProductosTests(TestCase):
    def setUp(self):
        self.norte = Comercio.objects.create(nombre='Norte', slug='norte')
        self.sur = Comercio.objects.create(nombre='Sur', slug='sur')
        self.arepa = Producto.objects.create(
            comercio=self.norte, nombre='Arepa', precio=Decimal('4.50'),
        )
        self.pizza = Producto.objects.create(
            comercio=self.sur, nombre='Pizza', precio=Decimal('9.00'),
        )
        self.client.force_login(
            get_user_model().objects.create_user('norte', comercio=self.norte),
        )

    def guardar(self, ruta, **cambios):
        datos = {'nombre': 'Arepa', 'precio': '5.25', 'disponible': 'on', **cambios}
        return self.client.post(f'/panel/productos/{ruta}', datos)

    def test_exige_iniciar_sesion(self):
        self.client.logout()
        self.assertRedirects(
            self.client.get('/panel/productos/'), '/panel/login/?next=/panel/productos/',
        )

    def test_solo_lista_los_productos_de_su_comercio(self):
        respuesta = self.client.get('/panel/productos/')
        self.assertContains(respuesta, 'Arepa')
        self.assertNotContains(respuesta, 'Pizza')

    def test_edita_su_producto(self):
        datos = {'nombre': 'Arepa especial', 'precio': '5.25'}  # sin "disponible": lo desactiva
        respuesta = self.client.post(f'/panel/productos/{self.arepa.pk}/', datos)
        self.assertRedirects(respuesta, '/panel/productos/')
        self.arepa.refresh_from_db()
        self.assertEqual(self.arepa.nombre, 'Arepa especial')
        self.assertEqual(self.arepa.precio, Decimal('5.25'))
        self.assertFalse(self.arepa.disponible)

    def test_crea_siempre_en_su_comercio(self):
        self.guardar('nuevo/', nombre='Jugo', comercio=self.sur.pk)
        self.assertEqual(Producto.objects.get(nombre='Jugo').comercio, self.norte)

    def test_no_accede_a_productos_de_otro_comercio(self):
        ruta = f'{self.pizza.pk}/'
        self.assertEqual(self.client.get(f'/panel/productos/{ruta}').status_code, 404)
        self.assertEqual(self.guardar(ruta).status_code, 404)
        self.pizza.refresh_from_db()
        self.assertEqual(self.pizza.nombre, 'Pizza')

    def test_rechaza_datos_no_validos(self):
        falsa = SimpleUploadedFile('foto.png', b'no es una imagen', content_type='image/png')
        casos = [{'nombre': 'Arepa'}, {'precio': '0'}, {'precio': '-1'}, {'foto': falsa}]
        for cambios in casos:
            with self.subTest(cambios=cambios):
                respuesta = self.guardar('nuevo/', **{'nombre': 'Jugo', **cambios})
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(list(respuesta.context['form'].errors), [list(cambios)[0]])
        self.assertEqual(self.norte.productos.count(), 1)

    def test_sube_una_foto(self):
        imagen = BytesIO()
        Image.new('RGB', (10, 10)).save(imagen, 'PNG')
        foto = SimpleUploadedFile('arepa.png', imagen.getvalue(), content_type='image/png')
        with tempfile.TemporaryDirectory() as carpeta, self.settings(MEDIA_ROOT=carpeta):
            self.assertRedirects(self.guardar(f'{self.arepa.pk}/', foto=foto), '/panel/productos/')
            self.arepa.refresh_from_db()
            self.assertContains(self.client.get('/c/norte/'), self.arepa.foto.url)

    def test_configura_la_tasa_solo_de_su_comercio(self):
        respuesta = self.client.post('/panel/productos/', {'tasa_bs': '300.5'})
        self.assertRedirects(respuesta, '/panel/productos/')
        self.norte.refresh_from_db()
        self.sur.refresh_from_db()
        self.assertEqual(self.norte.tasa_bs, Decimal('300.5'))
        self.assertIsNone(self.sur.tasa_bs)
        self.assertContains(self.client.get('/c/norte/'), 'Bs 1.352,25')
        self.assertNotContains(self.client.get('/c/sur/'), 'Bs ')

        self.client.post('/panel/productos/', {'tasa_bs': ''})
        self.assertNotContains(self.client.get('/c/norte/'), 'Bs ')

    def test_rechaza_tasas_no_validas(self):
        for tasa in ['0', '-5', 'abc']:
            with self.subTest(tasa=tasa):
                respuesta = self.client.post('/panel/productos/', {'tasa_bs': tasa})
                self.assertTrue(respuesta.context['form_tasa'].errors)
        self.norte.refresh_from_db()
        self.assertIsNone(self.norte.tasa_bs)
