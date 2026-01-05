import random

from comun.instancia import Instancia
from comun.geometria import arista_permitida
from comun.metricas import peso_arista, evaluar_ruta

from geo_heuristic.solver import construir_ruta
from metaheuristic.solver import simulated_annealing
from exact_bb.solver import branch_and_bound_pareto

import geo_heuristic.solver as gs


def main():
    # Cargar instancia
    ruta_json = "instancias/inst10.json"
    inst = Instancia.cargar(ruta_json)

    print("Solver geométrico cargado desde:", gs.__file__)
    print("Nombre:", inst.nombre)
    print("Seed usada:", inst.seed)
    print("Hub:", inst.obtener_hub())
    print("Entregas:", len(inst.obtener_entregas()))
    print("Estaciones:", len(inst.obtener_estaciones()))
    print("No-fly zones:", len(inst.no_fly_zones))
    print()
    # Pruebas de geometría
    ids = list(inst.nodos.keys())
    rng = random.Random(inst.seed)

    print("Probando 5 aristas aleatorias (permitida = no cruza no-fly):")
    for i in range(5):
        u = rng.choice(ids)
        v = rng.choice(ids)
        while v == u:
            v = rng.choice(ids)

        ok = arista_permitida(inst.coord(u), inst.coord(v), inst.no_fly_zones)
        print(f"  {i+1}) {u} -> {v}: {'PERMITIDA' if ok else 'NO PERMITIDA'}")

    print()

    # Prueba de pesos
    hub = inst.obtener_hub()
    entregas = inst.obtener_entregas()

    if len(entregas) >= 2:
        d1, d2 = entregas[0], entregas[1]
        print("Peso H->D1:", peso_arista(inst, hub, d1))
        print("Peso D1->D2:", peso_arista(inst, d1, d2))

        print("\nConexiones válidas desde D2 a estaciones:")
        ok_alguna = False
        for s in inst.obtener_estaciones():
            if peso_arista(inst, d2, s) is not None:
                print("  D2 ->", s, "OK")
                ok_alguna = True
        if not ok_alguna:
            print("  (ninguna)")

    print()

    # Algoritmos
    
    try:
        # 1) Heurística geométrica
    
        ruta_geo = construir_ruta(inst)
        print("Ruta geométrica:")
        print(" -> ".join(ruta_geo))
        print("Longitud ruta:", len(ruta_geo))

        m_geo = evaluar_ruta(inst, ruta_geo)
        print("\nMétricas ruta geométrica:")
        print(m_geo)

        # 2) Metaheurística (SA)
        ruta_sa, pareto_sa = simulated_annealing(
            inst,
            ruta_inicial=ruta_geo,
            seed=inst.seed,
            iters=2000,
            t0=1.0,
            alpha=0.995
        )

        m_sa = evaluar_ruta(inst, ruta_sa)
        print("\nRuta SA (mejor por energía):")
        print(" -> ".join(ruta_sa))
        print("Métricas SA:")
        print(m_sa)

        print("\nTamaño Pareto aproximado (SA):", len(pareto_sa))

        if pareto_sa:
            mejor_dist = min(pareto_sa, key=lambda s: s["distancia_total"])
            mejor_riesgo = min(pareto_sa, key=lambda s: s["riesgo_total"])

            print("\nMejor en Pareto (mínima distancia):")
            print("dist =", mejor_dist["distancia_total"],
                  "riesgo =", mejor_dist["riesgo_total"],
                  "recargas =", mejor_dist["recargas"])
            print("ruta =", " -> ".join(mejor_dist["ruta"]))

            print("\nMejor en Pareto (mínimo riesgo):")
            print("dist =", mejor_riesgo["distancia_total"],
                  "riesgo =", mejor_riesgo["riesgo_total"],
                  "recargas =", mejor_riesgo["recargas"])
            print("ruta =", " -> ".join(mejor_riesgo["ruta"]))

            top5 = sorted(pareto_sa, key=lambda s: s["distancia_total"])[:5]
            print("\nTop 5 Pareto por distancia:")
            for i, s in enumerate(top5, 1):
                print(i, "dist =", s["distancia_total"],
                      "riesgo =", s["riesgo_total"],
                      "recargas =", s["recargas"])

        # 3) Branch & Bound
        print("\n--- Branch & Bound (timeout 5s) ---")
        ruta_bb, pareto_bb = branch_and_bound_pareto(inst, timeout_s=5.0)

        print("Pareto B&B:", len(pareto_bb))

        if ruta_bb is not None:
            print("Mejor ruta B&B por distancia:")
            print(" -> ".join(ruta_bb))
            print("Métricas B&B:", evaluar_ruta(inst, ruta_bb))
        else:
            print("No encontró ruta completa en el tiempo dado (esperable).")

    except Exception as e:
        print("ERROR ejecutando algoritmos:", e)


if __name__ == "__main__":
    main()
