import os
import sys
import csv
import time
import tracemalloc
from typing import Any, Dict, List, Tuple, Optional

# Asegurar raíz del proyecto en sys.path
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from comun.instancia import Instancia
from comun.metricas import evaluar_ruta
from geo_heuristic.solver import construir_ruta
from metaheuristic.solver import simulated_annealing
from exact_bb.solver import branch_and_bound_pareto


Point2D = Tuple[float, float]  # (distancia, riesgo)


# Pareto 2D

def _nondominated_2d(points: List[Point2D]) -> List[Point2D]:
    nd = []
    for p in points:
        dominated = False
        for q in points:
            if q == p:
                continue
            if (q[0] <= p[0] and q[1] <= p[1]) and (q[0] < p[0] or q[1] < p[1]):
                dominated = True
                break
        if not dominated:
            nd.append(p)
    nd.sort(key=lambda x: x[0])
    return nd


def hypervolume_2d_min(points: List[Point2D], ref: Point2D) -> float:
    if not points:
        return 0.0

    pts = _nondominated_2d(points)
    hv = 0.0
    prev_x = ref[0]

    for x, y in reversed(pts):
        width = prev_x - x
        height = ref[1] - y
        if width > 0 and height > 0:
            hv += width * height
        prev_x = x

    return hv


def diversity_2d(points: List[Point2D]) -> float:
    pts = _nondominated_2d(points)
    if len(pts) < 2:
        return 0.0

    import math
    s = 0.0
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        s += math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    return s / (len(pts) - 1)

# Medición tiempo y memoria

def medir(func, *args, **kwargs):
    tracemalloc.start()
    t0 = time.perf_counter()
    res = func(*args, **kwargs)
    t1 = time.perf_counter()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return res, (t1 - t0), peak


# Wrappers de algoritmos

def run_geo(inst: Instancia):
    ruta = construir_ruta(inst)
    m = evaluar_ruta(inst, ruta)
    return ruta, [{"ruta": ruta, **m}]


def run_sa(inst: Instancia, ruta_ini, iters, seed):
    return simulated_annealing(inst, ruta_ini, iters=iters, seed=seed)


def run_bb(inst: Instancia, timeout):
    return branch_and_bound_pareto(inst, timeout_s=timeout)


def pareto_points(pareto):
    pts = []
    for s in pareto:
        pts.append((float(s["distancia_total"]), float(s["riesgo_total"])))
    return _nondominated_2d(pts)


# Benchmark principal

def main():
    Ns = [10, 15, 20, 25]
    reps = 5

    sa_iters = {10: 2000, 15: 4000, 20: 6000, 25: 8000}
    bb_timeout = {10: 5.0, 15: 8.0, 20: 8.0, 25: 8.0}

    out_dir = os.path.join(ROOT, "resultados")
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "benchmark.csv")

    fieldnames = [
        "N", "rep", "algoritmo",
        "time_s", "mem_peak_kb",
        "pareto_size",
        "best_dist", "best_risk",
        "hypervolume", "diversity"
    ]

    rows = []

    for N in Ns:
        path = os.path.join(ROOT, "instancias", f"inst{N}.json")

        for rep in range(1, reps + 1):
            inst = Instancia.cargar(path)
            seed = inst.seed + rep * 100 + N

            # GEO
            (geo_res, t_geo, m_geo) = medir(run_geo, inst)
            ruta_geo, pareto_geo = geo_res

            # SA
            (sa_res, t_sa, m_sa) = medir(run_sa, inst, ruta_geo, sa_iters[N], seed)
            ruta_sa, pareto_sa = sa_res

            # BB
            (bb_res, t_bb, m_bb) = medir(run_bb, inst, bb_timeout[N])
            ruta_bb, pareto_bb = bb_res

            all_pts = pareto_points(pareto_geo) + pareto_points(pareto_sa) + pareto_points(pareto_bb)
            ref = (
                max(p[0] for p in all_pts) * 1.05,
                max(p[1] for p in all_pts) * 1.05
            )

            def add_row(name, t, mem, pareto):
                pts = pareto_points(pareto)
                rows.append({
                    "N": N,
                    "rep": rep,
                    "algoritmo": name,
                    "time_s": t,
                    "mem_peak_kb": mem / 1024,
                    "pareto_size": len(pts),
                    "best_dist": min(p[0] for p in pts) if pts else None,
                    "best_risk": min(p[1] for p in pts) if pts else None,
                    "hypervolume": hypervolume_2d_min(pts, ref),
                    "diversity": diversity_2d(pts)
                })

            add_row("geo_heuristic", t_geo, m_geo, pareto_geo)
            add_row("metaheuristic_sa", t_sa, m_sa, pareto_sa)
            add_row("exact_bb", t_bb, m_bb, pareto_bb)

            print(f"[OK] N={N} rep={rep}")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("\nCSV generado en:", out_csv)


if __name__ == "__main__":
    main()
