import json

from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Avg, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import Calificacion, Comentario, Producto


# ---------------- LOGIN Y REGISTRO ----------------

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            return render(
                request,
                "login.html",
                {
                    "error": "Escribe tu usuario y contraseña.",
                    "username": username,
                },
            )

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None:
            login(request, user)
            return redirect("home")

        return render(
            request,
            "login.html",
            {
                "error": "El usuario o la contraseña son incorrectos.",
                "username": username,
            },
        )

    return render(request, "login.html")


def registro_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        datos = {
            "username": username,
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
        }

        if not username or not email or not password or not confirm_password:
            return render(
                request,
                "registro.html",
                {
                    **datos,
                    "error": "Completa todos los campos obligatorios.",
                },
            )

        if password != confirm_password:
            return render(
                request,
                "registro.html",
                {
                    **datos,
                    "error": "Las contraseñas no coinciden.",
                },
            )

        if User.objects.filter(username__iexact=username).exists():
            return render(
                request,
                "registro.html",
                {
                    **datos,
                    "error": "Ese nombre de usuario ya está registrado.",
                },
            )

        try:
            User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password,
            )
        except IntegrityError:
            return render(
                request,
                "registro.html",
                {
                    **datos,
                    "error": "Ese nombre de usuario ya existe.",
                },
            )

        return redirect("login")

    return render(request, "registro.html")


def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None and user.is_staff:
            login(request, user)
            return redirect("admin_panel")

        return render(
            request,
            "admin_login.html",
            {"error": "Acceso denegado. Se requiere una cuenta administradora."},
        )

    return render(request, "admin_login.html")


# ---------------- PANEL ADMIN ----------------

def admin_panel(request):
    usuarios = User.objects.all()
    return render(request, "admin_panel.html", {"usuarios": usuarios})


def gestion_usuarios(request):
    usuarios = (
        User.objects
        .all()
        .prefetch_related("calificaciones")
        .order_by("username")
    )

    conteos = {
        fila["valor"]: fila["cantidad"]
        for fila in (
            Calificacion.objects
            .values("valor")
            .annotate(cantidad=Count("id"))
        )
    }

    total_votos = sum(conteos.values())

    suma_votos = sum(
        valor * cantidad
        for valor, cantidad in conteos.items()
    )

    puntuacion_general = (
        round(suma_votos / total_votos, 1)
        if total_votos
        else 0
    )

    distribucion_calificaciones = []

    for valor in range(5, 0, -1):
        cantidad = conteos.get(valor, 0)
        porcentaje = (
            round(cantidad * 100 / total_votos, 1)
            if total_votos
            else 0
        )

        distribucion_calificaciones.append({
            "valor": valor,
            "cantidad": cantidad,
            "porcentaje": porcentaje,
        })

    return render(
        request,
        "gestion_usuarios.html",
        {
            "usuarios": usuarios,
            "puntuacion_general": puntuacion_general,
            "total_votos": total_votos,
            "distribucion_calificaciones": distribucion_calificaciones,
        },
    )


def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        datos_formulario = {
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
        }

        if not username or not email:
            return render(
                request,
                "editar_usuario.html",
                {
                    "usuario": usuario,
                    "datos_formulario": datos_formulario,
                    "error": "El nombre de usuario y el correo son obligatorios.",
                },
            )

        nombre_ya_usado = (
            User.objects
            .filter(username__iexact=username)
            .exclude(id=usuario.id)
            .exists()
        )

        if nombre_ya_usado:
            return render(
                request,
                "editar_usuario.html",
                {
                    "usuario": usuario,
                    "datos_formulario": datos_formulario,
                    "error": "Ese nombre de usuario ya está registrado.",
                },
            )

        # La contraseña solo se modifica si se escribió en el formulario.
        if password or confirm_password:
            if password != confirm_password:
                return render(
                    request,
                    "editar_usuario.html",
                    {
                        "usuario": usuario,
                        "datos_formulario": datos_formulario,
                        "error": "Las contraseñas no coinciden.",
                    },
                )

            try:
                validate_password(password, user=usuario)
            except ValidationError as error:
                return render(
                    request,
                    "editar_usuario.html",
                    {
                        "usuario": usuario,
                        "datos_formulario": datos_formulario,
                        "error": " ".join(error.messages),
                    },
                )

            # set_password aplica el hash seguro de Django.
            usuario.set_password(password)

        usuario.username = username
        usuario.first_name = first_name
        usuario.last_name = last_name
        usuario.email = email
        usuario.save()

        return redirect("gestion_usuarios")

    return render(
        request,
        "editar_usuario.html",
        {"usuario": usuario},
    )


def eliminar_usuario(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)
    usuario.delete()
    return redirect("gestion_usuarios")


# ---------------- CRUD DE PRODUCTOS ----------------

def gestion_productos(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        descripcion = request.POST.get("descripcion", "").strip()
        imagen = request.FILES.get("imagen")
        categoria = request.POST.get("categoria", "").strip()

        categorias_validas = {
            "turismo",
            "hospedaje",
            "gastronomia",
            "galeria",
            "emprendimiento",
        }

        if nombre and descripcion and categoria in categorias_validas:
            Producto.objects.create(
                nombre=nombre,
                descripcion=descripcion,
                imagen=imagen,
                categoria=categoria,
            )

    productos = Producto.objects.all().order_by("categoria", "nombre")

    return render(
        request,
        "gestion_productos.html",
        {"productos": productos},
    )


def editar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)

    if request.method == "POST":
        producto.nombre = request.POST.get(
            "nombre",
            producto.nombre,
        ).strip()
        producto.descripcion = request.POST.get(
            "descripcion",
            producto.descripcion,
        ).strip()

        categorias_validas = {
            "turismo",
            "hospedaje",
            "gastronomia",
            "galeria",
            "emprendimiento",
        }

        categoria = request.POST.get("categoria", "").strip()

        if categoria in categorias_validas:
            producto.categoria = categoria

        imagen_nueva = request.FILES.get("imagen")
        if imagen_nueva:
            producto.imagen = imagen_nueva

        direccion = request.POST.get(
            "direccion",
            request.POST.get("ubicacion", ""),
        ).strip()

        if producto.categoria == "turismo":
            producto.direccion = direccion

        elif producto.categoria == "galeria":
            producto.direccion = request.POST.get(
                "lugar",
                direccion,
            ).strip()

        elif producto.categoria == "emprendimiento":
            producto.artesana = request.POST.get(
                "artesano",
                request.POST.get("artesana", ""),
            ).strip()
            producto.experiencia = request.POST.get(
                "experiencia",
                "",
            ).strip()
            producto.elaboracion = request.POST.get(
                "elaboracion",
                "",
            ).strip()
            producto.direccion = direccion

        elif producto.categoria == "hospedaje":
            producto.tarifa_aproximada = request.POST.get(
                "tarifa_aproximada",
                "",
            ).strip()
            producto.habitaciones = request.POST.get(
                "habitaciones",
                "",
            ).strip()
            producto.servicios = request.POST.get(
                "servicios",
                "",
            ).strip()
            producto.direccion = direccion

        else:
            producto.artesana = ""
            producto.experiencia = ""
            producto.elaboracion = ""
            producto.tarifa_aproximada = ""
            producto.habitaciones = ""
            producto.servicios = ""

        producto.save()
        return redirect("gestion_productos")

    return render(
        request,
        "editar_producto.html",
        {"producto": producto},
    )


def eliminar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    producto.delete()
    return redirect("gestion_productos")


# ---------------- CONFIGURACIÓN ----------------

def reportes(request):
    return render(request, "reportes.html")


def configuracion(request):
    if request.method == "POST":
        titulo = request.POST.get("titulo", "Villa 360")
        color = request.POST.get("color", "#2d6a0d")

        request.session["titulo"] = titulo
        request.session["color"] = color

        return render(
            request,
            "configuracion.html",
            {
                "titulo": titulo,
                "color": color,
                "mensaje": "Cambios guardados correctamente",
            },
        )

    titulo = request.session.get("titulo", "Villa 360")
    color = request.session.get("color", "#2d6a0d")

    return render(
        request,
        "configuracion.html",
        {
            "titulo": titulo,
            "color": color,
        },
    )


# ---------------- PÁGINAS NORMALES ----------------

def home(request):
    return render(request, "index.html")


def contacto(request):
    if not request.session.session_key:
        request.session.create()

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "crear":
            nombre = request.POST.get("nombre", "").strip()
            email = request.POST.get("email", "").strip()
            descripcion = request.POST.get("descripcion", "").strip()

            try:
                calificacion = int(
                    request.POST.get("calificacion", "")
                )
            except (TypeError, ValueError):
                calificacion = 0

            if nombre and email and descripcion and 1 <= calificacion <= 5:
                Comentario.objects.create(
                    nombre=nombre,
                    email=email,
                    descripcion=descripcion,
                    calificacion=calificacion,
                    owner_session_key=request.session.session_key,
                )

        elif accion in ("editar", "eliminar"):
            comentario = get_object_or_404(
                Comentario,
                id=request.POST.get("comentario_id"),
                owner_session_key=request.session.session_key,
            )

            if accion == "eliminar":
                comentario.delete()
            else:
                nombre = request.POST.get("nombre", "").strip()
                email = request.POST.get("email", "").strip()
                descripcion = request.POST.get("descripcion", "").strip()

                try:
                    calificacion = int(
                        request.POST.get("calificacion", "")
                    )
                except (TypeError, ValueError):
                    calificacion = 0

                if (
                    nombre
                    and email
                    and descripcion
                    and 1 <= calificacion <= 5
                ):
                    comentario.nombre = nombre
                    comentario.email = email
                    comentario.descripcion = descripcion
                    comentario.calificacion = calificacion
                    comentario.save()

        return redirect("contacto")

    comentarios = Comentario.objects.all()

    return render(
        request,
        "contacto.html",
        {"comentarios": comentarios},
    )


def destinos(request):
    productos = Producto.objects.filter(categoria="turismo")
    return render(
        request,
        "destinos.html",
        {"productos": productos},
    )


def emprendimientos(request):
    productos = Producto.objects.filter(
        categoria__in=["emprendimiento", "emprendimientos"]
    )
    return render(
        request,
        "emprendimientos.html",
        {"productos": productos},
    )


def galerias(request):
    productos = Producto.objects.filter(categoria="galeria")
    return render(
        request,
        "galerias.html",
        {"productos": productos},
    )


def hospedaje(request):
    productos = Producto.objects.filter(categoria="hospedaje")

    item_ids = [
        "cabanas-arriaga",
        "hotel-villa-360",
        "posada-victoria",
    ]

    item_ids.extend(
        f"producto-{producto.id}"
        for producto in productos
    )

    estadisticas = obtener_estadisticas(item_ids)

    votos_usuario = {}
    if request.user.is_authenticated:
        votos_usuario = dict(
            Calificacion.objects.filter(
                usuario=request.user,
                item_id__in=item_ids,
            ).values_list("item_id", "valor")
        )

    return render(
        request,
        "hospedaje.html",
        {
            "productos": productos,
            "estadisticas": estadisticas,
            "votos_usuario": votos_usuario,
        },
    )


def gastronomia(request):
    productos = Producto.objects.filter(categoria="gastronomia")
    return render(
        request,
        "gastronomia.html",
        {"productos": productos},
    )


def preguntas_frecuentes(request):
    return render(request, "preguntas_frecuentes.html")


def contenidos(request):
    return render(request, "contenidos.html")


# ---------------- CALIFICACIONES ----------------

def obtener_estadisticas(item_ids):
    resultados = {}

    for item_id in item_ids:
        datos = Calificacion.objects.filter(
            item_id=item_id
        ).aggregate(
            promedio=Avg("valor"),
            total=Count("id"),
        )

        resultados[item_id] = {
            "promedio": round(datos["promedio"] or 0, 2),
            "total": datos["total"],
        }

    return resultados


@require_http_methods(["GET", "POST"])
def calificaciones_api(request):
    # GET público: consultar la calificación general.
    if request.method == "GET":
        item_id = request.GET.get("item_id", "").strip()

        if not item_id or len(item_id) > 100:
            return JsonResponse(
                {"error": "Identificador inválido."},
                status=400,
            )

        estadisticas = obtener_estadisticas([item_id])
        usuario_voto = None

        if request.user.is_authenticated:
            voto = Calificacion.objects.filter(
                item_id=item_id,
                usuario=request.user,
            ).first()

            usuario_voto = voto.valor if voto else None

        return JsonResponse({
            "item_id": item_id,
            "stats": estadisticas[item_id],
            "usuario_voto": usuario_voto,
        })

    # POST: solo usuarios autenticados pueden votar.
    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Debes iniciar sesión para calificar."},
            status=401,
        )

    try:
        datos = json.loads(request.body)
        item_id = str(datos.get("item_id", "")).strip()
        valor = int(datos.get("rating", 0))
    except (json.JSONDecodeError, TypeError, ValueError):
        return JsonResponse(
            {"error": "Datos inválidos."},
            status=400,
        )

    if not item_id or len(item_id) > 100:
        return JsonResponse(
            {"error": "Identificador inválido."},
            status=400,
        )

    if valor not in range(1, 6):
        return JsonResponse(
            {"error": "La calificación debe estar entre 1 y 5."},
            status=400,
        )

    Calificacion.objects.update_or_create(
        item_id=item_id,
        usuario=request.user,
        defaults={
            "valor": valor,
            "owner_session_key": request.session.session_key or "",
        },
    )

    estadisticas = obtener_estadisticas([item_id])

    return JsonResponse({
        "item_id": item_id,
        "stats": estadisticas[item_id],
        "usuario_voto": valor,
    })