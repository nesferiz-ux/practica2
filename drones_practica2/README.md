# Planificación multiobjetivo de rutas de drones en entornos urbanos

Este repositorio contiene la implementación de la práctica de la asignatura Diseño Avanzado de Algoritmos. El objetivo del trabajo es estudiar y comparar distintos enfoques algorítmicos para la planificación de rutas de drones en un entorno urbano, teniendo en cuenta múltiples objetivos y restricciones geométricas.

El problema se modela como un grafo dirigido en el que los nodos representan un hub central, puntos de entrega y estaciones de recarga. Las aristas del grafo tienen pesos vectoriales que incluyen la distancia recorrida, el riesgo asociado al vuelo y el consumo de batería. Además, existen zonas restringidas (no-fly zones) representadas mediante polígonos que no pueden ser atravesados por el dron.

El objetivo es calcular un circuito que comienza y termina en el hub, visita todos los destinos exactamente una vez, evita las zonas restringidas y optimiza simultáneamente la distancia total, el riesgo acumulado y el número de recargas.

Para resolver el problema se han implementado y comparado tres enfoques distintos. El primero es un algoritmo exacto de Branch & Bound, que explora de forma sistemática el espacio de soluciones y utiliza podas basadas en cotas inferiores, ejecutándose con un límite de tiempo debido a su complejidad exponencial. El segundo enfoque es una heurística geométrica que construye rápidamente una ruta factible evitando intersecciones con zonas no-fly y que escala bien para instancias grandes. El tercer enfoque es una metaheurística basada en Simulated Annealing, que parte de la solución geométrica inicial y explora el espacio de soluciones mediante operadores de vecindad, manteniendo una aproximación de la frontera de Pareto.

La estructura del proyecto es modular y está organizada en carpetas separadas para cada enfoque algorítmico, así como para el código común, las instancias del problema y la experimentación. El proyecto tiene la siguiente estructura:

DRONES_PRACTICA2/
- comun/  
- geo_heuristic/  
- metaheuristic/  
- exact_bb/  
- instancias/  
- experimentos/  
- resultados/  
- run.py  
- README.md  

Las instancias del problema se encuentran en la carpeta `instancias/` y están definidas en formato JSON para tamaños N = 10, 15, 20 y 25 destinos.

El archivo `run.py` permite ejecutar una instancia individual del problema. Desde la raíz del proyecto se puede ejecutar con el comando:

python run.py

Este script carga por defecto una instancia pequeña y ejecuta los tres algoritmos, mostrando por pantalla las rutas obtenidas y sus métricas asociadas.

Para realizar la evaluación experimental completa se utiliza el script `experimentos/benchmark.py`, que ejecuta los tres algoritmos sobre las distintas instancias (N = 10, 15, 20 y 25), realizando cinco réplicas por tamaño. Durante la ejecución se miden el tiempo de ejecución, la memoria pico y la calidad de las soluciones, incluyendo la aproximación a la frontera de Pareto, el hipervolumen y la diversidad. El script se ejecuta con el comando:

python experimentos/benchmark.py

Como resultado se genera el archivo `resultados/benchmark.csv`, que contiene todos los datos experimentales. A partir de este archivo se realizan las gráficas y el análisis de resultados que se incluyen en la memoria de la práctica. Las gráficas se generan externamente a partir del CSV, sin emplear librerías externas en el código.

El proyecto está implementado íntegramente en Python y no requiere dependencias externas. Es suficiente disponer de Python 3.8 o superior para ejecutar el código.


