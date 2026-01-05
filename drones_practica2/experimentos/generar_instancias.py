import os
import sys

# para poder importar "comun" aunque ejecute este archivo desde /experimentos
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import json
import random
from collections import deque
from typing import List, Tuple, Dict, Any

from comun.geometria import arista_permitida

Point = Tuple[float, float]


def crear_rectangulo(cx: float, cy: float, w: float, h: float) -> List[List[float]]:
    x1, x2 = cx - w / 2, cx + w / 2
    y1, y2 = cy - h / 2, cy + h / 2
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def generar_nodos(rng: random.Random, num_entregas: int, num_estaciones: int) -> List[Dict[str, Any]]:
    #nodos en zona central
    xmin, xmax, ymin, ymax = (-10.0, 10.0, -10.0, 10.0)

    nodos = [{"id": "H", "type": "hub", "x": 0.0, "y": 0.0}]

    for i in range(1, num_entregas + 1):
        nodos.append({
            "id": f"D{i}",
            "type": "delivery",
            "x": round(rng.uniform(xmin, xmax), 2),
            "y": round(rng.uniform(ymin, ymax), 2)
        })

    for i in range(1, num_estaciones + 1):
        nodos.append({
            "id": f"S{i}",
            "type": "station",
            "x": round(rng.uniform(xmin, xmax), 2),
            "y": round(rng.uniform(ymin, ymax), 2)
        })

    return nodos


def generar_no_fly(rng: random.Random, k: int) -> List[List[List[float]]]:
    # zonas no-fly en borde para que haya restricciones pero sin bloquear todo
    posibles_centros = [
        (-18, -18), (-18, 18), (18, -18), (18, 18),
        (-18, 0), (18, 0), (0, -18), (0, 18)
    ]
    rng.shuffle(posibles_centros)

    zonas = []
    for i in range(k):
        cx, cy = posibles_centros[i % len(posibles_centros)]
        cx += rng.uniform(-1.5, 1.5)
        cy += rng.uniform(-1.5, 1.5)

        w = rng.uniform(4, 7)
        h = rng.uniform(4, 7)

        zonas.append(crear_rectangulo(cx, cy, w, h))

    return zonas


def _coord(n: Dict[str, Any]) -> Point:
    return float(n["x"]), float(n["y"])


def _bfs_desde_hub(coords: Dict[str, Point], zonas: List[List[List[float]]]) -> set:
    visitados = {"H"}
    q = deque(["H"])
    ids = list(coords.keys())

    while q:
        u = q.popleft()
        for v in ids:
            if v == u or v in visitados:
                continue
            if arista_permitida(coords[u], coords[v], zonas):
                visitados.add(v)
                q.append(v)

    return visitados


def instancia_valida(data: Dict[str, Any], grado_min: int = 3) -> bool:
    
    nodos = data["nodes"]
    zonas = data.get("no_fly_zones", [])

    coords = {n["id"]: _coord(n) for n in nodos}
    entregas = [n["id"] for n in nodos if n["type"] == "delivery"]
    ids = list(coords.keys())

    # (1) conectividad desde el hub
    alcanzables = _bfs_desde_hub(coords, zonas)
    if not all(d in alcanzables for d in entregas):
        return False

    # (2) grado mínimo por entrega
    for d in entregas:
        conexiones = 0
        for v in ids:
            if v == d:
                continue
            if arista_permitida(coords[d], coords[v], zonas):
                conexiones += 1
            if conexiones >= grado_min:
                break
        if conexiones < grado_min:
            return False

    return True

def construir_instancia(nombre: str, seed: int, n_entregas: int, n_estaciones: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    return {
        "name": nombre,
        "seed": seed,

        "battery": {
            "capacity": 100.0,
            "min_reserve": 10.0,
            "consumption_per_unit": 1.0,
            "recharge_time_penalty": 1
        },

        "risk_model": {
            "base": 0.0,
            "near_nofly_weight": 1.5,
            "near_nofly_radius": 8.0
        },

        "graph_model": {
            "type": "complete_directed",
            "max_edge_length": 999999
        },

        "nodes": generar_nodos(rng, n_entregas, n_estaciones),
        "no_fly_zones": generar_no_fly(rng, 3)  # mínimo 3
    }


def construir_instancia_filtrada(nombre: str, seed_base: int, n_entregas: int, n_estaciones: int) -> Dict[str, Any]:
    # intento con seeds distintas hasta que pase el filtro
    for i in range(500):
        seed = seed_base + i
        data = construir_instancia(nombre, seed, n_entregas, n_estaciones)
        if instancia_valida(data, grado_min=3):
            data["seed"] = seed
            return data

    raise RuntimeError(f"No se pudo generar una instancia válida para {nombre} tras muchos intentos.")


def guardar_instancia(data: Dict[str, Any], ruta: str) -> None:
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"[OK] {os.path.basename(ruta)} (seed={data['seed']})")


def main():
    out_dir = os.path.join(ROOT, "instancias")
    num_estaciones = 8

    specs = [
        ("inst10", 10, 10),
        ("inst15", 15, 15),
        ("inst20", 20, 20),
        ("inst25", 25, 25),
    ]

    for nombre, seed, n in specs:
        data = construir_instancia_filtrada(nombre, seed, n, num_estaciones)
        guardar_instancia(data, os.path.join(out_dir, f"{nombre}.json"))


if __name__ == "__main__":
    main()
