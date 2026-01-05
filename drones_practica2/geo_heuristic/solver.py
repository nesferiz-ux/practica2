from collections import deque
from typing import Dict, List, Optional, Tuple

from comun.instancia import Instancia
from comun.metricas import peso_arista, Peso


def _sumar_pesos(a: Peso, b: Peso) -> Peso:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _camino_por_estaciones(inst: Instancia, start: str, goal: str, max_saltos: int = 6) -> Optional[Tuple[List[str], Peso]]:
    
    # nodos permitidos como "puentes"
    puentes = [inst.obtener_hub()] + inst.obtener_estaciones()

    # BFS clásico: guardo previo y también el peso acumulado
    q = deque([start])
    prev: Dict[str, Optional[str]] = {start: None}
    dist_saltos: Dict[str, int] = {start: 0}

    # para reconstrucción de peso, guardo el peso de la arista usada para llegar
    prev_w: Dict[str, Optional[Peso]] = {start: None}

    while q:
        u = q.popleft()
        pasos = dist_saltos[u]
        if pasos >= max_saltos:
            continue

        for v in puentes + [goal]:
            if v == u:
                continue
            if v in prev:
                continue

            w = peso_arista(inst, u, v)
            if w is None:
                continue

            prev[v] = u
            prev_w[v] = w
            dist_saltos[v] = pasos + 1

            if v == goal:
                # reconstruyo camino y peso
                camino = []
                peso_total: Peso = (0.0, 0.0, 0.0)
                cur = goal
                while cur != start:
                    camino.append(cur)
                    peso_total = _sumar_pesos(prev_w[cur], peso_total)  # type: ignore
                    cur = prev[cur]  # type: ignore
                camino.reverse()
                return camino, peso_total

            q.append(v)

    return None


def _conectar(inst: Instancia, u: str, v: str) -> Optional[Tuple[List[str], Peso]]:
    """
    Intenta conectar u -> v:
      - directo si se puede
      - si no, busca camino por estaciones/hub (BFS) con varios saltos
    Devuelve:
      - lista de nodos a insertar (sin incluir u, incluye v)
      - peso total
    """
    w = peso_arista(inst, u, v)
    if w is not None:
        return [v], w

    # intento por estaciones con BFS
    return _camino_por_estaciones(inst, u, v, max_saltos=6)


def _coste_insercion(inst: Instancia, ruta: List[str], i: int, nuevo: str) -> Optional[Tuple[float, List[str]]]:
    """
    Inserta 'nuevo' entre ruta[i] y ruta[i+1].
    Devuelve (coste_extra_en_distancia, secuencia_a_insertar) o None si no se puede.

    Nota: uso distancia como criterio principal para esta heurística.
    """
    u = ruta[i]
    v = ruta[i + 1]

    # coste actual u->v (en distancia)
    dist_actual = 0.0
    if u != v:
        w_uv = peso_arista(inst, u, v)
        if w_uv is None:
            return None
        dist_actual = w_uv[0]

    # tramo u -> nuevo
    t1 = _conectar(inst, u, nuevo)
    if t1 is None:
        return None
    seq1, w1 = t1  # seq1 termina en 'nuevo'

    # tramo nuevo -> v
    t2 = _conectar(inst, nuevo, v)
    if t2 is None:
        return None
    seq2, w2 = t2  # seq2 termina en 'v'

    secuencia = seq1 + seq2  # lo que metemos entre u y v
    dist_nueva = w1[0] + w2[0]
    extra = dist_nueva - dist_actual

    return extra, secuencia


def construir_ruta(inst: Instancia) -> List[str]:
    """
    Heurística geométrica por inserción (robusta):
    - Empiezo con ciclo H -> H
    - Inserto entregas una a una en el hueco más barato
    - Para conectar tramos uso BFS por estaciones/hub si hace falta

    Devuelve ruta cerrada (empieza y acaba en H).
    """
    hub = inst.obtener_hub()
    entregas = inst.obtener_entregas()

    # ciclo inicial
    ruta = [hub, hub]

    for d in entregas:
        mejor_i = None
        mejor_extra = None
        mejor_seq = None

        for i in range(len(ruta) - 1):
            res = _coste_insercion(inst, ruta, i, d)
            if res is None:
                continue
            extra, seq = res
            if mejor_i is None or extra < mejor_extra:
                mejor_i = i
                mejor_extra = extra
                mejor_seq = seq

        if mejor_i is None:
            raise RuntimeError(f"No puedo insertar la entrega {d} en la ruta (no hay conexión ni con estaciones).")

        ruta = ruta[:mejor_i + 1] + mejor_seq + ruta[mejor_i + 2:]

    # asegurar cierre
    if ruta[0] != hub:
        ruta = [hub] + ruta
    if ruta[-1] != hub:
        ruta.append(hub)

    return ruta
