import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from django.db import connection
from django.test import Client, TestCase, TransactionTestCase, override_settings

from comercios.models import Comercio
from pedidos.models import Pedido

from .models import Pago

URL = '/api/pagos/notificacion'
CLAVE = 'clave-de-prueba'


def crear_pedido(total='12.50'):
    comercio, _ = Comercio.objects.get_or_create(slug='local', defaults={'nombre': 'Local'})
    return Pedido.objects.create(
        comercio=comercio, nombre_cliente='Ana', telefono='04121234567', total=Decimal(total),
    )


def enviar(cuerpo, firma=None, client=None):
    """Firma por su cuenta, sin usar pagos.firma, para comprobar el contrato con la pasarela."""
    if not isinstance(cuerpo, bytes):
        cuerpo = json.dumps(cuerpo).encode()
    if firma is None:
        firma = hmac.new(CLAVE.encode(), cuerpo, hashlib.sha256).hexdigest()
    return (client or Client()).post(
        URL, data=cuerpo, content_type='application/json', headers={'X-Firma': firma},
    )


@override_settings(PAGOS_CLAVE_SECRETA=CLAVE)
class NotificacionTests(TestCase):
    def setUp(self):
        self.pedido = crear_pedido()
        self.datos = {'pedido': self.pedido.numero, 'referencia': 'REF-1', 'monto': 12.5}

    def assertSinPagar(self):
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)
        self.assertFalse(Pago.objects.filter(pedido=self.pedido).exists())

    def test_firma_valida_marca_el_pedido_como_pagado(self):
        respuesta = enviar(self.datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.json()['repetida'])
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)
        self.assertEqual(self.pedido.pago.referencia, 'REF-1')
        self.assertEqual(self.pedido.pago.monto, Decimal('12.50'))

    def test_acepta_monto_como_texto(self):
        self.assertEqual(enviar({**self.datos, 'monto': '12.50'}).status_code, 200)

    def test_rechaza_firmas_invalidas(self):
        for firma in ['', '0' * 64, 'ñandú']:
            with self.subTest(firma=firma):
                self.assertEqual(enviar(self.datos, firma=firma).status_code, 401)
        self.assertSinPagar()

    def test_rechaza_cuerpo_alterado_despues_de_firmar(self):
        original = json.dumps(self.datos).encode()
        firma = hmac.new(CLAVE.encode(), original, hashlib.sha256).hexdigest()
        alterado = original.replace(b'REF-1', b'REF-2')
        self.assertEqual(enviar(alterado, firma=firma).status_code, 401)
        self.assertSinPagar()

    def test_rechaza_monto_distinto(self):
        for monto in [12.49, 12.51, 0]:
            with self.subTest(monto=monto):
                respuesta = enviar({**self.datos, 'monto': monto})
                self.assertEqual(respuesta.status_code, 422)
        self.assertSinPagar()

    def test_notificacion_repetida_no_duplica_ni_da_error(self):
        enviar(self.datos)
        respuesta = enviar(self.datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.json()['repetida'])
        self.assertEqual(Pago.objects.count(), 1)

    def test_rechaza_otra_referencia_si_ya_esta_pagado(self):
        enviar(self.datos)
        self.assertEqual(enviar({**self.datos, 'referencia': 'REF-2'}).status_code, 409)
        self.assertEqual(Pago.objects.count(), 1)

    def test_rechaza_referencia_usada_en_otro_pedido(self):
        enviar({**self.datos, 'pedido': crear_pedido().numero})
        self.assertEqual(enviar(self.datos).status_code, 409)
        self.assertSinPagar()

    def test_pedido_inexistente(self):
        self.assertEqual(enviar({**self.datos, 'pedido': 'NOEXISTE'}).status_code, 404)

    def test_rechaza_cuerpos_mal_formados(self):
        cuerpos = [
            b'', b'{', b'\xff', b'[]', {},
            {**self.datos, 'monto': None},
            {**self.datos, 'monto': 'NaN'},
            {**self.datos, 'monto': True},
            {**self.datos, 'referencia': ''},
            {**self.datos, 'referencia': 'a\x00b'},
        ]
        for cuerpo in cuerpos:
            with self.subTest(cuerpo=cuerpo):
                self.assertEqual(enviar(cuerpo).status_code, 400)
        self.assertSinPagar()

    def test_no_exige_csrf_y_solo_admite_post(self):
        respuesta = enviar(self.datos, client=Client(enforce_csrf_checks=True))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.client.get(URL).status_code, 405)


class PasarelaSimuladaTests(TestCase):
    def setUp(self):
        self.pedido = crear_pedido()
        self.url = f'/pagos/simular/{self.pedido.numero}/'

    def enviar(self, **cambios):
        respuesta = self.client.post(self.url, {'referencia': 'REF-1', 'monto': '12.50', **cambios})
        return respuesta.context['status']

    @override_settings(DEBUG=True)
    def test_en_desarrollo_muestra_cada_respuesta(self):
        self.assertContains(self.client.get(self.pedido.get_absolute_url()), self.url)
        self.assertContains(self.client.get(self.url), 'value="12.50"')
        self.assertEqual(self.enviar(firma_invalida='on'), 401)
        self.assertEqual(self.enviar(monto='1'), 422)
        self.assertEqual(self.enviar(referencia=''), 400)
        self.assertFalse(Pago.objects.exists())
        self.assertEqual(self.enviar(), 200)
        self.assertEqual(self.enviar(), 200)
        self.assertEqual(self.enviar(referencia='REF-2'), 409)
        self.assertEqual(Pago.objects.get().referencia, 'REF-1')

    @override_settings(DEBUG=False)
    def test_en_produccion_no_existe(self):
        self.assertNotContains(self.client.get(self.pedido.get_absolute_url()), self.url)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertFalse(Pago.objects.exists())


@override_settings(PAGOS_CLAVE_SECRETA=CLAVE)
class NotificacionSimultaneaTests(TransactionTestCase):
    def test_la_misma_notificacion_a_la_vez_registra_un_solo_pago(self):
        pedido = crear_pedido()
        datos = {'pedido': pedido.numero, 'referencia': 'REF-1', 'monto': '12.50'}

        def notificar(_):
            try:
                return enviar(datos)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=5) as hilos:
            respuestas = list(hilos.map(notificar, range(5)))

        self.assertEqual([r.status_code for r in respuestas], [200] * 5)
        self.assertEqual(sum(not r.json()['repetida'] for r in respuestas), 1)
        self.assertEqual(Pago.objects.count(), 1)
