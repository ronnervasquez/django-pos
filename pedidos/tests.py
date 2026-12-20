from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from comercios.models import Comercio, Producto

from .models import Pedido
from .services import crear_pedido


class BaseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.norte = Comercio.objects.create(nombre='Norte', slug='norte')
        cls.sur = Comercio.objects.create(nombre='Sur', slug='sur')
        cls.arepa = Producto.objects.create(comercio=cls.norte, nombre='Arepa', precio=Decimal('4.50'))
        cls.jugo = Producto.objects.create(comercio=cls.norte, nombre='Jugo', precio=Decimal('2.00'))
        cls.agotado = Producto.objects.create(
            comercio=cls.norte, nombre='Cachapa', precio=Decimal('6.00'), disponible=False,
        )
        cls.pizza = Producto.objects.create(comercio=cls.sur, nombre='Pizza', precio=Decimal('9.00'))

    def pedido_de(self, comercio, producto):
        return crear_pedido(
            comercio=comercio, nombre_cliente='Ana', telefono='04121234567',
            lineas=[(producto, 1)],
        )


class ClienteTests(BaseTests):
    def pedir(self, **cantidades):
        datos = {'nombre_cliente': 'Ana', 'telefono': '0412 1234567', **cantidades}
        return self.client.post(reverse('cliente:menu', args=['norte']), datos)

    def test_menu_muestra_solo_productos_disponibles_del_comercio(self):
        respuesta = self.client.get('/c/norte/')
        self.assertContains(respuesta, 'Arepa')
        self.assertNotContains(respuesta, 'Cachapa')
        self.assertNotContains(respuesta, 'Pizza')

    def test_crea_pedido_con_total_calculado_en_el_servidor(self):
        respuesta = self.pedir(**{
            f'cantidad_{self.arepa.pk}': 2, f'cantidad_{self.jugo.pk}': 1, 'total': '0.01',
        })
        pedido = Pedido.objects.get()
        self.assertRedirects(respuesta, f'/c/norte/pedido/{pedido.numero}/')
        self.assertEqual(pedido.total, Decimal('11.00'))
        self.assertEqual(pedido.items.count(), 2)
        self.assertEqual(pedido.estado, Pedido.Estado.RECIBIDO)
        self.assertFalse(pedido.pagado)

    def test_rechaza_pedidos_no_validos(self):
        casos = {
            'vacío': {},
            'agotado': {f'cantidad_{self.agotado.pk}': 1},
            'de otro comercio': {f'cantidad_{self.pizza.pk}': 1},
            'cantidad negativa': {f'cantidad_{self.arepa.pk}': -1},
            'cantidad excesiva': {f'cantidad_{self.arepa.pk}': 51},
            'teléfono': {f'cantidad_{self.arepa.pk}': 1, 'telefono': 'abc'},
        }
        for nombre, datos in casos.items():
            with self.subTest(nombre):
                respuesta = self.pedir(**datos)
                self.assertEqual(respuesta.status_code, 200)
                self.assertTrue(respuesta.context['form'].errors)
        self.assertFalse(Pedido.objects.exists())

    def test_cambiar_el_menu_no_altera_pedidos_anteriores(self):
        pedido = self.pedido_de(self.norte, self.arepa)
        Producto.objects.filter(pk=self.arepa.pk).update(nombre='Otra', precio=Decimal('99.00'))
        item = pedido.items.get()
        self.assertEqual((item.nombre, item.precio_unitario), ('Arepa', Decimal('4.50')))

    def test_cambiar_la_tasa_no_altera_pedidos_anteriores(self):
        self.norte.tasa_bs = Decimal('100')
        self.norte.save()
        pedido = self.pedido_de(self.norte, self.arepa)
        self.norte.tasa_bs = Decimal('200')
        self.norte.save()
        self.assertContains(self.client.get(pedido.get_absolute_url()), 'Bs 450,00')

    def test_consulta_por_numero_solo_en_su_comercio(self):
        pedido = self.pedido_de(self.norte, self.arepa)
        respuesta = self.client.get('/c/norte/pedido/', {'numero': f' {pedido.numero.lower()} '})
        self.assertRedirects(respuesta, pedido.get_absolute_url())
        self.assertEqual(self.client.get(f'/c/sur/pedido/{pedido.numero}/').status_code, 404)
        self.assertContains(
            self.client.get('/c/sur/pedido/', {'numero': pedido.numero}), 'No hay ningún pedido',
        )

    def test_comercio_inactivo_no_recibe_pedidos(self):
        Comercio.objects.filter(pk=self.norte.pk).update(activo=False)
        self.assertEqual(self.client.get('/c/norte/').status_code, 404)


class PanelTests(BaseTests):
    def setUp(self):
        self.propio = self.pedido_de(self.norte, self.arepa)
        self.ajeno = self.pedido_de(self.sur, self.pizza)
        self.usuario = get_user_model().objects.create_user(
            'norte', password='clave-prueba', comercio=self.norte,
        )

    def cambiar(self, pedido, estado, **extra):
        url = reverse('panel:cambiar-estado', args=[pedido.numero])
        return self.client.post(url, {'estado': estado, **extra})

    def test_exige_iniciar_sesion(self):
        self.assertRedirects(self.client.get('/panel/'), '/panel/login/?next=/panel/')
        self.cambiar(self.propio, 'listo')
        self.propio.refresh_from_db()
        self.assertEqual(self.propio.estado, 'recibido')

    def test_login_lleva_al_panel(self):
        respuesta = self.client.post(
            '/panel/login/', {'username': 'norte', 'password': 'clave-prueba'},
        )
        self.assertRedirects(respuesta, '/panel/')

    def test_solo_ve_pedidos_de_su_comercio(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get('/panel/')
        self.assertContains(respuesta, self.propio.numero)
        self.assertNotContains(respuesta, self.ajeno.numero)

    def test_cambia_el_estado_de_su_pedido(self):
        self.client.force_login(self.usuario)
        for estado in ['en_preparacion', 'listo', 'entregado']:
            self.assertRedirects(self.cambiar(self.propio, estado), '/panel/')
            self.propio.refresh_from_db()
            self.assertEqual(self.propio.estado, estado)
        self.assertNotContains(self.client.get('/panel/'), self.propio.numero)
        self.assertContains(self.client.get('/panel/?estado=entregado'), self.propio.numero)

    def test_no_puede_modificar_pedidos_de_otro_comercio(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.cambiar(self.ajeno, 'listo').status_code, 404)
        self.ajeno.refresh_from_db()
        self.assertEqual(self.ajeno.estado, 'recibido')

    def test_ignora_estados_desconocidos_y_redirecciones_externas(self):
        self.client.force_login(self.usuario)
        respuesta = self.cambiar(self.propio, 'inventado', volver='https://malicioso.example/')
        self.assertRedirects(respuesta, '/panel/')
        self.propio.refresh_from_db()
        self.assertEqual(self.propio.estado, 'recibido')

    def test_usuario_sin_comercio_no_entra(self):
        self.client.force_login(get_user_model().objects.create_user('nadie'))
        self.assertEqual(self.client.get('/panel/').status_code, 403)
