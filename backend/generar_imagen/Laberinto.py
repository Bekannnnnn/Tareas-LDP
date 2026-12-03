import math
import random
from datetime import timedelta

import cv2
from django.utils import timezone

from backend.models import Bala, Inventario, Pared, Puerta, Punto
from backend.generar_imagen.Apuesta import tiene_poder
from backend.generar_imagen.Jugador import Jugador
from backend.generar_imagen.Mundo import CELDA, H, INICIO, JUNTO_A_META, META, TALLA_JUGADOR, W

CANTIDAD_PUERTAS = 2
CANTIDAD_PUNTOS = 20
VALOR_PUNTO = 5
DURACION_MIN = 8
DURACION_MAX = 20
GROSOR = CELDA
LARGO = 2 * CELDA


def crear_matriz_laberinto(ancho_celdas, alto_celdas):

    w = ancho_celdas if ancho_celdas % 2 != 0 else ancho_celdas + 1
    h = alto_celdas if alto_celdas % 2 != 0 else alto_celdas + 1

    grid = [[1 for _ in range(w)] for _ in range(h)]

    def obtener_vecinos(x, y):
        vecinos = []
        direcciones = [(0, -2), (0, 2), (-2, 0), (2, 0)]
        for dx, dy in direcciones:
            nx, ny = x + dx, y + dy
            if 0 < nx < w - 1 and 0 < ny < h - 1:
                if grid[ny][nx] == 1:
                    vecinos.append((nx, ny, dx // 2, dy // 2))
        return vecinos

    stack = [(1, 1)]
    grid[1][1] = 0

    while stack:
        x, y = stack[-1]
        vecinos = obtener_vecinos(x, y)
        if vecinos:
            nx, ny, pdx, pdy = random.choice(vecinos)
            grid[y + pdy][x + pdx] = 0
            grid[ny][nx] = 0
            stack.append((nx, ny))
        else:
            stack.pop()

    return grid


def reiniciar_laberinto(personaje):
\

    grid = crear_matriz_laberinto(30, 15)
    filas = len(grid)
    cols = len(grid[0])
    cell_w = W / cols
    cell_h = H / filas

    jugador_ref = Jugador(personaje)
    zonas_libres = [
        (INICIO[0], INICIO[1], TALLA_JUGADOR, TALLA_JUGADOR),
        (META.x, META.y, META.ancho, META.alto),
        (JUNTO_A_META[0], JUNTO_A_META[1], TALLA_JUGADOR, TALLA_JUGADOR),
    ]

    paredes_nuevas = []
    caminos = []


    for y in range(filas):
        for x in range(cols):
            px = int(x * cell_w)
            py = int(y * cell_h)
            pw = int((x + 1) * cell_w) - px
            ph = int((y + 1) * cell_h) - py

            toca_zona_libre = any(
                jugador_ref.hay_colision(px, py, pw, ph, zx, zy, zw, zh)
                for zx, zy, zw, zh in zonas_libres
            )

            if grid[y][x] == 1 and not toca_zona_libre:
                izq = 0 if x == 0 else 3
                der = 0 if x == cols - 1 else 3
                arr = 0 if y == 0 else 3
                abj = 0 if y == filas - 1 else 3
                paredes_nuevas.append(
                    Pared(
                        x=px + izq,
                        y=py + arr,
                        ancho=max(8, pw - izq - der),
                        alto=max(8, ph - arr - abj),
                    )
                )
            elif grid[y][x] == 0 and not toca_zona_libre:
                caminos.append((px + pw // 2, py + ph // 2))

    Pared.objects.all().delete()
    Pared.objects.bulk_create(paredes_nuevas)

    Punto.objects.all().delete()
    elegidos = random.sample(caminos, min(CANTIDAD_PUNTOS, len(caminos)))
    Punto.objects.bulk_create([Punto(x=cx, y=cy, valor=VALOR_PUNTO) for cx, cy in elegidos])

    Bala.objects.filter(personaje=personaje).delete()
    Inventario.objects.filter(personaje=personaje).update(fichas=0, aposto_en_visita=False)
    personaje.x, personaje.y = INICIO
    personaje.save()


def ranuras():

    lugares = []
    for y in range(CELDA, H - CELDA - LARGO + 1, CELDA):
        lugares.append((0, y, GROSOR, LARGO))
        lugares.append((W - GROSOR, y, GROSOR, LARGO))
    for x in range(CELDA, W - CELDA - LARGO + 1, CELDA):
        lugares.append((x, 0, LARGO, GROSOR))
        lugares.append((x, H - GROSOR, LARGO, GROSOR))
    return lugares


def _libre(jugador, lugar, otras):

    ocupado = [(jugador.x, jugador.y, TALLA_JUGADOR, TALLA_JUGADOR)]
    ocupado += [(o.x, o.y, o.ancho, o.alto) for o in otras]
    return not any(jugador.hay_colision(*lugar, *o) for o in ocupado)


def _reubicar(puerta, otras, jugador, ahora):

    actual = (puerta.x, puerta.y, puerta.ancho, puerta.alto)
    libres = [r for r in ranuras() if r != actual and _libre(jugador, r, otras)]
    if libres:
        puerta.x, puerta.y, puerta.ancho, puerta.alto = random.choice(libres)
    puerta.expira = ahora + timedelta(seconds=random.uniform(DURACION_MIN, DURACION_MAX))
    puerta.save()


def actualizar_puertas(jugador, ahora=None):

    ahora = ahora or timezone.now()
    puertas = list(Puerta.objects.order_by("id"))
    while len(puertas) < CANTIDAD_PUERTAS:
        puertas.append(Puerta(destino="apuesta", expira=ahora))
    for puerta in puertas:
        if puerta.pk is None or puerta.expira <= ahora:
            otras = [o for o in puertas if o is not puerta and o.pk is not None]
            _reubicar(puerta, otras, jugador, ahora)
    return puertas


def segundos_restantes(puerta, ahora=None):
    ahora = ahora or timezone.now()
    return max(0.0, (puerta.expira - ahora).total_seconds())


def dibujar_puertas(img, puertas, ahora):

    for puerta in puertas:
        p1 = (puerta.x, puerta.y)
        p2 = (puerta.x + puerta.ancho - 1, puerta.y + puerta.alto - 1)
        cv2.rectangle(img, p1, p2, (19, 69, 139), -1)
        cv2.rectangle(img, p1, p2, (0, 215, 255), 2)
        segundos = math.ceil(segundos_restantes(puerta, ahora))
        cv2.putText(
            img, f"{segundos}s", (puerta.x + 3, puerta.y + puerta.alto // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1,
        )


def estado_inventario(inventario, puertas=None, ahora=None, mensaje=""):
    estado = {
        "fichas": inventario.fichas,
        "paredes": inventario.paredes_rompibles,
        "magica": inventario.puerta_magica,
        "veloz": inventario.pasos_veloces,
        "tiene_poder": tiene_poder(inventario),
        "aposto_en_visita": getattr(inventario, "aposto_en_visita", False),
        "mensaje": mensaje,
    }
    if puertas:
        estado["puertas_en"] = round(min(segundos_restantes(p, ahora) for p in puertas), 1)
    return estado
