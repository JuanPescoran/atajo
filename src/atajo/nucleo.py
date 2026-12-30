import math

from atajo import ErrorAtajo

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
    return {"juegos": juegos, "claves": claves, "vecinos": vecinos,
            "posicion": {j["id"]: i for i, j in enumerate(juegos)}}


def validar_elegidos(grafo, elegidos):
    """Comprueba que sea una lista de ids del catálogo, sin repetidos."""
    if not isinstance(elegidos, (list, tuple)) or not elegidos:
        raise ErrorAtajo("Elige al menos un juego.")
    for e in elegidos:
        if e not in grafo["posicion"]:
            raise ErrorAtajo(f"No hay ningún juego con id {e!r} en el catálogo; búscalo por nombre.")
    if len(set(elegidos)) != len(elegidos):
        raise ErrorAtajo("Hay un juego repetido; escribe cada uno una sola vez.")


def _vector(grafo, i):
    norma = math.sqrt(sum(w * w for _, w in grafo["vecinos"][i]))
    return {a: w / norma for a, w in grafo["vecinos"][i]}


def puntuar(grafo, elegidos):
    """Términos del coseno: por cada candidato, (juego elegido, atributo, valor). Su suma es el puntaje."""
    validar_elegidos(grafo, elegidos)
    dados = {grafo["posicion"][e] for e in elegidos}
    vectores, terminos = {}, {}
    for e in elegidos:
        for a, x in _vector(grafo, grafo["posicion"][e]).items():
            for j, _ in grafo["vecinos"][a]:
                if j not in dados:
                    if j not in vectores:
                        vectores[j] = _vector(grafo, j)
                    terminos.setdefault(j, []).append((e, a, x * vectores[j][a]))
    return terminos


def ordenar(grafo, puntos, cuantos):
    """Ordena de mayor a menor puntaje, empata por id y no pone dos de la misma saga seguidos."""
    if type(cuantos) is not int or cuantos < 1:
        raise ErrorAtajo(f"«cuantos» debe ser un entero de 1 en adelante; llegó {cuantos!r}.")
    juegos = grafo["juegos"]
    quedan = sorted(puntos, key=lambda i: (-math.floor(puntos[i] * 1e12 + 0.5), juegos[i]["id"]))
    elegidas, saga = [], ""
    while quedan and len(elegidas) < cuantos:
        siguiente = next((i for i in quedan if not saga or juegos[i]["saga"] != saga), None)
        if siguiente is None:
            break
        quedan.remove(siguiente)
        saga = juegos[siguiente]["saga"]
        elegidas.append(siguiente)
    return elegidas


def repartir(aportes):
    """Redondea a un decimal sin dejar de sumar 100 (restos mayores). Misma regla en TypeScript.

    Cada aporte pasa a un entero de milmillonésimas de punto, q = piso(aporte·1e9 + 0,5). Se toman las décimas
    enteras de cada q y las que faltan para 1000 van a los restos más grandes; a igual resto, al que está antes."""
    enteros = [math.floor(a * 1e9 + 0.5) for a in aportes]
    decimas = [q // 100_000_000 for q in enteros]
    por_resto = sorted(range(len(enteros)), key=lambda i: (-(enteros[i] % 100_000_000), i))
    for i in por_resto[:1000 - sum(decimas)]:
        decimas[i] += 1
    return [d / 10 for d in decimas]


def _camino(grafo, terminos, puntaje, elegidos):
    filas = []
    for e, a, valor in terminos:
        tipo, nombre = grafo["claves"][a - len(grafo["juegos"])]
        filas.append({"tipo": tipo, "valor": nombre, "con": e, "aporte": 100 * valor / puntaje})
    filas.sort(key=lambda f: (-math.floor(f["aporte"] * 1e9 + 0.5), f"{f['tipo']}:{f['valor']}",
                              elegidos.index(f["con"])))
    for fila, porcentaje in zip(filas, repartir([f["aporte"] for f in filas])):
        fila["porcentaje"] = porcentaje
    return filas


def recomendar(grafo, elegidos, cuantos=10):
    """Sugiere los juegos más parecidos (coseno sobre atributos) que comparten algo con los elegidos."""
    terminos = puntuar(grafo, elegidos)
    puntos = {i: sum(t[2] for t in filas) for i, filas in terminos.items()}
    lista = [{"id": grafo["juegos"][i]["id"], "juego": grafo["juegos"][i]["juego"], "puntaje": puntos[i],
              "camino": _camino(grafo, terminos[i], puntos[i], elegidos)} for i in ordenar(grafo, puntos, cuantos)]
    if not lista:
        raise ErrorAtajo("Ningún otro juego comparte algo con los tuyos; elige otros.")
    return lista


def aviso(grafo, elegidos, lista, cuantos):
    """Explica por qué salieron menos juegos de los pedidos; vacío si salieron todos."""
    if len(lista) >= cuantos:
        return ""
    if len(puntuar(grafo, elegidos)) > len(lista):
        porque = "los demás que comparten algo son de la misma saga que el último"
    else:
        porque = "ningún otro comparte algo con los tuyos"
    return f"Salen {len(lista)} de {cuantos}: {porque}."


ETIQUETAS = {"saga": "saga", "genero": "género", "empresa": "estudio o editor", "plataforma": "plataforma",
             "decada": "década de"}


def razon(fila, nombres):
    """Una línea en español para un paso del camino."""
    porcentaje = f"{fila['porcentaje']:.1f}".replace(".", ",")
    return f"{ETIQUETAS[fila['tipo']]} {fila['valor']}: {porcentaje} % (lo compartes con {nombres[fila['con']]})"
