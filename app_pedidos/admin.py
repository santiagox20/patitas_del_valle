

# Register your models here.
from django.contrib import admin

from .models import DetallePedido, Pedido


# muestra las lineas de cada pedido en modo solo lectura dentro del pedido
class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ("producto", "nombre_producto", "precio_unitario", "cantidad")
    can_delete = False


# gestion de pedidos con cambio rapido de estado en lista
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "cliente", "creado_en", "metodo_pago", "total", "estado")
    list_filter = ("estado", "metodo_pago")
    search_fields = ("id", "cliente__username", "direccion_entrega")
    list_editable = ("estado",)
    readonly_fields = ("total",)
    inlines = [DetallePedidoInline]


admin.site.register(Pedido, PedidoAdmin)