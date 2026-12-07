from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from core import views


urlpatterns = [
    path("admin/", admin.site.urls),

    # Login y registro
    path("", views.login_view, name="login"),
    path("registro/", views.registro_view, name="registro"),

    # Home y páginas normales
    path("home/", views.home, name="home"),
    path("contacto/", views.contacto, name="contacto"),
    path("destinos/", views.destinos, name="destinos"),
    path("emprendimientos/", views.emprendimientos, name="emprendimientos"),
    path("galerias/", views.galerias, name="galerias"),
    path("hospedaje/", views.hospedaje, name="hospedaje"),
    path("gastronomia/", views.gastronomia, name="gastronomia"),

    # Panel administrador
    path("admin_login/", views.admin_login, name="admin_login"),
    path("admin_panel/", views.admin_panel, name="admin_panel"),
    path(
        "gestion_usuarios/",
        views.gestion_usuarios,
        name="gestion_usuarios",
    ),
    path(
        "gestion_productos/",
        views.gestion_productos,
        name="gestion_productos",
    ),
    path("reportes/", views.reportes, name="reportes"),
    path("configuracion/", views.configuracion, name="configuracion"),
    path(
        "editar_producto/<int:producto_id>/",
        views.editar_producto,
        name="editar_producto",
    ),
    path(
        "eliminar_producto/<int:producto_id>/",
        views.eliminar_producto,
        name="eliminar_producto",
    ),
    path(
        "editar_usuario/<int:usuario_id>/",
        views.editar_usuario,
        name="editar_usuario",
    ),
    path(
        "eliminar_usuario/<int:usuario_id>/",
        views.eliminar_usuario,
        name="eliminar_usuario",
    ),
    path(
        "preguntas-frecuentes/",
        views.preguntas_frecuentes,
        name="preguntas_frecuentes",
    ),

    # API para guardar y consultar calificaciones
    path(
        "api/calificaciones/",
        views.calificaciones_api,
        name="calificaciones_api",
    ),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )