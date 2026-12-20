import hashlib
import hmac

from django.conf import settings


def firmar(cuerpo: bytes) -> str:
    """HMAC-SHA256 en hexadecimal del cuerpo exacto de la petición."""
    return hmac.new(settings.PAGOS_CLAVE_SECRETA.encode(), cuerpo, hashlib.sha256).hexdigest()


def firma_valida(cuerpo: bytes, firma: str) -> bool:
    # compare_digest no revela, por el tiempo que tarda, cuánto de la firma era correcto.
    return hmac.compare_digest(firmar(cuerpo).encode(), firma.encode())
