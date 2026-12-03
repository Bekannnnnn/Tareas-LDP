import os
import random
import json
import cv2
import numpy as np
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.urls import reverse
from django.utils import timezone
from backend.models import Personaje, PersonajeSeleccionado, Bala, Pared, Inventario, Punto
from backend.generar_imagen.Jugador import Jugador
from backend.generar_imagen.Mundo import (
    CASINO_ENTRADA, CASINO_MAQUINA, CASINO_SALIDA, DIRECCIONES, INICIO, META,
    TALLA_JUGADOR, junto_a, mover, puerta_magica,
)
from backend.generar_imagen.Laberinto import (
    actualizar_puertas, crear_matriz_laberinto, dibujar_puertas,
    estado_inventario, reiniciar_laberinto,
)
from backend.generar_imagen.Apuesta import COSTO, PREMIO_META, SinFichas, YaTienePoder, tiene_poder
from backend.generar_imagen.Apuesta import apostar as tirar_apuesta

W = 1000
H = 500
PATH = os.getcwd()


def dibujar_laberinto_en_imagen(img, grid):
    filas = len(grid)
    cols = len(grid[0])

    cell_w = W / cols
    cell_h = H / filas

    color_pared = (100, 200, 100)

    for y in range(filas):
        for x in range(cols):
            if grid[y][x] == 1:
                pt1 = (int(x * cell_w), int(y * cell_h))
                pt2 = (int((x + 1) * cell_w), int((y + 1) * cell_h))
                cv2.rectangle(img, pt1, pt2, color_pared, -1)


def seleccion_personaje(request):
    personajes_db = Personaje.objects.all()
    personajes = []

    for p in personajes_db:
        foo = {
            "id": p.id,
            "nombre": p.nombre,
            "imagen_url": p.imagen.url
        }
        personajes.append(foo)

    ps = PersonajeSeleccionado.objects.first()
    personaje_seleccionado = None
    if ps and ps.seleccionado:
        personaje_seleccionado = {
            "nombre": ps.seleccionado.nombre,
            "imagen_url": ps.seleccionado.imagen.url
        }

    return render(request, "seleccion_personaje.html", {
        "personajes": personajes,
        "personaje_seleccionado": personaje_seleccionado
    })


@require_POST
def seleccionar_personaje(request, id):
    personaje = get_object_or_404(Personaje, id=id)
    ps = PersonajeSeleccionado.objects.first()
    if ps:
        ps.seleccionado = personaje
        ps.save()
    else:
        PersonajeSeleccionado.objects.create(seleccionado=personaje)
    inv, _ = Inventario.objects.get_or_create(personaje=personaje)
    inv.fichas = 0
    inv.aposto_en_visita = False
    inv.save()
    return JsonResponse({"id": personaje.id, "nombre": personaje.nombre})


def generar_imagen(request):
    ancho_celda = 30
    alto_celda = 15
    ps = PersonajeSeleccionado.objects.first()
    if not ps or not ps.seleccionado:
        return HttpResponse("No hay personaje seleccionado", status=400)

    p = ps.seleccionado
    jugador = Jugador(p, velocidad=12)
    clave = request.GET.get("tecla", "")


    inventario, _ = Inventario.objects.get_or_create(personaje=p)
    if request.GET.get("nuevo_juego") == "1" or not Pared.objects.exists():
        reiniciar_laberinto(p)
        inventario.refresh_from_db()
        jugador = Jugador(p, velocidad=12)
    ahora = timezone.now()
    puertas = actualizar_puertas(jugador, ahora)
    paredes = list(Pared.objects.all())


    try:
        personaje = cv2.imread(PATH + p.imagen.url)
        personaje = cv2.resize(personaje, (TALLA_JUGADOR, TALLA_JUGADOR))
    except Exception:
        personaje = np.zeros((TALLA_JUGADOR, TALLA_JUGADOR, 3), dtype=np.uint8)

    mensaje = ""
    evento = None
    puerta_cruzada = None
    if clave == "m" and inventario.puerta_magica > 0:

        inventario.puerta_magica -= 1
        x, y = puerta_magica(jugador)
        mensaje = "¡Puerta mágica! Apareces junto a la meta."
    else:
        veloz = clave in DIRECCIONES and inventario.pasos_veloces > 0
        if veloz:
            inventario.pasos_veloces -= 1
        mov = mover(jugador, clave, paredes, puertas, META,
                    rompe=inventario.paredes_rompibles, pasos=2 if veloz else 1)
        x, y, evento = mov["x"], mov["y"], mov["evento"]
        puerta_cruzada = mov["puerta"]
        if mov["cargas_usadas"]:
            inventario.paredes_rompibles -= mov["cargas_usadas"]
            Pared.objects.filter(pk__in=[w.pk for w in mov["paredes_rotas"]]).delete()
            paredes = [w for w in paredes if w not in mov["paredes_rotas"]]
            mensaje = "¡Pared rota!"


    puntos = list(Punto.objects.all())
    recogidos_ids = []
    fichas_ganadas = 0
    for punto in puntos:
        if jugador.hay_colision(x, y, TALLA_JUGADOR, TALLA_JUGADOR, punto.x - 6, punto.y - 6, 12, 12):
            recogidos_ids.append(punto.pk)
            fichas_ganadas += punto.valor
    if recogidos_ids:
        Punto.objects.filter(pk__in=recogidos_ids).delete()
        puntos = [pt for pt in puntos if pt.pk not in recogidos_ids]
        inventario.fichas += fichas_ganadas
        if not mensaje:
            mensaje = f"+{fichas_ganadas} fichas recolectadas."


    p.x = x
    p.y = y
    if clave in DIRECCIONES:
        p.direccion = clave
    p.save()


    redirigir = None
    if evento == "puerta":

        inventario.lab_x, inventario.lab_y = x, y
        inventario.aposto_en_visita = False
        p.x, p.y = CASINO_ENTRADA
        p.save()
        redirigir = reverse(puerta_cruzada.destino)
    elif evento == "meta":
        reiniciar_laberinto(p)
        inventario.refresh_from_db()
        inventario.fichas += PREMIO_META
        x, y = INICIO
        paredes = list(Pared.objects.all())
        puntos = list(Punto.objects.all())
        mensaje = f"¡Llegaste a la meta! +{PREMIO_META} fichas. Empieza una nueva ronda."
    inventario.save()


    img = np.full((H, W, 3), 255, dtype=np.uint8)


    cv2.rectangle(img, (0, 0), (W - 1, H - 1), (100, 200, 100), 4)

    for w in paredes:
        cv2.rectangle(img, (w.x, w.y), (w.x + w.ancho - 1, w.y + w.alto - 1), (0, 0, 0), -1)


    for punto in puntos:
        cv2.circle(img, (punto.x, punto.y), 6, (0, 215, 255), -1)
        cv2.circle(img, (punto.x, punto.y), 6, (0, 140, 255), 1)

    dibujar_puertas(img, puertas, ahora)


    tx, ty = 850, 250
    cv2.rectangle(img, (tx, ty), (tx + 40, ty + 40), (0, 0, 255), -1)


    h_pers, w_pers = personaje.shape[:2]
    img[y:y+h_pers, x:x+w_pers] = personaje

    if clave == "b":
        cx, cy = (int(x + (int((W / ancho_celda)) / 2)), int(y + (int((H / alto_celda)) / 2)))
        if p.direccion == "d":
            cx += int(int((W / ancho_celda)) / 2)
        elif p.direccion == "a":
            cx -= int(int((W / ancho_celda)) / 2)
        elif p.direccion == "w":
            cy -= int(int((H / alto_celda)) / 2)
        elif p.direccion == "s":
            cy += int(int((H / alto_celda)) / 2)
        cv2.circle(img, (cx, cy), 3, (255, 0, 0))
        Bala.objects.create(
            personaje=p,
            x=cx,
            y=cy,
            velocidad=50,
            talla=3,
            direccion=p.direccion
        )

    for b in Bala.objects.filter(personaje=p):
        if b.direccion == "d":
            b.x = b.x + b.velocidad
        elif b.direccion == "a":
            b.x = b.x - b.velocidad
        elif b.direccion == "w":
            b.y = b.y - b.velocidad
        elif b.direccion == "s":
            b.y = b.y + b.velocidad

        b.save()
        cv2.circle(img, (b.x, b.y), 3, (255, 0, 0))

    ok, buffer = cv2.imencode(".jpg", img)
    respuesta = HttpResponse(buffer.tobytes(), content_type="image/jpeg")
    respuesta["X-Estado"] = json.dumps(estado_inventario(inventario, puertas, ahora, mensaje))
    if redirigir:
        respuesta["X-Redirigir"] = redirigir
    return respuesta


def tablero(request):
    return render(request, "tablero.html")


def reiniciar_laberinto_vista(request):
    ps = PersonajeSeleccionado.objects.first()
    if not ps or not ps.seleccionado:
        return HttpResponse("No hay personaje seleccionado", status=400)
    reiniciar_laberinto(ps.seleccionado)
    return render(request, "laberinto_reiniciado.html")


def apuesta(request):
    return render(request, "apuesta.html", {"costo": COSTO})


def generar_imagen_apuesta(request):
    ancho_celda = 30
    alto_celda = 15
    ps = PersonajeSeleccionado.objects.first()
    if not ps or not ps.seleccionado:
        return HttpResponse("No hay personaje seleccionado", status=400)

    p = ps.seleccionado
    inventario, _ = Inventario.objects.get_or_create(personaje=p)
    jugador = Jugador(p, velocidad=12)
    clave = request.GET.get("tecla", "")


    try:
        personaje = cv2.imread(PATH + p.imagen.url)
        personaje = cv2.resize(personaje, (TALLA_JUGADOR, TALLA_JUGADOR))
    except Exception:
        personaje = np.zeros((TALLA_JUGADOR, TALLA_JUGADOR, 3), dtype=np.uint8)


    mov = mover(jugador, clave, [CASINO_MAQUINA], [CASINO_SALIDA])
    x, y = mov["x"], mov["y"]
    p.x = x
    p.y = y
    p.save()

    redirigir = None
    if mov["evento"] == "puerta":
        inventario.aposto_en_visita = False
        inventario.save()
        p.x, p.y = inventario.lab_x, inventario.lab_y
        p.save()
        redirigir = reverse("tablero")

    cerca = junto_a(jugador, CASINO_MAQUINA)


    img = np.full((H, W, 3), (32, 78, 36), dtype=np.uint8)


    for gx in range(0, W, 50):
        cv2.line(img, (gx, 0), (gx, H), (42, 92, 46), 1)
    for gy in range(0, H, 50):
        cv2.line(img, (0, gy), (W, gy), (42, 92, 46), 1)


    cv2.rectangle(img, (445, 295), (555, H - 34), (25, 25, 130), -1)
    cv2.rectangle(img, (445, 295), (555, H - 34), (0, 215, 255), 2)


    for cx, cy in [(140, 140), (860, 140), (140, 360), (860, 360)]:
        cv2.circle(img, (cx, cy), 45, (20, 60, 25), -1)
        cv2.circle(img, (cx, cy), 45, (0, 215, 255), 2)
        cv2.circle(img, (cx - 12, cy), 8, (0, 0, 200), -1)
        cv2.circle(img, (cx + 12, cy), 8, (200, 150, 0), -1)


    cv2.rectangle(img, (370, 18), (630, 62), (20, 20, 20), -1)
    cv2.rectangle(img, (370, 18), (630, 62), (0, 215, 255), 2)
    cv2.putText(img, "CASINO", (435, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 215, 255), 2)


    cv2.rectangle(img, (0, 0), (W - 1, H - 1), (0, 215, 255), 4)


    m = CASINO_MAQUINA
    if inventario.aposto_en_visita:

        cv2.rectangle(img, (m.x, m.y), (m.x + m.ancho - 1, m.y + m.alto - 1), (80, 80, 80), -1)
        cv2.rectangle(img, (m.x, m.y), (m.x + m.ancho - 1, m.y + m.alto - 1), (150, 150, 150), 2)
        cv2.putText(img, "USADA", (m.x + 15, m.y + 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (220, 220, 220), 2)
    else:

        cv2.rectangle(img, (m.x, m.y), (m.x + m.ancho - 1, m.y + m.alto - 1), (30, 30, 180), -1)
        cv2.rectangle(img, (m.x, m.y), (m.x + m.ancho - 1, m.y + m.alto - 1), (0, 215, 255), 3)

        cv2.rectangle(img, (m.x + 10, m.y + 18), (m.x + m.ancho - 10, m.y + 62), (255, 255, 255), -1)
        cv2.rectangle(img, (m.x + 10, m.y + 18), (m.x + m.ancho - 10, m.y + 62), (0, 215, 255), 2)
        cv2.putText(img, f"{COSTO}$", (m.x + 28, m.y + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (20, 20, 180), 2)

        cv2.line(img, (m.x + m.ancho, m.y + 60), (m.x + m.ancho + 14, m.y + 30), (200, 200, 200), 3)
        cv2.circle(img, (m.x + m.ancho + 14, m.y + 26), 6, (0, 0, 255), -1)
        cv2.putText(img, "APUESTA", (m.x + 8, m.y + m.alto - 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


    s = CASINO_SALIDA
    cv2.rectangle(img, (s.x, s.y), (s.x + s.ancho - 1, s.y + s.alto - 1), (19, 69, 139), -1)
    cv2.rectangle(img, (s.x, s.y), (s.x + s.ancho - 1, s.y + s.alto - 1), (0, 215, 255), 3 if inventario.aposto_en_visita else 2)
    cv2.putText(img, "SALIDA", (s.x + 5, s.y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    if inventario.aposto_en_visita:
        cv2.putText(img, "Apuesta realizada - Dirigete a la SALIDA", (245, 98),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 215, 255), 2)
    elif cerca:
        if tiene_poder(inventario):
            cv2.putText(img, "Ya tienes un poder activo", (340, 98),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (200, 200, 255), 2)
        else:
            cv2.putText(img, f"Pulsa E para apostar ({COSTO} fichas)", (290, 98),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)


    h_pers, w_pers = personaje.shape[:2]
    img[y:y+h_pers, x:x+w_pers] = personaje

    ok, buffer = cv2.imencode(".jpg", img)
    respuesta = HttpResponse(buffer.tobytes(), content_type="image/jpeg")
    respuesta["X-Estado"] = json.dumps(estado_inventario(inventario))
    if redirigir:
        respuesta["X-Redirigir"] = redirigir
    return respuesta


@require_POST
def apostar(request):
    ps = PersonajeSeleccionado.objects.first()
    if not ps or not ps.seleccionado:
        return JsonResponse({"error": "No hay personaje seleccionado"}, status=400)

    p = ps.seleccionado
    inventario, _ = Inventario.objects.get_or_create(personaje=p)
    if inventario.aposto_en_visita:
        return JsonResponse({"error": "Ya apostaste en esta visita. Sal por la puerta SALIDA."}, status=400)
    if not junto_a(Jugador(p), CASINO_MAQUINA):
        return JsonResponse({"error": "Acércate a la máquina para apostar"}, status=400)

    try:
        premio, mensaje = tirar_apuesta(inventario)
    except (SinFichas, YaTienePoder) as error:
        return JsonResponse({"error": str(error)}, status=400)

    inventario.aposto_en_visita = True
    inventario.save()
    return JsonResponse({"premio": premio, **estado_inventario(inventario, mensaje=mensaje)})
