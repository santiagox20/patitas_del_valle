from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from app_catalogo.models import Producto
from app_usuarios.models import Perfil
from app_usuarios.permisos import es_administrador

from . import carrito
from .models import DetallePedido, Pedido


# muestra el resumen de productos y servicios/citas agregados al carrito y su total
def ver_carrito(request):
    items, total = carrito.detallar(request)
    citas_items = carrito.detallar_citas(request)
    return render(
        request,
        "app_pedidos/carrito.html",
        {"items": items, "citas_items": citas_items, "total": total},
    )


# valida disponibilidad en inventario y agrega unidades al carrito
@require_POST
def agregar_al_carrito(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))
    ya_en_carrito = carrito.cantidad_de(request, producto.id)

    if ya_en_carrito + cantidad > producto.stock:
        disponibles = max(0, producto.stock - ya_en_carrito)
        messages.error(
            request,
            f"No hay suficiente inventario de «{producto.nombre}». Puede agregar hasta {disponibles} unidad(es) más.",
        )
        return redirect("detalle_producto", id=producto.id)

    carrito.agregar(request, producto.id, cantidad)
    messages.success(request, f"«{producto.nombre}» se agregó al carrito.")
    return redirect("ver_carrito")


# modifica la cantidad de un producto dentro del carrito respetando el stock
@require_POST
def actualizar_carrito(request, id):
    producto = get_object_or_404(Producto, id=id)
    cantidad = carrito.entero(request.POST.get("cantidad"), 1)

    if cantidad > producto.stock:
        messages.error(request, f"Solo hay {producto.stock} unidad(es) de «{producto.nombre}».")
    else:
        carrito.fijar(request, producto.id, cantidad)
        messages.info(request, "Carrito actualizado.")
    return redirect("ver_carrito")


# retira un producto especifico del carrito
@require_POST
def quitar_del_carrito(request, id):
    carrito.quitar(request, id)
    messages.info(request, "Producto retirado del carrito.")
    return redirect("ver_carrito")


# retira una cita/servicio del carrito
@require_POST
def quitar_cita_carrito(request, cita_id):
    carrito.quitar_cita(request, cita_id)
    messages.info(request, "Servicio retirado del carrito (la cita sigue en Mis citas).")
    return redirect("ver_carrito")


# elimina todos los productos y servicios del carrito actual
@require_POST
def vaciar_carrito(request):
    carrito.vaciar(request)
    messages.info(request, "Su carrito quedó vacío.")
    return redirect("ver_carrito")


# valida stock final crea el pedido unificado (productos + citas) y descuenta inventario
@login_required
def confirmar_pedido(request):
    items, total = carrito.detallar(request)
    citas_items = carrito.detallar_citas(request)

    if not items and not citas_items:
        messages.warning(request, "Su carrito está vacío. Agregue productos o servicios antes de confirmar.")
        return redirect("lista_productos")

    perfil = Perfil.objects.filter(usuario=request.user).first()
    datos = {
        "direccion_entrega": perfil.direccion if perfil else "",
        "metodo_pago": "CONTRAENTREGA",
        "notas": "",
    }
    errores = []

    if request.method == "POST":
        datos = {
            "direccion_entrega": request.POST.get("direccion_entrega", "").strip(),
            "metodo_pago": request.POST.get("metodo_pago", ""),
            "notas": request.POST.get("notas", "").strip(),
        }
        metodos_validos = [codigo for codigo, _ in Pedido.METODOS_PAGO]

        if not datos["direccion_entrega"]:
            errores.append("La dirección de entrega es obligatoria.")
        if datos["metodo_pago"] not in metodos_validos:
            errores.append("Seleccione un método de pago válido.")
        for item in items:
            producto = item["producto"]
            if not producto.disponible:
                errores.append(f"«{producto.nombre}» ya no está disponible.")
            elif item["cantidad"] > producto.stock:
                errores.append(f"Solo quedan {producto.stock} unidad(es) de «{producto.nombre}».")

        if not errores:
            with transaction.atomic():
                pedido = Pedido.objects.create(
                    cliente=request.user,
                    direccion_entrega=datos["direccion_entrega"],
                    metodo_pago=datos["metodo_pago"],
                    notas=datos["notas"],
                    total=total,
                )
                for item in items:
                    producto = item["producto"]
                    DetallePedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        nombre_producto=producto.nombre,
                        precio_unitario=producto.precio,
                        cantidad=item["cantidad"],
                    )
                    producto.stock -= item["cantidad"]
                    producto.save(update_fields=["stock"])

                for c_item in citas_items:
                    cita = c_item["cita"]
                    DetallePedido.objects.create(
                        pedido=pedido,
                        cita=cita,
                        nombre_producto=f"Servicio: {cita.servicio.nombre} (Mascota: {cita.mascota.nombre} · {cita.fecha_hora:%d/%m %H:%M})",
                        precio_unitario=cita.servicio.precio,
                        cantidad=1,
                    )
                    if cita.estado == "SOLICITADA":
                        cita.estado = "CONFIRMADA"
                        cita.save(update_fields=["estado"])

            carrito.vaciar(request)
            messages.success(request, f"¡Gracias! Su pedido #{pedido.id} (productos y servicios) fue registrado.")
            return redirect("detalle_pedido", id=pedido.id)

    contexto = {
        "items": items,
        "citas_items": citas_items,
        "total": total,
        "datos": datos,
        "errores": errores,
        "metodos_pago": Pedido.METODOS_PAGO,
    }
    return render(request, "app_pedidos/confirmar.html", contexto)


# muestra el historial de pedidos del cliente autenticado
@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user)
    return render(request, "app_pedidos/mis_pedidos.html", {"pedidos": pedidos})


# muestra el comprobante de un pedido verificando que pertenezca al cliente o sea admin
@login_required
def detalle_pedido(request, id):
    if es_administrador(request.user):
        pedido = get_object_or_404(Pedido, id=id)
    else:
        pedido = get_object_or_404(Pedido, id=id, cliente=request.user)
    return render(request, "app_pedidos/pedido_detalle.html", {"pedido": pedido})