from django.contrib.auth.models import User
from django.db import models


class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True)
    contraseña = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre


class LugarTuristico(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    ubicacion = models.CharField(max_length=200)
    imagen = models.ImageField(upload_to="lugares/", blank=True, null=True)

    def __str__(self):
        return self.nombre


class Gastronomia(models.Model):
    nombre = models.CharField(max_length=200)
    tipo = models.CharField(max_length=100)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to="gastronomia/", blank=True, null=True)

    def __str__(self):
        return f"{self.nombre} - {self.tipo}"


class Hospedaje(models.Model):
    nombre = models.CharField(max_length=200)
    direccion = models.CharField(max_length=200)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    imagen = models.ImageField(upload_to="hospedaje/", blank=True, null=True)

    def __str__(self):
        return self.nombre


class Emprendimiento(models.Model):
    nombre = models.CharField(max_length=200)
    categoria = models.CharField(max_length=100)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to="emprendimientos/", blank=True, null=True)

    def __str__(self):
        return f"{self.nombre} ({self.categoria})"


class Galeria(models.Model):
    titulo = models.CharField(max_length=200)
    imagen = models.ImageField(upload_to="galeria/")
    descripcion = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.titulo


class Producto(models.Model):
    CATEGORIAS = [
        ("gastronomia", "Gastronomía"),
        ("hospedaje", "Hospedaje"),
        ("emprendimiento", "Emprendimiento"),
        ("artesania", "Artesanía"),
        ("turismo", "Turismo"),
    ]

    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to="productos/", blank=True, null=True)
    categoria = models.CharField(
        max_length=50,
        choices=CATEGORIAS,
        default="gastronomia",
    )

    # Ubicación para turismo, hospedaje y emprendimientos
    direccion = models.CharField(max_length=200, blank=True)

    # Campos que se usan cuando la categoría es emprendimiento
    artesana = models.CharField(max_length=200, blank=True)
    experiencia = models.CharField(max_length=200, blank=True)
    elaboracion = models.TextField(blank=True)

    # Campos que se usan cuando la categoría es hospedaje
    tarifa_aproximada = models.CharField(max_length=150, blank=True)
    habitaciones = models.CharField(max_length=200, blank=True)
    servicios = models.TextField(blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.categoria})"


class Comentario(models.Model):
    nombre = models.CharField(max_length=100)
    email = models.EmailField()
    calificacion = models.PositiveSmallIntegerField()
    descripcion = models.TextField()
    owner_session_key = models.CharField(max_length=40, db_index=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"{self.nombre} — {self.calificacion}/5"


class Calificacion(models.Model):
    item_id = models.CharField(max_length=100, db_index=True)
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="calificaciones",
        null=True,
        blank=True,
    )
    owner_session_key = models.CharField(
        max_length=40,
        db_index=True,
        blank=True,
    )
    valor = models.PositiveSmallIntegerField()
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["item_id", "usuario"],
                name="unique_calificacion_usuario",
                condition=models.Q(usuario__isnull=False),
            )
        ]

    def __str__(self):
        return f"{self.usuario}: {self.item_id}: {self.valor}/5"