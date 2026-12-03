from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from backend.views import (
    seleccion_personaje, seleccionar_personaje, generar_imagen, tablero,
    reiniciar_laberinto_vista, apuesta, generar_imagen_apuesta, apostar,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/seleccion-personaje', seleccion_personaje),
    path('api/seleccionar-personaje/<int:id>', seleccionar_personaje, name='seleccionar_personaje'),
    path('api/generar-imagen', generar_imagen, name='generar_imagen'),
    path('tablero', tablero, name='tablero'),
    path('reiniciar-laberinto', reiniciar_laberinto_vista, name='reiniciar_laberinto'),
    path('apuesta', apuesta, name='apuesta'),
    path('api/generar-imagen-apuesta', generar_imagen_apuesta, name='generar_imagen_apuesta'),
    path('api/apostar', apostar, name='apostar'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
