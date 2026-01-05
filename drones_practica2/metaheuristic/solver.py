import math
import random
from typing import Dict, Any, List, Tuple

from comun.instancia import Instancia
from comun.metricas import evaluar_ruta, peso_arista

# Utilidades básicas

def _solo_entregas(ruta: List[str]) -> List[str]:
    """Extrae solo las entregas (D*) de una ruta completa."""
    return [x for x in ruta if x.startswith("D")]


def _reconstruir_con_hub(inst: Instancia, entregas: List[str]) -> List[str]:
    """Reconstruye la ruta cerrando ciclo con el hub."""
    hub = inst.obtener_hub()
    return [hub] + entregas + [hub]


def _ruta_factible(inst: Instancia, ruta: List[str]) -> bool:
    """Comprueba que todas las aristas de la ruta sean válidas."""
    for i in range(len(ruta) - 1):
        if peso_arista(inst, ruta[i], ruta[i + 1]) is None:
            return False
    return True

# Pareto (multiobjetivo)

def _dominada(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    
    A = (a["distancia_total"], a["riesgo_total"], a["recargas"])
    B = (b["distancia_total"], b["riesgo_total"], b["recargas"])

    no_peor = (B[0] <= A[0] and B[1] <= A[1] and B[2] <= A[2])
    mejor_en_algo = (B[0] < A[0] or B[1] < A[1] or B[2] < A[2])
    return no_peor and mejor_en_algo


def _insertar_pareto(pareto: List[Dict[str, Any]], sol: Dict[str, Any]) -> List[Dict[str, Any]]:
   
    firma = "->".join(sol["ruta"])

    # 1) evitar duplicados por ruta exacta
    for p in pareto:
        if p.get("firma") == firma:
            return pareto

    # 2) si la nueva está dominada por alguna existente, descartamos
    for p in pareto:
        if _dominada(sol, p):
            return pareto

    # 3) si la nueva domina a otras, las eliminamos
    nueva = []
    for p in pareto:
        if not _dominada(p, sol):
            nueva.append(p)

    sol2 = dict(sol)
    sol2["firma"] = firma
    nueva.append(sol2)
    return nueva

# Generación de vecinos

def _swap(entregas: List[str], rng: random.Random) -> List[str]:
    a = entregas[:]
    i = rng.randrange(len(a))
    j = rng.randrange(len(a))
    while j == i:
        j = rng.randrange(len(a))
    a[i], a[j] = a[j], a[i]
    return a


def _two_opt(entregas: List[str], rng: random.Random) -> List[str]:
    
    a = entregas[:]
    i = rng.randrange(len(a))
    j = rng.randrange(len(a))
    if i > j:
        i, j = j, i
    if j - i < 2:
        return a
    a[i:j] = reversed(a[i:j])
    return a

# Simulated Annealing

def simulated_annealing(
    inst: Instancia,
    ruta_inicial: List[str],
    seed: int = 0,
    iters: int = 2000,
    t0: float = 1.0,
    alpha: float = 0.995,
) -> Tuple[List[str], List[Dict[str, Any]]]:
    
    rng = random.Random(seed)

    actual = _solo_entregas(ruta_inicial)
    mejor = actual[:]

    ruta_actual = _reconstruir_con_hub(inst, actual)
    if not _ruta_factible(inst, ruta_actual):
        raise RuntimeError("La ruta inicial no es factible para SA.")

    m_actual = evaluar_ruta(inst, ruta_actual)
    m_mejor = dict(m_actual)

    pareto: List[Dict[str, Any]] = []
    pareto = _insertar_pareto(pareto, {"ruta": ruta_actual, **m_actual})

    lam = 0.2  # peso del riesgo (simple)
    def energia(m: Dict[str, Any]) -> float:
        return float(m["distancia_total"]) + lam * float(m["riesgo_total"])

    E_actual = energia(m_actual)
    T = t0

    for _ in range(iters):
        # 50% swap, 50% 2-opt
        if rng.random() < 0.5:
            candidato = _swap(actual, rng)
        else:
            candidato = _two_opt(actual, rng)

        ruta_cand = _reconstruir_con_hub(inst, candidato)

        # si no es factible, descartamos
        if not _ruta_factible(inst, ruta_cand):
            T *= alpha
            continue

        m_cand = evaluar_ruta(inst, ruta_cand)
        E_cand = energia(m_cand)

        # aceptación
        if E_cand <= E_actual:
            actual = candidato
            m_actual = m_cand
            E_actual = E_cand
        else:
            p = math.exp(-(E_cand - E_actual) / max(T, 1e-9))
            if rng.random() < p:
                actual = candidato
                m_actual = m_cand
                E_actual = E_cand

        # mejor por energía
        if E_actual < energia(m_mejor):
            mejor = actual[:]
            m_mejor = dict(m_actual)

        # actualizar Pareto (sin duplicados)
        pareto = _insertar_pareto(pareto, {"ruta": ruta_cand, **m_cand})

        T *= alpha

    ruta_mejor = _reconstruir_con_hub(inst, mejor)
    return ruta_mejor, pareto
