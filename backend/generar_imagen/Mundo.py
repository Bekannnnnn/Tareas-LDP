\
\
\
\
\

from collections import namedtuple

Rect = namedtuple("Rect", "x y ancho alto")

W = 1000
H = 500
CELDA = int(W / 30)
TALLA_JUGADOR = 20
DIRECCIONES = ("w", "a", "s", "d")


INICIO = (50, 50)
META = Rect(850, 250, 40, 40)
JUNTO_A_META = (809, 248)


CASINO_ENTRADA = (467, 400)
CASINO_MAQUINA = Rect(450, 180, 100, 120)
CASINO_SALIDA = Rect(467, H - CELDA, 66, CELDA)


def dentro_del_tablero(x, y):

    return x >= 0 and y >= 0 and x + TALLA_JUGADOR <= W and y + TALLA_JUGADOR <= H


def choques(jugador, x, y, rectangulos):

    return [
        r for r in rectangulos
        if jugador.hay_colision(x, y, TALLA_JUGADOR, TALLA_JUGADOR, r.x, r.y, r.ancho, r.alto)
    ]


def junto_a(jugador, rect, margen=CELDA):

    return jugador.hay_colision(
        jugador.x, jugador.y, TALLA_JUGADOR, TALLA_JUGADOR,
        rect.x - margen, rect.y - margen, rect.ancho + 2 * margen, rect.alto + 2 * margen,
    )


def puerta_magica(jugador):

    jugador.x, jugador.y = JUNTO_A_META
    return jugador.x, jugador.y


def mover(jugador, clave, paredes, puertas, meta=None, rompe=0, pasos=1):
\
\
\
\
\
\
\
\
\
\
\
\

    rotas = []
    usadas = 0
    evento = None
    puerta = None

    for _ in range(pasos):
        antes = (jugador.x, jugador.y)
        x, y = jugador.movimiento_personaje(clave)
        if (x, y) == antes:
            break

        tocadas = choques(jugador, x, y, puertas)
        if tocadas:
            jugador.x, jugador.y = antes
            evento, puerta = "puerta", tocadas[0]
            break

        if not dentro_del_tablero(x, y):
            jugador.x, jugador.y = antes
            break

        estorban = [w for w in choques(jugador, x, y, paredes) if w not in rotas]
        if estorban:
            if rompe > 0:
                rompe -= 1
                usadas += 1
                rotas.extend(estorban)
            else:
                jugador.x, jugador.y = antes
                break

        if meta is not None and jugador.hay_colision(
            x, y, TALLA_JUGADOR, TALLA_JUGADOR, meta.x, meta.y, meta.ancho, meta.alto
        ):
            evento = "meta"
            break

    return {
        "x": jugador.x,
        "y": jugador.y,
        "evento": evento,
        "puerta": puerta,
        "paredes_rotas": rotas,
        "cargas_usadas": usadas,
    }
