import heapq
import math
import random
from bisect import bisect_left
from collections import Counter
from functools import cache
from operator import itemgetter

from atajo import ErrorAtajo
from atajo.nucleo import construir_grafo, mejores, normalizar_candidatos
from atajo.texto import normalizar

LAMBDAS = tuple(i / 20 for i in range(21))
METODOS = ("azar", "popular_jugadores", "popular_resenas", "parecido", "colaborativo", "mezcla", "mezcla_jugadores")
DIFERENCIAS = (("mezcla", "popular_resenas"), ("mezcla_jugadores", "popular_jugadores"),
               ("mezcla", "popular_jugadores"), ("parecido", "popular_resenas"), ("mezcla", "colaborativo"))


def cruzar(filas, personas):
    """Une por nombre los juegos jugados con las filas de Steam; entre homónimos gana el de más reseñas.

    Devuelve las filas que calzan, cada persona como posiciones en esa lista y cuántos nombres se perdieron."""
    jugados = set().union(*personas.values())
    elegidas = {}
    for fila in filas:
        nombre = normalizar(fila["juego"])
        if nombre in jugados:
            otra = elegidas.get(nombre)
            if otra is None or (-fila["resenas"], fila["id"]) < (-otra["resenas"], otra["id"]):
                elegidas[nombre] = fila
    juegos = sorted(elegidas.values(), key=lambda f: f["id"])
    lugar = {normalizar(f["juego"]): i for i, f in enumerate(juegos)}
    suyos = {p: sorted(lugar[n] for n in nombres if n in lugar) for p, nombres in personas.items()}
    perdidos = len(jugados) - len(elegidas)
    return juegos, {p: g for p, g in suyos.items() if g}, {"nombres_jugados": len(jugados), "perdidos": perdidos}


def dcg(ganancias):
    """Ganancia acumulada con descuento logarítmico."""
    return sum(g / math.log2(i + 2) for i, g in enumerate(ganancias))


def evaluar(sugeridos, ocultos, k=10):
    """Recall@k y NDCG@k de una lista contra lo oculto; el ideal es llenar min(k, ocultos) puestos."""
    aciertos = [1 if s in ocultos else 0 for s in sugeridos[:k]]
    tope = min(k, len(ocultos))
    return sum(aciertos) / tope, dcg(aciertos) / dcg([1] * tope)


def parecido_de(grafo, dados):
    """El parecido de cada candidato, sumado en el mismo orden que en el producto."""
    vectores, puntos = grafo["vectores"], {}
    for e in dados:
        for a, x in vectores[e].items():
            for j in grafo["con"][a]:
                puntos[j] = puntos.get(j, 0.0) + x * vectores[j][a]
    for e in dados:
        puntos.pop(e, None)
    return puntos


def mezcla(grafo, normalizados, lam, k):
    """Las k mejores posiciones de (1−λ)·parecido + λ·popularidad, igual que «recomendar»."""
    parecido, popular = normalizados
    return mejores(grafo, {i: (1 - lam) * p + lam * popular[i] for i, p in parecido.items()}, k)


@cache
def _remuestras(n, cuantas):
    azar = random.Random(1)
    return tuple(itemgetter(*azar.choices(range(n), k=n)) for _ in range(cuantas))


def intervalo(valores, remuestreos=3000):
    """Media e intervalo del 95 % remuestreando personas."""
    n = len(valores)
    if n < 2:
        raise ErrorAtajo("Para dar un intervalo hacen falta al menos dos personas.")
    medias = sorted(sum(tomar(valores)) / n for tomar in _remuestras(n, remuestreos))
    return {"media": round(math.fsum(valores) / n, 4), "bajo": round(medias[int(0.025 * (remuestreos - 1))], 4),
            "alto": round(medias[math.ceil(0.975 * (remuestreos - 1))], 4)}


def elegir_lambda(mezclas, populares, remuestreos=3000):
    """El menor λ cuyo intervalo de (mezcla − popular) en NDCG no baja de cero.

    `mezclas` es {λ: [ndcg por persona]} y `populares` la lista pareada. Si ningún λ cumple, el de más NDCG."""
    for lam in sorted(mezclas):
        if intervalo([a - b for a, b in zip(mezclas[lam], populares)], remuestreos)["bajo"] >= 0:
            return lam, True
    return max(sorted(mezclas), key=lambda lam: math.fsum(mezclas[lam])), False


def medir(juegos, personas, semilla=2026, partes=5, dados=4, minimo=8, k=10, lambdas=LAMBDAS, remuestreos=3000):
    """Validación cruzada por persona. Se dan `dados` juegos al azar y se intenta recuperar el resto."""
    aptas = sorted(p for p, g in personas.items() if len(g) >= minimo)
    if partes < 3 or not 0 < dados < minimo or len(aptas) < 2 * partes:
        raise ErrorAtajo(f"Para medir hacen falta 3 partes o más, 0 < dados < mínimo y al menos {2 * partes} "
                         f"personas con {minimo} juegos; hay {len(aptas)}.")
    grafo = construir_grafo(juegos)
    total = len(juegos)
    ids = [j["id"] for j in juegos]
    resenas = sorted(j["resenas"] for j in juegos)
    percentil = [bisect_left(resenas, j["resenas"]) / total for j in juegos]
    random.Random(semilla).shuffle(aptas)
    parte = {p: i % partes for i, p in enumerate(aptas)}
    con_juego = {}
    for p, suyos in personas.items():
        for g in suyos:
            con_juego.setdefault(g, []).append(p)

    casos = {}
    for p in aptas:
        entregados = random.Random(f"{semilla}:{p}").sample(personas[p], dados)
        casos[p] = (entregados, set(personas[p]) - set(entregados), parecido_de(grafo, entregados))

    def anotar(p, lista):
        recall, ndcg = evaluar(lista, casos[p][1], k)
        conocido = math.fsum(percentil[i] for i in lista) / len(lista) if lista else 0.0
        return {"recall": recall, "ndcg": ndcg, "conocidos": conocido, "lista": lista}

    @cache
    def entrenar(*fuera):
        votos = Counter(g for p, suyos in personas.items() if parte.get(p) not in fuera for g in suyos)
        orden = sorted(range(total), key=lambda i: (-votos[i], ids[i]))
        return votos, orden, {**grafo, "popularidad": [math.log(1 + votos[i]) for i in range(total)]}

    def primeros(orden, p):
        return [i for i in orden if i not in casos[p][0]][:k]

    por_resenas = sorted(range(total), key=lambda i: (-juegos[i]["resenas"], ids[i]))
    hechos = {m: {} for m in METODOS}
    curva = {lam: {} for lam in lambdas}
    for p in aptas:
        entregados, _, parecido = casos[p]
        normalizados = normalizar_candidatos(grafo, parecido)
        for lam in lambdas:
            curva[lam][p] = anotar(p, mezcla(grafo, normalizados, lam, k))
        hechos["parecido"][p] = anotar(p, mejores(grafo, parecido, k))
        hechos["popular_resenas"][p] = anotar(p, primeros(por_resenas, p))
        otros = [i for i in range(total) if i not in entregados]
        hechos["azar"][p] = anotar(p, random.Random(f"azar:{semilla}:{p}").sample(otros, min(k, len(otros))))

    def ndcg_de(filas, quienes):
        return [filas[p]["ndcg"] for p in quienes]

    elegidos = {"mezcla": [], "mezcla_jugadores": []}
    for f in range(partes):
        prueba = [p for p in aptas if parte[p] == f]
        resto = [p for p in aptas if parte[p] != f]
        lam, cumple = elegir_lambda({l: ndcg_de(curva[l], resto) for l in lambdas},
                                    ndcg_de(hechos["popular_resenas"], resto), remuestreos)
        elegidos["mezcla"].append({"lambda": lam, "cumple": cumple})
        for p in prueba:
            hechos["mezcla"][p] = curva[lam][p]

        internas, populares = {l: [] for l in lambdas}, []
        for j in (j for j in range(partes) if j != f):
            _, orden, propio = entrenar(*sorted((f, j)))
            for p in (p for p in resto if parte[p] == j):
                normalizados = normalizar_candidatos(propio, casos[p][2])
                for l in lambdas:
                    internas[l].append(anotar(p, mezcla(propio, normalizados, l, k))["ndcg"])
                populares.append(anotar(p, primeros(orden, p))["ndcg"])
        lam, cumple = elegir_lambda(internas, populares, remuestreos)
        elegidos["mezcla_jugadores"].append({"lambda": lam, "cumple": cumple})

        votos, orden, propio = entrenar(f)

        @cache
        def vecinos(g):
            juntos = Counter()
            for otra in con_juego[g]:
                if parte.get(otra) != f:
                    juntos.update(personas[otra])
            return {j: n / math.sqrt(votos[g] * votos[j]) for j, n in juntos.items()}

        for p in prueba:
            entregados = casos[p][0]
            puntos = {}
            for g in entregados:
                for j, v in vecinos(g).items():
                    puntos[j] = puntos.get(j, 0.0) + v
            for g in entregados:
                puntos.pop(g, None)
            hechos["colaborativo"][p] = anotar(p, heapq.nsmallest(k, puntos, key=lambda j: (-puntos[j], ids[j])))
            hechos["popular_jugadores"][p] = anotar(p, primeros(orden, p))
            hechos["mezcla_jugadores"][p] = anotar(p, mezcla(propio, normalizar_candidatos(propio, casos[p][2]), lam, k))

    def resumen(filas):
        return {**{x: intervalo([filas[p][x] for p in aptas], remuestreos) for x in ("recall", "ndcg")},
                "distintos": len({i for p in aptas for i in filas[p]["lista"]}),
                "conocidos": round(math.fsum(filas[p]["conocidos"] for p in aptas) / len(aptas), 4)}

    def diferencia(a, b):
        return intervalo([a[p]["ndcg"] - b[p]["ndcg"] for p in aptas], remuestreos)

    lam, cumple = elegir_lambda({l: ndcg_de(curva[l], aptas) for l in lambdas},
                                ndcg_de(hechos["popular_resenas"], aptas), remuestreos)
    return {
        "lambda": lam,
        "cumple_la_regla": cumple,
        "parametros": {"semilla": semilla, "partes": partes, "dados": dados, "minimo": minimo, "k": k,
                       "remuestreos": remuestreos},
        "personas": {"total": len(personas), "medidas": len(aptas)},
        "juegos": total,
        "por_parte": elegidos,
        "metodos": {m: resumen(hechos[m]) for m in METODOS},
        "diferencias_ndcg": [{"de": a, "contra": b, **diferencia(hechos[a], hechos[b])} for a, b in DIFERENCIAS],
        "curva": [{"lambda": l, **resumen(curva[l]), "contra_popular": diferencia(curva[l], hechos["popular_resenas"])}
                  for l in lambdas],
    }
