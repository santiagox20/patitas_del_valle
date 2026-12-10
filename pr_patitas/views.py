from django.shortcuts import render


# vista inicial de la tienda
def inicio(request):
    return render(request, "inicio.html")