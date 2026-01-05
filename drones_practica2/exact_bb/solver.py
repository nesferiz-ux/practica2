import time
from typing import Dict, Any, List, Optional, Tuple

from comun.instancia import Instancia
from comun.metricas import peso_arista, evaluar_ruta


def _dominada(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    
    A = (a["distancia_total"], a["riesgo_total"], a["recargas"])
    B = (b["distancia_total"], b["riesgo_total"], b["recargas"])
    no_peor = (B[0] <= A[0] and B[1] <= A[1] and B[2] <= A[2])
    mejor_en_algo = (B[0] < A[0] or B[1] < A[1] or B[2] < A[2])
    return no_peor and mejor_en_algo


def _insertar_pareto(pareto: List[Dict[str, Any]], sol: Dict[str, Any]) -> List[Dict[str, Any]]:
   
    firma = "->".join(sol["ruta"])
    for p in pareto:
        if p.get("firma") == firma:
            return pareto

    for p in pareto:
        if _dominada(sol, p):
            return pareto

    nueva = []
    for p in pareto:
        if not _dominada(p, sol):
            nueva.append(p)

    s2 = dict(sol)
    s2["firma"] = firma
    nueva.append(s2)
    return nueva


def _precalcular_min_out(inst: Instancia, nodos: List[str]) -> Dict[str, float]:
    
    
    INF = 1e18
    min_out = {u: INF for u in nodos}

    for u in nodos:
        best = INF
        for v in nodos:
            if v == u:
                continue
            w = peso_arista(inst, u, v)
            if w is None:
                continue
            best = min(best, w[0])  # distancia
        min_out[u] = best

    return min_out


def _cota_inferior_dist(
    min_out: Dict[str, float],
    ruta_parcial: List[str],
    restantes: List[str]
) -> float:
    
    INF = 1e18

    lb = 0.0
    ultimo = ruta_parcial[-1]

    # el último aún no ha "salido" hacia el siguiente
    if min_out.get(ultimo, INF) >= INF:
        return INF
    lb += min_out[ultimo]

    # cada nodo restante tendrá que salir al menos una vez
    for u in restantes:
        if min_out.get(u, INF) >= INF:
            return INF
        lb += min_out[u]

    return lb


def branch_and_bound_pareto(
    inst: Instancia,
    timeout_s: float = 10.0,
    max_solutions: int = 2000
) -> Tuple[Optional[List[str]], List[Dict[str, Any]]]:
    
    start_time = time.perf_counter()

    hub = inst.obtener_hub()
    entregas = inst.obtener_entregas()

    # nodos del TSP: hub + entregas (sin estaciones)
    nodos = [hub] + entregas

    # precálculo para cotas
    min_out = _precalcular_min_out(inst, nodos)

    mejor_por_dist: Optional[List[str]] = None
    best_dist = 1e18

    pareto: List[Dict[str, Any]] = []

    # ruta parcial empieza en hub
    ruta = [hub]
    usados = {hub}

    def time_up() -> bool:
        return (time.perf_counter() - start_time) >= timeout_s

    def backtrack(dist_acum: float, riesgo_acum: float) -> None:
        nonlocal mejor_por_dist, best_dist, pareto

        if time_up():
            return
        if len(pareto) >= max_solutions:
            return

        # si ya visitamos todas las entregas, cierro ciclo volviendo al hub
        if len(ruta) == 1 + len(entregas):
            w = peso_arista(inst, ruta[-1], hub)
            if w is None:
                return

            ruta_cerrada = ruta + [hub]
            m = evaluar_ruta(inst, ruta_cerrada)

            # guardo pareto
            pareto = _insertar_pareto(pareto, {"ruta": ruta_cerrada, **m})

            # mejor por distancia (por si quieres "una" solución exacta)
            if m["distancia_total"] < best_dist:
                best_dist = m["distancia_total"]
                mejor_por_dist = ruta_cerrada[:]
            return

        # candidatos restantes (solo entregas)
        restantes = [d for d in entregas if d not in usados]

        # poda por cota inferior de distancia
        lb = _cota_inferior_dist(min_out, ruta, restantes)
        if lb >= 1e18:
            return
        if dist_acum + lb >= best_dist:
            return

        u = ruta[-1]

        # ordeno candidatos por distancia de arista (heurística para llegar antes a buenas rutas)
        candidatos = []
        for v in restantes:
            w = peso_arista(inst, u, v)
            if w is None:
                continue
            candidatos.append((w[0], w[1], v))  # (dist, riesgo, v)

        candidatos.sort(key=lambda x: x[0])  # primero los más cercanos

        for dist_uv, riesgo_uv, v in candidatos:
            if time_up():
                return

            ruta.append(v)
            usados.add(v)

            backtrack(dist_acum + dist_uv, riesgo_acum + riesgo_uv)

            usados.remove(v)
            ruta.pop()

    backtrack(0.0, 0.0)
    return mejor_por_dist, pareto
