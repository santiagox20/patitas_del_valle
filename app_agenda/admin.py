

# Register your models here.
from django.contrib import admin

from .models import Cita


# gestion de citas solicitadas y confirmadas en el panel
class CitaAdmin(admin.ModelAdmin):
    list_display = ("servicio", "mascota", "cliente", "fecha_hora", "estado")
    list_filter = ("estado", "servicio__tipo")
    search_fields = ("mascota__nombre", "cliente__username")
    list_editable = ("estado",)


admin.site.register(Cita, CitaAdmin)