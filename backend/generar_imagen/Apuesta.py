\
\
\
\
\
\
\
\
\

import random

COSTO = 10
FICHAS_INICIALES = 0
PREMIO_META = 30

PUERTAS_JACKPOT = 1
PASOS_VELOCES = 15

TABLA = (
    ((1,), "jackpot"),
    ((2, 3), "velocidad"),
    ((4, 5, 6), "pared"),
    ((7, 8), "reembolso"),
    ((9, 10), "nada"),
)


class SinFichas(Exception):
    pass


class YaTienePoder(Exception):
    pass


def tiene_poder(inventario):

    return (
        inventario.paredes_rompibles > 0
        or inventario.puerta_magica > 0
        or inventario.pasos_veloces > 0
    )


def tirar(dado=None):

    if dado is None:
        dado = random.randint(1, 10)
    for caras, clave in TABLA:
        if dado in caras:
            return clave
    raise ValueError(f"dado fuera de rango: {dado}")


def aplicar(inventario, clave):

    if clave == "jackpot":
        inventario.puerta_magica = PUERTAS_JACKPOT
        return "¡PREMIO MÁXIMO! Ganaste 1 Puerta mágica (tecla M o botón)."
    if clave == "velocidad":
        inventario.pasos_veloces = PASOS_VELOCES
        return f"¡Velocidad! Avanzas el doble durante {PASOS_VELOCES} pasos."
    if clave == "pared":
        inventario.paredes_rompibles = 1
        return "Ganaste 1 carga para romper una pared."
    if clave == "reembolso":
        inventario.fichas += COSTO
        return "Empate: te devolvemos la apuesta."
    return "Sin premio esta vez."


def apostar(inventario, dado=None):

    if tiene_poder(inventario):
        raise YaTienePoder("Ya tienes un objeto/poder activo. Úsalo antes de apostar por otro.")
    if inventario.fichas < COSTO:
        raise SinFichas(f"Necesitas {COSTO} fichas para apostar (junta puntitos en el laberinto)")
    inventario.fichas -= COSTO
    clave = tirar(dado)
    return clave, aplicar(inventario, clave)
