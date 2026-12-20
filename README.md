# Pedidos para locales de comida

Los clientes piden desde el celular, sin registrarse, y el pago se confirma mediante una pasarela simulada. Cada comercio tiene su menú público y un panel donde solo ve sus pedidos.

Hecho con Django 5.2 LTS y PostgreSQL 17.

## Cómo correrlo

Necesitas Python 3.12 y Docker (solo para PostgreSQL).

1. Crea el entorno e instala las dependencias.

   Windows (PowerShell):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   Linux o macOS:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```

2. Cambia en `.env` los valores `cambia-esta-clave`. Hazlo antes del paso siguiente, porque PostgreSQL fija su contraseña la primera vez que arranca.

3. Levanta la base de datos, carga los datos de ejemplo e inicia el servidor:

   ```
   docker compose up -d --wait
   python manage.py migrate
   python manage.py cargar_demo
   python manage.py runserver
   ```

Si ya tienes PostgreSQL, omite Docker y ajusta las variables `POSTGRES_*`. El usuario necesita permiso para crear bases de datos si vas a ejecutar las pruebas.

## Qué probar

`cargar_demo` crea dos comercios. La contraseña de ambos usuarios es el valor de `DEMO_PASSWORD` en `.env`.

| Comercio | Menú | Usuario |
|---|---|---|
| La Arepera | http://127.0.0.1:8000/c/la-arepera/ | `arepera` |
| Burger Norte | http://127.0.0.1:8000/c/burger-norte/ | `burger` |

1. Haz un pedido desde un menú y copia su número.
2. Entra en http://127.0.0.1:8000/panel/ con el usuario del comercio y cambia el estado. En **Productos** puedes agregar y editar los del comercio, y fijar su tasa para mostrar también los precios en bolívares.
3. En la página del pedido, abre **Simular pago (demo)**. Puedes cambiar la referencia y el monto, o enviar una firma inválida, y ver la respuesta del sistema. Esta pantalla solo existe con `DJANGO_DEBUG=1`.

También puedes enviar el aviso por HTTP desde la terminal, con el servidor en marcha y tu número de pedido:

```
python manage.py simular_pago K7M2QX9P --referencia PRUEBA-1
```

Repite el mismo comando para ver una notificación duplicada. Prueba también `--monto 1` o `--firma mala` para ver los rechazos.

Los comercios y sus usuarios se gestionan en http://127.0.0.1:8000/admin/ con un superusuario (`python manage.py createsuperuser`).

## Notificación de pago

`POST /api/pagos/notificacion`

```json
{"pedido": "K7M2QX9P", "referencia": "PRUEBA-1", "monto": "14.50"}
```

El encabezado `X-Firma` lleva el HMAC-SHA256 del cuerpo exacto de la petición, en hexadecimal y minúsculas, con la clave `PAGOS_CLAVE_SECRETA`. `monto` puede ser texto o número.

| Respuesta | Caso |
|---|---|
| `200` | Pago registrado, o notificación ya procesada (`"repetida": true`) |
| `400` | JSON mal formado, o datos que faltan o no son válidos |
| `401` | Firma ausente o inválida |
| `404` | El pedido no existe |
| `409` | El pedido ya se pagó con otra referencia, o la referencia es de otro pedido |
| `422` | El monto no coincide con el total del pedido |

## Pruebas

```
python manage.py test
```

Cubren la pasarela (firma válida, inválida, notificación repetida y notificaciones simultáneas), la separación entre comercios y el flujo del cliente. Necesitan PostgreSQL en marcha.

## Organización

| App | Responsabilidad |
|---|---|
| `comercios` | Comercios, gestión de productos y datos de ejemplo |
| `pedidos` | Menú del cliente, pedidos y panel |
| `pagos` | Firma, endpoint de notificación y simulador |
| `users` | Usuario vinculado a un comercio |

Las reglas de escritura están en `services.py` y las consultas reutilizables en los QuerySets de cada modelo. Las vistas solo traducen entre HTTP y esas capas.

## Decisiones

- **Separación de datos:** el panel consulta siempre a partir del comercio del usuario. Un pedido ajeno responde `404`, igual que uno inexistente.
- **Número de pedido aleatorio:** el cliente no tiene cuenta, así que un número correlativo permitiría ver pedidos de otras personas.
- **Pagos sin duplicados:** el pedido se bloquea durante el registro, y la base de datos exige una referencia única y un solo pago por pedido.
- **Precios guardados en el pedido:** cambiar el menú no altera pedidos anteriores. El total siempre se calcula en el servidor.
- **Bolívares solo como referencia:** los precios y el pago son en USD. Cada comercio fija su tasa y cada pedido guarda la del momento, así que actualizarla no altera pedidos anteriores.
- **Pago y estado independientes:** el comercio ve si un pedido está pagado, pero el sistema no le impide prepararlo antes.

## Variables de entorno

Están todas en `.env.example`. Para un entorno real usa `DJANGO_DEBUG=0`, ajusta `DJANGO_ALLOWED_HOSTS` y sirve `static/` y `media/` desde el servidor web.
