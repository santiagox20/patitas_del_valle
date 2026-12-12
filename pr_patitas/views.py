

from django.shortcuts import render

from app_catalogo.models import Producto, Servicio


# muestra productos destacados y servicios activos en la portada
def inicio(request):
    contexto = {
        "destacados": Producto.objects.filter(disponible=True, stock__gt=0)[:4],
        "servicios": Servicio.objects.filter(activo=True)[:3],
    }
    return render(request, "inicio.html", contexto)


# muestra informacion general sobre la tienda y el proyecto
def acerca(request):
    return render(request, "acerca.html")