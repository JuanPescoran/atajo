import heapq
import math

from atajo import ErrorAtajo


def atributos(juego):
    """Atributos de un juego como pares (tipo, valor), sin repetir. El género cuenta como una etiqueta más."""
    pares = [("etiqueta", e) for e in juego["genero"] + juego["etiqueta"]]
    pares += [("empresa", e) for e in juego["estudio"] + juego["editor"]]
    return list(dict.fromkeys(p for p in pares if p[1]))


def construir_grafo(juegos):
    """Grafo juego–atributo. Solo entran los atributos de dos juegos o más; cada uno pesa ln(1 + N/n_a)."""
    propios = [atributos(j) for j in juegos]
    cuentas = {}
    for pares in propios:
        for par in pares:
            cuentas[par] = cuentas.get(par, 0) + 1
    claves = sorted((p for p, n in cuentas.items() if n >= 2), key=lambda p: f"{p[0]}:{p[1]}")
    lugar = {p: i for i, p in enumerate(claves)}
    conectados = sum(1 for pares in propios if any(p in lugar for p in pares))
    pesos = [math.log(1 + conectados / cuentas[p]) for p in claves]
    vectores, con = [], [[] for _ in claves]
    for i, pares in enumerate(propios):
        suyos = sorted(lugar[p] for p in pares if p in lugar)
        norma = math.sqrt(sum(pesos[a] * pesos[a] for a in suyos))
        vectores.append({a: pesos[a] / norma for a in suyos})
        for a in suyos:
            con[a].append(i)
    return {"juegos": juegos, "claves": claves, "vectores": vectores, "con": con,
            "popularidad": [math.log(1 + j["resenas"]) for j in juegos],
            "posicion": {j["id"]: i for i, j in enumerate(juegos)}}


def validar_elegidos(grafo, elegidos):
    """Comprueba que sea una lista de ids del catálogo, sin repetidos."""
    if not isinstance(elegidos, (list, tuple)) or not elegidos:
        raise ErrorAtajo("Elige al menos un juego.")
    for e in elegidos:
        if e not in grafo["posicion"]:
            raise ErrorAtajo(f"No hay ningún juego «{e}» en el catálogo; búscalo por nombre.")
    if len(set(elegidos)) != len(elegidos):
        raise ErrorAtajo("Hay un juego repetido; escribe cada uno una sola vez.")


def terminos_del_coseno(grafo, elegidos):
    """Por cada candidato, (juego elegido, atributo, valor). Su suma es el parecido."""
    validar_elegidos(grafo, elegidos)
    vectores = grafo["vectores"]
    dados = {grafo["posicion"][e] for e in elegidos}
    terminos = {}
    for e in elegidos:
        for a, x in vectores[grafo["posicion"][e]].items():
            for j in grafo["con"][a]:
                if j not in dados:
                    terminos.setdefault(j, []).append((e, a, x * vectores[j][a]))
    return terminos


def normalizar_candidatos(grafo, parecido):
    """Lleva a 0–1 entre los candidatos: el parecido sobre el mayor (0 es no compartir nada) y ln(1 + reseñas)
    de la menos a la más conocida. Devuelve dos diccionarios por posición."""
    if not parecido:
        return {}, {}
    mayor = max(parecido.values())
    populares = [grafo["popularidad"][i] for i in parecido]
    bajo, alto = min(populares), max(populares)
    return ({i: p / mayor for i, p in parecido.items()},
            {i: (grafo["popularidad"][i] - bajo) / (alto - bajo) if alto > bajo else 1.0 for i in parecido})


def mejores(grafo, puntos, cuantos):
    """Las posiciones de mayor puntaje; los empates, por id."""
    juegos = grafo["juegos"]
    claves = ((-math.floor(v * 1e12 + 0.5), juegos[i]["id"], i) for i, v in puntos.items())
    return [c[2] for c in heapq.nsmallest(cuantos, claves)]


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


def _camino(grafo, i, terminos, parecido, popularidad, puntaje, elegidos):
    filas = []
    if parecido > 0:
        total = sum(t[2] for t in terminos)
        for e, a, valor in terminos:
            tipo, nombre = grafo["claves"][a]
            filas.append({"tipo": tipo, "valor": nombre, "con": e, "aporte": 100 * parecido / puntaje * valor / total})
    if popularidad > 0 or not filas:
        filas.append({"tipo": "popularidad", "valor": str(grafo["juegos"][i]["resenas"]), "con": "",
                      "aporte": 100 * popularidad / puntaje if puntaje else 100.0})
    filas.sort(key=lambda f: (-math.floor(f["aporte"] * 1e9 + 0.5), f"{f['tipo']}:{f['valor']}",
                              elegidos.index(f["con"]) if f["con"] else -1))
    for fila, porcentaje in zip(filas, repartir([f["aporte"] for f in filas])):
        fila["porcentaje"] = porcentaje
    return filas


def recomendar(grafo, elegidos, lam, cuantos=10):
    """puntaje = (1−λ)·parecido + λ·popularidad, solo entre los juegos que comparten algo con los elegidos."""
    if type(lam) not in (int, float) or not 0 <= lam <= 1:
        raise ErrorAtajo(f"«lambda» debe ser un número de 0 a 1; llegó {lam!r}.")
    if type(cuantos) is not int or cuantos < 1:
        raise ErrorAtajo(f"La cantidad de sugerencias debe ser un entero de 1 en adelante; llegó {cuantos}.")
    terminos = terminos_del_coseno(grafo, elegidos)
    if not terminos:
        raise ErrorAtajo("Ningún otro juego comparte algo con los tuyos; elige otros.")
    parecido, popular = normalizar_candidatos(grafo, {i: sum(t[2] for t in f) for i, f in terminos.items()})
    partes = {i: ((1 - lam) * parecido[i], lam * popular[i]) for i in terminos}
    puntos = {i: a + b for i, (a, b) in partes.items()}
    return [{"id": grafo["juegos"][i]["id"], "juego": grafo["juegos"][i]["juego"], "puntaje": puntos[i],
             "camino": _camino(grafo, i, terminos[i], *partes[i], puntos[i], elegidos)}
            for i in mejores(grafo, puntos, cuantos)]


def aviso(lista, cuantos):
    """Explica por qué salieron menos juegos de los pedidos; vacío si salieron todos."""
    if len(lista) >= cuantos:
        return ""
    return f"Salen {len(lista)} de {cuantos}: ningún otro comparte algo con los tuyos."


ETIQUETAS = {"etiqueta": "etiqueta", "empresa": "estudio o editor"}


def razon(fila, nombres):
    """Una línea en español para un paso del camino."""
    porcentaje = f"{fila['porcentaje']:.1f}"
    if fila["tipo"] == "popularidad":
        return f"es muy conocido: {porcentaje} % ({int(fila['valor']):,} reseñas)"
    return f"{ETIQUETAS[fila['tipo']]} {fila['valor']}: {porcentaje} % (lo compartes con {nombres[fila['con']]})"
