"""Lado de la pasarela, solo para demostraciones: prepara avisos de pago firmados."""
import json

from .firma import firmar


def crear_aviso(*, numero, referencia, monto):
    """Devuelve el cuerpo JSON y su firma, tal como los enviaría la pasarela."""
    cuerpo = json.dumps({'pedido': numero, 'referencia': referencia, 'monto': str(monto)}).encode()
    return cuerpo, firmar(cuerpo)
