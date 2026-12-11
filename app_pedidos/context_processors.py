from .carrito import cantidad_total


# envia el contador total de unidades del carrito a todas las plantillas
def datos_carrito(request):
    return {"carrito_cantidad": cantidad_total(request)}