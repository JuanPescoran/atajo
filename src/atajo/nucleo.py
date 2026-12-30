import math

from atajo import ErrorAtajo

ALFA = 0.85
BETA = 0.5
TOLERANCIA = 1e-12
MAX_VUELTAS = 1000


def atributos(juego):
    """Atributos de un juego como pares (tipo, valor), sin repetir."""
    pares = [("saga", juego["saga"]), ("genero", juego["genero"])]
    pares += [("empresa", e) for e in juego["estudio"] + juego["editor"]]
    pares += [("plataforma", p) for p in juego["plataforma"]]
    if juego["anio"] is not None:
        pares.append(("decada", str(juego["anio"] // 10 * 10)))
    return list(dict.fromkeys(p for p in pares if p[1]))


def construir_grafo(juegos):
    """Grafo juego–atributo. Solo entran los atributos de dos juegos o más; cada arista pesa ln(1 + N/n_a)."""
    propios = [atributos(j) for j in juegos]
    cuentas = {}
    for pares in propios:
        for par in pares:
            cuentas[par] = cuentas.get(par, 0) + 1
    claves = sorted((p for p, n in cuentas.items() if n >= 2), key=lambda p: f"{p[0]}:{p[1]}")
    lugar = {p: len(juegos) + i for i, p in enumerate(claves)}
    conectados = sum(1 for pares in propios if any(p in lugar for p in pares))
    vecinos = [[] for _ in range(len(juegos) + len(claves))]
    for i, pares in enumerate(propios):
        for a in sorted(lugar[p] for p in pares if p in lugar):
            peso = math.log(1 + conectados / cuentas[claves[a - len(juegos)]])
            vecinos[i].append((a, peso))
            vecinos[a].append((i, peso))
    grado = [sum(w for _, w in v) for v in vecinos]
    return {"juegos": juegos, "claves": claves, "vecinos": vecinos, "grado": grado,
            "posicion": {j["id"]: i for i, j in enumerate(juegos)}}


def _numero(valor):
    return type(valor) in (int, float) and math.isfinite(valor)


def pagerank(vecinos, semilla, alfa=ALFA, max_vueltas=MAX_VUELTAS):
    """PageRank personalizado por iteración: p = (1−α)·s + α·Pᵀp. Lo que llega a un nodo sin salida vuelve a s."""
    if not _numero(alfa) or not 0 <= alfa < 1:
        raise ErrorAtajo(f"«alfa» debe ser un número desde 0 y menor que 1; llegó {alfa!r}.")
    if len(semilla) != len(vecinos) or not all(_numero(s) and s >= 0 for s in semilla) or abs(sum(semilla) - 1) > 1e-9:
        raise ErrorAtajo("La semilla debe tener un valor no negativo por nodo y sumar 1.")
    grado = [sum(w for _, w in v) for v in vecinos]
    p = list(semilla)
    for _ in range(max_vueltas):
        nuevo = [0.0] * len(p)
        perdida = 0.0
        for i, salidas in enumerate(vecinos):
            if not grado[i]:
                perdida += p[i]
                continue
            parte = p[i] / grado[i]
            for j, peso in salidas:
                nuevo[j] += parte * peso
        nuevo = [(1 - alfa) * s + alfa * (llega + perdida * s) for s, llega in zip(semilla, nuevo)]
        cambio = sum(abs(a - b) for a, b in zip(nuevo, p))
        p = nuevo
        if cambio < TOLERANCIA:
            return p
    raise ErrorAtajo(f"El cálculo no convergió en {max_vueltas} vueltas; usa un «alfa» más bajo.")


def _semilla(grafo, elegidos):
    if not isinstance(elegidos, (list, tuple)) or not elegidos:
        raise ErrorAtajo("Elige al menos un juego.")
    for e in elegidos:
        if e not in grafo["posicion"]:
            raise ErrorAtajo(f"No hay ningún juego con id {e!r} en el catálogo; búscalo por nombre.")
    if len(set(elegidos)) != len(elegidos):
        raise ErrorAtajo("Hay un juego repetido; escribe cada uno una sola vez.")
    semilla = [0.0] * len(grafo["vecinos"])
    for e in elegidos:
        semilla[grafo["posicion"][e]] = 1 / len(elegidos)
    return semilla


def _camino(grafo, p, i, elegidos):
    flujos = [(a, p[a] / grafo["grado"][a] * peso) for a, peso in grafo["vecinos"][i]]
    total = sum(f for _, f in flujos)
    propios = {e: {a for a, _ in grafo["vecinos"][grafo["posicion"][e]]} for e in elegidos}
    filas = []
    for a, flujo in flujos:
        tipo, valor = grafo["claves"][a - len(grafo["juegos"])]
        filas.append({"tipo": tipo, "valor": valor, "aporte": 100 * flujo / total,
                      "con": [e for e in elegidos if a in propios[e]]})
    return sorted(filas, key=lambda f: (-math.floor(f["aporte"] * 1e9 + 0.5), f"{f['tipo']}:{f['valor']}"))


def ordenar(grafo, p, elegidos, cuantos, beta=BETA):
    """Ordena los juegos alcanzados por p/grado^β, sin los elegidos y sin dos de la misma saga seguidos."""
    if not _numero(beta) or beta < 0:
        raise ErrorAtajo(f"«beta» debe ser un número de 0 en adelante; llegó {beta!r}.")
    if type(cuantos) is not int or cuantos < 1:
        raise ErrorAtajo(f"«cuantos» debe ser un entero de 1 en adelante; llegó {cuantos!r}.")
    juegos = grafo["juegos"]
    dados = set(elegidos)
    puntos = {i: p[i] / grafo["grado"][i] ** beta for i, j in enumerate(juegos) if p[i] > 0 and j["id"] not in dados
              and grafo["grado"][i] > 0}
    quedan = sorted(puntos, key=lambda i: (-math.floor(puntos[i] * 1e12 + 0.5), juegos[i]["id"]))
    elegidas, saga = [], ""
    while quedan and len(elegidas) < cuantos:
        siguiente = next((i for i in quedan if not saga or juegos[i]["saga"] != saga), None)
        if siguiente is None:
            break
        quedan.remove(siguiente)
        saga = juegos[siguiente]["saga"]
        elegidas.append((siguiente, puntos[siguiente]))
    return elegidas


def recomendar(grafo, elegidos, cuantos=10, alfa=ALFA, beta=BETA):
    """Sugiere juegos a partir de los ids elegidos, cada uno con el camino por el que le llegó la masa."""
    p = pagerank(grafo["vecinos"], _semilla(grafo, elegidos), alfa)
    lista = [{"id": grafo["juegos"][i]["id"], "juego": grafo["juegos"][i]["juego"], "puntaje": puntaje,
              "camino": _camino(grafo, p, i, elegidos)} for i, puntaje in ordenar(grafo, p, elegidos, cuantos, beta)]
    if not lista and not any(grafo["vecinos"][grafo["posicion"][e]] for e in elegidos):
        raise ErrorAtajo("Ninguno de tus juegos comparte datos con otro; elige otros.")
    return lista


ETIQUETAS = {"saga": "saga", "genero": "género", "empresa": "estudio o editor", "plataforma": "plataforma",
             "decada": "década de"}


def razon(fila, nombres):
    """Una línea en español para un paso del camino."""
    quien = " y ".join(nombres[e] for e in fila["con"])
    origen = f"lo compartes con {quien}" if quien else "llega por un camino más largo"
    porcentaje = f"{fila['aporte']:.1f}".replace(".", ",")
    return f"{ETIQUETAS[fila['tipo']]} {fila['valor']}: {porcentaje} % ({origen})"
