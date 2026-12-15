import json
import os
import urllib.request

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_POST

from .models import Mascota, Perfil
from .permisos import crear_roles

CAMPOS_REGISTRO = ("username", "first_name", "last_name", "email", "email2", "telefono", "direccion", "barrio")


# revisa los campos del formulario de registro y devuelve los errores encontrados
def validar_registro(datos, password, password2):
    errores = []

    if not datos["username"]:
        errores.append("El nombre de usuario es obligatorio y no puede quedar en blanco.")
    elif " " in datos["username"]:
        errores.append("El nombre de usuario no puede contener espacios.")
    elif len(datos["username"]) > 150:
        errores.append("El nombre de usuario no puede superar los 150 caracteres.")
    elif User.objects.filter(username__iexact=datos["username"]).exists():
        errores.append("Ese nombre de usuario ya está en uso.")

    if not datos["first_name"]:
        errores.append("El nombre es obligatorio y no puede quedar en blanco.")

    if not datos["last_name"]:
        errores.append("El apellido es obligatorio y no puede quedar en blanco.")

    correo = datos["email"].lower()
    correo2 = datos["email2"].lower()
    if not correo or "@" not in correo or "." not in correo.split("@")[-1]:
        errores.append("El correo electrónico no es válido.")
    elif correo != correo2:
        errores.append("Los correos electrónicos no coinciden.")
    elif User.objects.filter(email__iexact=correo).exists():
        errores.append("Ya existe una cuenta registrada con ese correo electrónico.")

    if not datos["telefono"]:
        errores.append("El teléfono es obligatorio y no puede quedar en blanco.")
    elif not datos["telefono"].isdigit() or len(datos["telefono"]) != 10:
        errores.append("El teléfono debe tener exactamente 10 dígitos numéricos.")

    if not datos["direccion"]:
        errores.append("La dirección es obligatoria y no puede quedar en blanco.")

    if not datos["barrio"]:
        errores.append("El barrio es obligatorio y no puede quedar en blanco.")

    if password != password2:
        errores.append("Las contraseñas no coinciden.")
    else:
        try:
            validate_password(password)
        except ValidationError as error:
            errores.extend(error.messages)

    return errores


# crea un usuario inactivo y envia el enlace de activacion real al correo mediante API HTTPS de Brevo
def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio")

    errores = []
    datos = {}

    if request.method == "POST":
        datos = {campo: request.POST.get(campo, "").strip() for campo in CAMPOS_REGISTRO}
        if "email2" not in request.POST and datos["email"]:
            datos["email2"] = datos["email"]

        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        errores = validar_registro(datos, password, password2)

        if not errores:
            usuario = User.objects.create_user(
                username=datos["username"],
                email=datos["email"].lower(),
                password=password,
                first_name=datos["first_name"],
                last_name=datos["last_name"],
                is_active=False,
            )
            Perfil.objects.create(
                usuario=usuario,
                telefono=datos["telefono"],
                direccion=datos["direccion"],
                barrio=datos["barrio"],
            )
            cliente, _ = crear_roles()
            usuario.groups.add(cliente)

            uid = urlsafe_base64_encode(force_bytes(usuario.pk))
            token = default_token_generator.make_token(usuario)
            ruta_activacion = reverse("activar_cuenta", kwargs={"uidb64": uid, "token": token})
            url_activacion = request.build_absolute_uri(ruta_activacion)

            brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
            remitente = os.environ.get("DEFAULT_FROM_EMAIL", "").strip()

            if brevo_key and remitente:
                payload = json.dumps({
                    "sender": {"name": "Patitas del Valle", "email": remitente},
                    "to": [{"email": usuario.email, "name": usuario.first_name}],
                    "subject": "Activa tu cuenta en Patitas del Valle",
                    "htmlContent": (
                        f"<h2>¡Hola, {usuario.first_name}!</h2>"
                        f"<p>Gracias por registrarte en <strong>Patitas del Valle</strong>.</p>"
                        f"<p>Para activar tu cuenta y poder iniciar sesión, haz clic en el siguiente botón:</p>"
                        f'<p><a href="{url_activacion}" style="background:#16323b;color:#fff;padding:10px 18px;text-decoration:none;border-radius:6px;">Activar mi cuenta</a></p>'
                        f"<p>O copia y pega este enlace en tu navegador:<br>{url_activacion}</p>"
                    ),
                }).encode("utf-8")

                req = urllib.request.Request(
                    "https://api.brevo.com/v3/smtp/email",
                    data=payload,
                    headers={
                        "accept": "application/json",
                        "api-key": brevo_key,
                        "content-type": "application/json",
                    },
                    method="POST",
                )
                try:
                    urllib.request.urlopen(req, timeout=10)
                except Exception:
                    pass

            messages.success(
                request,
                f"Cuenta creada para {usuario.username}. Hemos enviado un enlace de activación a {usuario.email}. "
                "Revisa tu bandeja de entrada (o spam) y haz clic en el enlace para activar tu cuenta.",
            )
            return redirect("login")

    return render(request, "app_usuarios/registro.html", {"errores": errores, "datos": datos})


# activa la cuenta al hacer clic en el enlace enviado y redirige al inicio con sesion iniciada
def activar_cuenta(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        usuario = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        usuario = None

    if usuario is not None and default_token_generator.check_token(usuario, token):
        usuario.is_active = True
        usuario.save(update_fields=["is_active"])
        login(request, usuario)
        messages.success(request, f"¡Cuenta activada! Bienvenido(a), {usuario.first_name or usuario.username}.")
        return redirect("inicio")

    messages.error(request, "El enlace de activación no es válido o ya expiró.")
    return redirect("login")


# valida credenciales e inicia sesion verificando que la cuenta este activa
def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect("inicio")

    siguiente = request.POST.get("next") or request.GET.get("next", "")
    error = None

    if request.method == "POST":
        username_ingresado = request.POST.get("username", "").strip()
        password_ingresado = request.POST.get("password", "")

        usuario_existente = User.objects.filter(username__iexact=username_ingresado).first()
        if usuario_existente and not usuario_existente.is_active and usuario_existente.check_password(password_ingresado):
            error = "Tu cuenta aún no está activada. Haz clic en el enlace de verificación enviado a tu correo."
        else:
            usuario = authenticate(request, username=username_ingresado, password=password_ingresado)
            if usuario is not None:
                login(request, usuario)
                messages.success(request, f"Hola de nuevo, {usuario.first_name or usuario.username}.")
                destino_seguro = url_has_allowed_host_and_scheme(
                    siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                )
                if siguiente and destino_seguro:
                    return redirect(siguiente)
                return redirect("inicio")
            error = "Usuario o contraseña incorrectos."

    return render(request, "app_usuarios/login.html", {"error": error, "siguiente": siguiente})


# cierra la sesion actual solo mediante envio post
@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.info(request, "Su sesión se cerró correctamente.")
    return redirect("inicio")


# muestra los datos del cliente y la lista de sus propias mascotas
@login_required
def perfil(request):
    perfil_cliente, _ = Perfil.objects.get_or_create(usuario=request.user)
    mascotas = Mascota.objects.filter(propietario=request.user)
    return render(request, "app_usuarios/perfil.html", {"perfil": perfil_cliente, "mascotas": mascotas})


# permite al cliente registrar una nueva mascota asociada a su cuenta
@login_required
def nueva_mascota(request):
    errores = []
    datos = {}

    if request.method == "POST":
        datos = {campo: request.POST.get(campo, "").strip() for campo in ("nombre", "especie", "raza", "edad_anios")}
        especies_validas = [codigo for codigo, _ in Mascota.ESPECIES]

        if not datos["nombre"]:
            errores.append("El nombre de la mascota es obligatorio.")
        elif len(datos["nombre"]) > 60:
            errores.append("El nombre de la mascota no puede superar los 60 caracteres.")
        elif datos["nombre"].isdigit():
            errores.append("El nombre de la mascota no puede contener solo números.")

        if datos["especie"] not in especies_validas:
            errores.append("Seleccione una especie válida.")

        if len(datos["raza"]) > 60:
            errores.append("La raza no puede superar los 60 caracteres.")

        if not datos["edad_anios"].isdigit() or int(datos["edad_anios"]) > 40:
            errores.append("La edad debe ser un número entero entre 0 y 40.")

        if (
            not errores
            and Mascota.objects.filter(
                propietario=request.user,
                nombre__iexact=datos["nombre"],
                especie=datos["especie"],
            ).exists()
        ):
            errores.append(f"Ya tienes registrada una mascota llamada {datos['nombre']} de esa especie.")

        if not errores:
            Mascota.objects.create(
                propietario=request.user,
                nombre=datos["nombre"],
                especie=datos["especie"],
                raza=datos["raza"],
                edad_anios=int(datos["edad_anios"]),
            )
            messages.success(request, f"{datos['nombre']} fue registrado(a) correctamente.")
            return redirect("perfil")

    return render(
        request,
        "app_usuarios/mascota_form.html",
        {"errores": errores, "datos": datos, "especies": Mascota.ESPECIES},
    )