

# Create your views here.
from datetime import datetime, timedelta
from app_pedidos import carrito
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

from .models import Cita

HORA_APERTURA = 8
HORA_CIERRE = 17
DIA_CERRADO = 6


# valida reglas de horario dias habiles anticipacion y disponibilidad de cupo
def validar_cita(servicio, mascota, fecha_texto):
    errores = []

    if mascota is None:
        errores.append("Seleccione una de sus mascotas.")

    try:
        naive = datetime.strptime(fecha_texto, "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        errores.append("Indique una fecha y hora válidas.")
        return None, errores

    fecha_hora = timezone.make_aware(naive)

    if fecha_hora < timezone.now() + timedelta(hours=1):
        errores.append("La cita debe programarse con al menos una hora de anticipación.")
    if fecha_hora.weekday() == DIA_CERRADO:
        errores.append("No atendemos los domingos. Elija de lunes a sábado.")
    if not (HORA_APERTURA <= fecha_hora.hour < HORA_CIERRE):
        errores.append("El horario de atención es de 8:00 a.m. a 5:00 p.m.")
    if fecha_hora.minute not in (0, 30):
        errores.append("Las citas se programan en punto o y media (por ejemplo 9:00 o 9:30).")

    cupo_ocupado = (
        Cita.objects.filter(servicio=servicio, fecha_hora=fecha_hora).exclude(estado="CANCELADA").exists()
    )
    if cupo_ocupado:
        errores.append("Ese horario ya está reservado para este servicio. Elija otro.")

    return (None if errores else fecha_hora), errores


# permite al cliente solicitar una cita para una de sus mascotas registradas
@login_required
def agendar(request, servicio_id):
    servicio = get_object_or_404(Servicio, id=servicio_id, activo=True)
    mascotas = Mascota.objects.filter(propietario=request.user)

    if not mascotas.exists():
        messages.warning(request, "Para agendar un servicio primero registre a su mascota.")
        return redirect("nueva_mascota")

    errores = []
    datos = {"mascota": "", "fecha_hora": "", "observaciones": ""}

    if request.method == "POST":
        datos = {
            "mascota": request.POST.get("mascota", ""),
            "fecha_hora": request.POST.get("fecha_hora", ""),
            "observaciones": request.POST.get("observaciones", "").strip(),
        }
        mascota = mascotas.filter(id=datos["mascota"]).first() if datos["mascota"].isdigit() else None
        fecha_hora, errores = validar_cita(servicio, mascota, datos["fecha_hora"])

        if not errores:
            cita = Cita.objects.create(
                cliente=request.user,
                mascota=mascota,
                servicio=servicio,
                fecha_hora=fecha_hora,
                observaciones=datos["observaciones"],
            )
            carrito.agregar_cita(request, cita.id)
            messages.success(
                request,
                f"Cita agendada para {mascota.nombre} y agregada a su carrito de compras.",
            )
            return redirect("ver_carrito")

    contexto = {"servicio": servicio, "mascotas": mascotas, "datos": datos, "errores": errores}
    return render(request, "app_agenda/agendar.html", contexto)


# lista las citas programadas por el cliente actual
@login_required
def mis_citas(request):
    citas = Cita.objects.filter(cliente=request.user).select_related("servicio", "mascota")
    return render(request, "app_agenda/mis_citas.html", {"citas": citas})


# permite cancelar una cita activa que pertenezca al cliente autenticado
@login_required
@require_POST
def cancelar_cita(request, id):
    cita = get_object_or_404(Cita, id=id, cliente=request.user)
    if cita.estado in ("SOLICITADA", "CONFIRMADA"):
        cita.estado = "CANCELADA"
        cita.save(update_fields=["estado"])
        messages.info(request, "La cita fue cancelada.")
    else:
        messages.error(request, "Esta cita ya no se puede cancelar.")
    return redirect("mis_citas")