import math
import random

from atajo import ErrorAtajo
from atajo.nucleo import BETA, construir_grafo, ordenar, pagerank, recomendar

SEMILLA = 2026
BETAS = (0.0, 0.25, 0.5, 0.75, 1.0)
METODOS = ("atajo", "popularidad", "vecinos", "azar")
METRICAS = ("recall", "ndcg")
ESCENARIOS = {"con_sesgo": 1.0, "sin_sesgo": 0.0}


def dcg(ganancias):
    """Ganancia acumulada con descuento logarítmico."""
    return sum(g / math.log2(i + 2) for i, g in enumerate(ganancias))


def ndcg(relevancias, puntajes, k=None):
    """NDCG con ganancia lineal, igual al de scikit-learn cuando no hay puntajes empatados."""
    if len(relevancias) != len(puntajes) or not relevancias:
        raise ErrorAtajo("Relevancias y puntajes deben ser dos listas del mismo largo, no vacías.")
    k = len(relevancias) if k is None else k
    orden = sorted(range(len(puntajes)), key=lambda i: -puntajes[i])
    ideal = dcg(sorted(relevancias, reverse=True)[:k])
    return dcg([relevancias[i] for i in orden[:k]]) / ideal if ideal else 0.0


def evaluar(sugeridos, ocultos, k=10):
    """Recall@k y NDCG@k de una lista de ids contra los ids ocultos."""
    aciertos = [1 if s in ocultos else 0 for s in sugeridos[:k]]
    return {"recall": sum(aciertos) / len(ocultos), "ndcg": dcg(aciertos) / dcg([1] * min(k, len(ocultos)))}


def mundo(grafo, azar, exponente=1.0):
    """Popularidad sembrada (ley de Zipf sobre un orden al azar) y atributos que sirven de gusto."""
    cuantos = len(grafo["juegos"])
    orden = sorted(range(cuantos), key=lambda _: azar.random())
    popular = [0.0] * cuantos
    for puesto, i in enumerate(orden, 1):
        popular[i] = 1 / puesto ** exponente
    gustos = [a for a in range(cuantos, len(grafo["vecinos"])) if len(grafo["vecinos"][a]) >= 5]
    if not gustos:
        raise ErrorAtajo("El catálogo necesita algún atributo compartido por cinco juegos para poder medir.")
    return popular, gustos


def usuario(grafo, azar, popular, gustos, por_usuario, gamma=2.0):
    """Ids que le gustan a un usuario sintético con dos gustos, sin repetir y con sesgo a lo popular."""
    elegidos = [gustos[int(azar.random() * len(gustos))] for _ in range(2)]
    claves = []
    for i, juego in enumerate(grafo["juegos"]):
        coincide = sum(a in elegidos for a, _ in grafo["vecinos"][i])
        peso = popular[i] * math.exp(gamma * coincide)
        claves.append((math.log(1 - azar.random()) / peso, juego["id"]))
    return [id for _, id in sorted(claves, reverse=True)[:por_usuario]]


def _casos(grafo, semilla, usuarios, por_usuario, ocultos, exponente):
    azar = random.Random(semilla)
    popular, gustos = mundo(grafo, azar, exponente)
    casos = []
    for _ in range(usuarios):
        suyos = usuario(grafo, azar, popular, gustos, por_usuario)
        suyos.sort(key=lambda _: azar.random())
        casos.append((suyos[ocultos:], set(suyos[:ocultos])))
    return azar, popular, gustos, casos


def _coseno(grafo):
    vectores = []
    for i in range(len(grafo["juegos"])):
        norma = math.sqrt(sum(w * w for _, w in grafo["vecinos"][i]))
        vectores.append({a: w / norma for a, w in grafo["vecinos"][i]})

    def sugerir(dados):
        base = {}
        for e in dados:
            for a, w in vectores[grafo["posicion"][e]].items():
                base[a] = base.get(a, 0.0) + w
        puntos = {j["id"]: sum(w * base.get(a, 0.0) for a, w in vectores[i].items())
                  for i, j in enumerate(grafo["juegos"]) if j["id"] not in dados}
        return sorted(puntos, key=lambda id: (-math.floor(puntos[id] * 1e12 + 0.5), id))

    return sugerir


def intervalo(valores, azar, remuestras):
    """Media e intervalo del 95 % por remuestreo de usuarios."""
    n = len(valores)
    medias = sorted(sum(valores[int(azar.random() * n)] for _ in range(n)) / n for _ in range(remuestras))
    return {"media": round(sum(valores) / n, 4), "bajo": round(medias[int(0.025 * remuestras)], 4),
            "alto": round(medias[int(0.975 * remuestras) - 1], 4)}


def afinar(grafo, semilla, usuarios, por_usuario=8, ocultos=3, k=10, exponente=1.0):
    """NDCG@k de cada β con usuarios de validación, distintos de los de la medición."""
    *_, casos = _casos(grafo, semilla, usuarios, por_usuario, ocultos, exponente)
    sumas = dict.fromkeys(BETAS, 0.0)
    for dados, escondidos in casos:
        semillas = [0.0] * len(grafo["vecinos"])
        for e in dados:
            semillas[grafo["posicion"][e]] = 1 / len(dados)
        p = pagerank(grafo["vecinos"], semillas)
        for beta in BETAS:
            lista = [grafo["juegos"][i]["id"] for i, _ in ordenar(grafo, p, dados, k, beta)]
            sumas[beta] += evaluar(lista, escondidos, k)["ndcg"]
    return [{"beta": b, "ndcg": round(s / usuarios, 4)} for b, s in sumas.items()]


def _comparar(grafo, semilla, usuarios, entrenamiento, por_usuario, ocultos, k, remuestras, exponente):
    azar, popular, gustos, casos = _casos(grafo, semilla, usuarios, por_usuario, ocultos, exponente)
    juegos = grafo["juegos"]
    votos = {j["id"]: 0 for j in juegos}
    for _ in range(entrenamiento):
        for id in usuario(grafo, azar, popular, gustos, por_usuario):
            votos[id] += 1
    populares = sorted(votos, key=lambda id: (-votos[id], id))
    vecinos = _coseno(grafo)
    resultados = {m: {x: [] for x in METRICAS} for m in METODOS}
    for dados, escondidos in casos:
        resto = [j["id"] for j in juegos if j["id"] not in dados]
        listas = {
            "atajo": [r["id"] for r in recomendar(grafo, dados, cuantos=k)],
            "popularidad": [id for id in populares if id not in dados],
            "vecinos": vecinos(dados),
            "azar": sorted(resto, key=lambda _: azar.random()),
        }
        for metodo, lista in listas.items():
            for metrica, valor in evaluar(lista, escondidos, k).items():
                resultados[metodo][metrica].append(valor)
    remuestreo = random.Random(semilla)
    estado = remuestreo.getstate()

    def resumen(valores):
        remuestreo.setstate(estado)
        return intervalo(valores, remuestreo, remuestras)

    return {
        "metodos": {m: {x: resumen(v) for x, v in r.items()} for m, r in resultados.items()},
        "diferencias": {m: {x: resumen([a - b for a, b in zip(resultados["atajo"][x], resultados[m][x])])
                            for x in METRICAS} for m in METODOS if m != "atajo"},
    }


def medir(juegos, semilla=SEMILLA, usuarios=500, entrenamiento=2000, por_usuario=8, ocultos=3, k=10,
          remuestras=2000, validacion=300):
    """Compara atajo con popularidad, vecinos por coseno y azar, con y sin sesgo a lo popular."""
    if min(usuarios, entrenamiento, ocultos, k, remuestras, validacion) < 1 or not ocultos < por_usuario <= len(juegos):
        raise ErrorAtajo("Para medir, las cantidades deben ser positivas y 0 < ocultos < por_usuario ≤ juegos.")
    grafo = construir_grafo(juegos)
    comunes = (grafo, semilla, usuarios, entrenamiento, por_usuario, ocultos, k, remuestras)
    return {
        "parametros": {"semilla": semilla, "usuarios": usuarios, "entrenamiento": entrenamiento,
                       "por_usuario": por_usuario, "ocultos": ocultos, "k": k, "remuestras": remuestras,
                       "juegos": len(juegos), "beta": BETA},
        "escenarios": {nombre: _comparar(*comunes, exponente) for nombre, exponente in ESCENARIOS.items()},
        "validacion_beta": afinar(grafo, semilla + 1, validacion, por_usuario, ocultos, k),
    }
