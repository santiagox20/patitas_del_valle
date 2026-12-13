from decimal import Decimal

from app_agenda.models import Cita
from app_catalogo.models import Producto

CLAVE_SESION = "carrito"
CLAVE_CITAS = "carrito_citas"


# obtiene el diccionario de productos del carrito guardado en la sesion actual
def leer(request):
    return request.session.get(CLAVE_SESION, {})


# obtiene la lista de IDs de citas agregadas al carrito en la sesion actual
def leer_citas(request):
    return request.session.get(CLAVE_CITAS, [])


# guarda el carrito en la sesion y marca la sesion como modificada
def guardar(request, carrito):
    request.session[CLAVE_SESION] = carrito
    request.session.modified = True


# guarda la lista de citas en el carrito
def guardar_citas(request, citas_ids):
    request.session[CLAVE_CITAS] = citas_ids
    request.session.modified = True


# devuelve cuantas unidades de un producto especifico hay en el carrito
def cantidad_de(request, producto_id):
    return leer(request).get(str(producto_id), 0)


# suma unidades de un producto al carrito en sesion
def agregar(request, producto_id, cantidad=1):
    carrito = leer(request)
    clave = str(producto_id)
    carrito[clave] = carrito.get(clave, 0) + cantidad
    guardar(request, carrito)


# agrega una cita agendada al carrito si no esta ya incluida
def agregar_cita(request, cita_id):
    citas_ids = leer_citas(request)
    if cita_id not in citas_ids:
        citas_ids.append(cita_id)
        guardar_citas(request, citas_ids)


# retira una cita del carrito
def quitar_cita(request, cita_id):
    citas_ids = [cid for cid in leer_citas(request) if cid != cita_id]
    guardar_citas(request, citas_ids)


# deja un producto con una cantidad exacta o lo borra si es cero
def fijar(request, producto_id, cantidad):
    carrito = leer(request)
    clave = str(producto_id)
    if cantidad <= 0:
        carrito.pop(clave, None)
    else:
        carrito[clave] = cantidad
    guardar(request, carrito)


# elimina un producto del carrito
def quitar(request, producto_id):
    fijar(request, producto_id, 0)


# limpia por completo productos y citas del carrito de la sesion
def vaciar(request):
    guardar(request, {})
    guardar_citas(request, [])


# suma el total de articulos (productos + citas) guardados en el carrito
def cantidad_total(request):
    total_productos = sum(leer(request).values())
    total_citas = len(leer_citas(request))
    return total_productos + total_citas


# consulta los productos y citas reales en base de datos y calcula subtotales y total
def detallar(request):
    carrito = leer(request)
    ids = [int(clave) for clave in carrito]
    productos = Producto.objects.filter(id__in=ids)

    items = []
    total = Decimal("0")
    for producto in productos:
        cantidad = carrito[str(producto.id)]
        subtotal = producto.precio * cantidad
        items.append({"producto": producto, "cantidad": cantidad, "subtotal": subtotal})
        total += subtotal

    citas_ids = leer_citas(request)
    citas_items = []
    if citas_ids:
        citas_qs = Cita.objects.filter(id__in=citas_ids).exclude(estado="CANCELADA").select_related("servicio", "mascota")
        for cita in citas_qs:
            citas_items.append({"cita": cita, "subtotal": cita.servicio.precio})
            total += cita.servicio.precio

    return items, total


# devuelve tambien las citas detalladas para las vistas del carrito y confirmacion
def detallar_citas(request):
    citas_ids = leer_citas(request)
    if not citas_ids:
        return []
    citas_qs = Cita.objects.filter(id__in=citas_ids).exclude(estado="CANCELADA").select_related("servicio", "mascota")
    return [{"cita": cita, "subtotal": cita.servicio.precio} for cita in citas_qs]


# convierte un valor recibido por formulario a entero con respaldo por defecto
def entero(valor, defecto=1):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto