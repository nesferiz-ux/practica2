import json
from dataclasses import dataclass
from typing import Dict, List, Tuple

# Tipos para no liarme:
Punto = Tuple[float, float]
Poligono = List[Punto]

@dataclass
class Nodo:
    id: str
    tipo: str   # "hub", "delivery", "station"
    x: float
    y: float

    def coord(self) -> Punto:
        return (self.x, self.y)

@dataclass
class Instancia:
    # info general
    nombre: str
    seed: int

    # bateria
    bateria_capacidad: float
    bateria_min_reserva: float
    consumo_por_unidad: float
    penalizacion_recarga: int

    # riesgo
    riesgo_base: float
    riesgo_peso_cerca: float
    riesgo_radio_cerca: float

    # grafo
    tipo_grafo: str
    max_longitud_arista: float

    # datos del mapa
    nodos: Dict[str, Nodo]
    no_fly_zones: List[Poligono]

    @staticmethod
    def cargar(ruta_json: str) -> "Instancia":
        # leo el json y lo convierto en algo cómodo para usar en los algoritmos
        with open(ruta_json, "r", encoding="utf-8") as f:
            data = json.load(f)

        # nodos a diccionario por id para verlo rapido
        nodos: Dict[str, Nodo] = {}
        for n in data["nodes"]:
            nodo = Nodo(
                id=n["id"],
                tipo=n["type"],
                x=float(n["x"]),
                y=float(n["y"])
            )
            nodos[nodo.id] = nodo

        # polígonos no-fly: lista de polígonos (y cada polígono lista de puntos)
        no_fly: List[Poligono] = []
        for poly in data.get("no_fly_zones", []):
            puntos: Poligono = []
            for p in poly:
                puntos.append((float(p[0]), float(p[1])))
            no_fly.append(puntos)

        bat = data["battery"]
        risk = data["risk_model"]
        g = data["graph_model"]

        return Instancia(
            nombre=data["name"],
            seed=int(data.get("seed", 0)),

            bateria_capacidad=float(bat["capacity"]),
            bateria_min_reserva=float(bat["min_reserve"]),
            consumo_por_unidad=float(bat["consumption_per_unit"]),
            penalizacion_recarga=int(bat["recharge_time_penalty"]),

            riesgo_base=float(risk["base"]),
            riesgo_peso_cerca=float(risk["near_nofly_weight"]),
            riesgo_radio_cerca=float(risk["near_nofly_radius"]),

            tipo_grafo=str(g["type"]),
            max_longitud_arista=float(g["max_edge_length"]),

            nodos=nodos,
            no_fly_zones=no_fly
        )

    # helpers para no repetir cosas en los solvers

    def obtener_hub(self) -> str:
        for nid, n in self.nodos.items():
            if n.tipo == "hub":
                return nid
        raise ValueError("No encuentro un nodo con type='hub'")

    def obtener_entregas(self) -> List[str]:
        return [nid for nid, n in self.nodos.items() if n.tipo == "delivery"]

    def obtener_estaciones(self) -> List[str]:
        return [nid for nid, n in self.nodos.items() if n.tipo == "station"]

    def coord(self, nid: str) -> Punto:
        return self.nodos[nid].coord()
