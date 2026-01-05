import math
from typing import List, Tuple

Punto = Tuple[float, float]
Poligono = List[Punto]

def _orient(a: Punto, b: Punto, c: Punto) -> float:
   
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def _en_segmento(a: Punto, b: Punto, p: Punto) -> bool:
    
    return (min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and
            min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))

def segmentos_intersectan(p1: Punto, p2: Punto, q1: Punto, q2: Punto) -> bool:
    
    o1 = _orient(p1, p2, q1)
    o2 = _orient(p1, p2, q2)
    o3 = _orient(q1, q2, p1)
    o4 = _orient(q1, q2, p2)

    # caso general
    if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0):
        return True

    # casos colineales (tocan en borde)
    if o1 == 0 and _en_segmento(p1, p2, q1):
        return True
    if o2 == 0 and _en_segmento(p1, p2, q2):
        return True
    if o3 == 0 and _en_segmento(q1, q2, p1):
        return True
    if o4 == 0 and _en_segmento(q1, q2, p2):
        return True

    return False

def punto_en_poligono(p: Punto, poly: Poligono) -> bool:
   
    x, y = p
    dentro = False
    n = len(poly)

    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]

        # si está justo en el borde
        if _orient(a, b, p) == 0 and _en_segmento(a, b, p):
            return True

        # comprobar cruce del rayo horizontal
        ax, ay = a
        bx, by = b
        cond = (ay > y) != (by > y)
        if cond:
            x_int = ax + (y - ay) * (bx - ax) / (by - ay)
            if x_int > x:
                dentro = not dentro

    return dentro

def segmento_intersecta_poligono(a: Punto, b: Punto, poly: Poligono) -> bool:
   
    # si un extremo se cae dentro, lo consideramos inválido (entra en la zona no-fly)
    if punto_en_poligono(a, poly) or punto_en_poligono(b, poly):
        return True

    n = len(poly)
    for i in range(n):
        c = poly[i]
        d = poly[(i + 1) % n]
        if segmentos_intersectan(a, b, c, d):
            return True

    return False

def arista_permitida(a: Punto, b: Punto, zonas_no_fly: List[Poligono]) -> bool:
    
    for poly in zonas_no_fly:
        if segmento_intersecta_poligono(a, b, poly):
            return False
    return True

def distancia_punto_segmento(p: Punto, a: Punto, b: Punto) -> float:
    
    px, py = p
    ax, ay = a
    bx, by = b

    abx = bx - ax
    aby = by - ay
    apx = px - ax
    apy = py - ay

    ab2 = abx * abx + aby * aby
    if ab2 == 0:
        # a y b son el mismo punto
        return math.hypot(px - ax, py - ay)

    t = (apx * abx + apy * aby) / ab2
    t = max(0.0, min(1.0, t))

    projx = ax + t * abx
    projy = ay + t * aby

    return math.hypot(px - projx, py - projy)
