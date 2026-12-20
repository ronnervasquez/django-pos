from decimal import ROUND_HALF_UP, Decimal

from django import template

register = template.Library()


@register.filter
def en_bs(monto_usd, tasa):
    """Convierte USD a bolívares: 1234.5 -> 'Bs 1.234,50'. Sin tasa devuelve texto vacío."""
    if not tasa:
        return ''
    bs = (monto_usd * tasa).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    # Formato local: punto para los miles y coma para los decimales.
    return 'Bs ' + f'{bs:,.2f}'.translate(str.maketrans(',.', '.,'))
