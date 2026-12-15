from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models


# categorias para agrupar los productos de la tienda
class Categoria(models.Model):
    nombre = models.CharField(max_length=60, unique=True, verbose_name="Nombre de la categoría")
    descripcion = models.CharField(max_length=200, blank=True, verbose_name="Descripción")

    class Meta:
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


# productos disponibles para la venta
class Producto(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    stock = models.PositiveIntegerField(default=0, verbose_name="Unidades en inventario")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, verbose_name="Categoría")
    imagen = models.ImageField(upload_to="productos/", blank=True)
    disponible = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


    @property
    def imagen_estatica(self):
        nombre = self.nombre.lower()
        mapa = {
            "arena": "catalogo-tienda-mascotas/arena.png",
            "cama": "catalogo-tienda-mascotas/cama.png",
            "cepillo": "catalogo-tienda-mascotas/cepillo.png",
            "collar": "catalogo-tienda-mascotas/collar.png",
            "gatito": "catalogo-tienda-mascotas/concentrado-gatito.png",
            "adulto": "catalogo-tienda-mascotas/concentrado-adult.png",
            "concentrado": "catalogo-tienda-mascotas/concentrado-adult.png",
            "correa": "catalogo-tienda-mascotas/correa.png",
            "cuerda": "catalogo-tienda-mascotas/cuerda.png",
            "huacal": "catalogo-tienda-mascotas/huacal.png",
            "pelota": "catalogo-tienda-mascotas/pelota.png",
            "rascador": "catalogo-tienda-mascotas/rascador.png",
            "shampoo": "catalogo-tienda-mascotas/shampoo.png",
            "snack": "catalogo-tienda-mascotas/snacks.png",
        }
        for clave, ruta in mapa.items():
            if clave in nombre:
                return ruta
        return ""


# servicios de peluqueria veterinaria y paseos con agenda
class Servicio(models.Model):
    TIPOS = [
        ("PELUQUERIA", "Peluquería"),
        ("VETERINARIA", "Veterinaria"),
        ("PASEO", "Paseo"),
    ]

    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=12, choices=TIPOS)
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    duracion_minutos = models.PositiveIntegerField(default=60, verbose_name="Duración (minutos)")
    imagen = models.ImageField(upload_to="servicios/", blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["tipo", "nombre"]

    def __str__(self):
            return f"{self.nombre} ({self.get_tipo_display()})"

    @property
    def imagen_estatica(self):
        nombre = self.nombre.lower()
        mapa = {
            "paseo": "servicios-veterinaria/paseo.png",
            "gato": "servicios-veterinaria/bano-gato.png",
            "baño": "servicios-veterinaria/bano.png",
            "bano": "servicios-veterinaria/bano.png",
            "consulta": "servicios-veterinaria/consulta.png",
            "desparasit": "servicios-veterinaria/desparasitacion.png",
            "vacuna": "servicios-veterinaria/vacunacion.png",
            "dental": "servicios-veterinaria/limpieza-dental.png",
            "urgencia": "servicios-veterinaria/urgencias.png",
        }
        for clave, ruta in mapa.items():
            if clave in nombre:
                return ruta
        return ""
    
    

    





    

    