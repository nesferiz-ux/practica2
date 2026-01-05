import math
from typing import Optional, Tuple

from comun.instancia import Instancia, Punto
from comun.geometria import arista_permitida, distancia_punto_segmento


# Peso vectorial de una arista: (distancia, riesgo, consumo_bateria)
Peso = Tuple[float, float, float]


def distancia(a: Punto, b: Punto) -> float:
    # distancia euclídea normal
    return math.hypot(a[0] - b[0], a[1] - b[1])


def consumo_bateria(inst: Instancia, dist: float) -> float:
    # modelo simple: consumo proporcional a la distancia
    return dist * inst.consumo_por_unidad


def riesgo_arista(inst: Instancia, a: Punto, b: Punto) -> float:
    
    riesgo = inst.riesgo_base
    radio = inst.riesgo_radio_cerca
    peso = inst.riesgo_peso_cerca

    # Para cada polígono, miro la distancia de sus vértices al segmento a-b.
    # Si algún vértice está cerca, penalizo.
    for poly in inst.no_fly_zones:
        cerca = False
        for p in poly:
            d = distancia_punto_segmento(p, a, b)
            if d <= radio:
                cerca = True
                break

        if cerca:
            # penalización suave: cuanto más cerca, más riesgo
            # uso la distancia mínima encontrada para no liarme demasiado
            dmin = min(distancia_punto_segmento(p, a, b) for p in poly)
            factor = max(0.0, (radio - dmin) / radio)  # entre 0 y 1
            riesgo += peso * factor

    return riesgo


def peso_arista(inst: Instancia, u: str, v: str) -> Optional[Peso]:
    
    if u == v:
        return None

    a = inst.coord(u)
    b = inst.coord(v)

    # filtrar por geometría (no-fly)
    if not arista_permitida(a, b, inst.no_fly_zones):
        return None

    dist = distancia(a, b)
    if dist > inst.max_longitud_arista:
        return None

    cons = consumo_bateria(inst, dist)
    risk = riesgo_arista(inst, a, b)

    return (dist, risk, cons)

from typing import Dict, Any, List


def evaluar_ruta(inst: Instancia, ruta: List[str]) -> Dict[str, Any]:
    
    if len(ruta) < 2:
        raise ValueError("Ruta demasiado corta")

    dist_total = 0.0
    riesgo_total = 0.0
    consumo_total = 0.0

    # cuento recargas como nº de veces que entro en una estación
    # si repites estación varias veces, cuenta varias; es lo normal
    recargas = 0
    for nodo in ruta:
        if nodo.startswith("S"):
            recargas += 1

    for i in range(len(ruta) - 1):
        u = ruta[i]
        v = ruta[i + 1]

        w = peso_arista(inst, u, v)
        if w is None:
            raise RuntimeError(f"Arista inválida en la ruta: {u} -> {v}")

        dist_total += w[0]
        riesgo_total += w[1]
        consumo_total += w[2]

    return {
        "distancia_total": dist_total,
        "riesgo_total": riesgo_total,
        "consumo_total": consumo_total,
        "recargas": recargas,
        "longitud_ruta": len(ruta),
    }
