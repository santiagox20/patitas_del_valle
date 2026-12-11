from decimal import Decimal

from app_catalogo.models import Producto

CLAVE_SESION = "carrito"


# obtiene el diccionario del carrito guardado en la sesion actual
def leer(request):
    return request.session.get(CLAVE_SESION, {})


# guarda el carrito en la sesion y marca la sesion como modificada
def guardar(request, carrito):
    request.session[CLAVE_SESION] = carrito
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


# limpia por completo el carrito de la sesion
def vaciar(request):
    guardar(request, {})


# suma el total de articulos guardados en el carrito
def cantidad_total(request):
    return sum(leer(request).values())


# consulta los productos reales en base de datos y calcula subtotales y total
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
    return items, total


# convierte un valor recibido por formulario a entero con respaldo por defecto
def entero(valor, defecto=1):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto