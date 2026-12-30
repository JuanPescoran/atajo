import math
import random

from atajo import ErrorAtajo
from atajo.nucleo import construir_grafo, ordenar, recomendar, validar_elegidos

SEMILLA = 2026
ALFA = 0.85
TOLERANCIA = 1e-12
MAX_VUELTAS = 1000
METODOS = ("atajo", "popularidad", "pagerank", "azar")
METRICAS = ("recall", "ndcg")
ESCENARIOS = {"con_sesgo": 1.0, "sin_sesgo": 0.0}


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


def por_pagerank(grafo, dados, cuantos):
    """Ids ordenados por PageRank personalizado, con la misma regla de saga que el producto."""
    validar_elegidos(grafo, dados)
    semilla = [0.0] * len(grafo["vecinos"])
    for e in dados:
        semilla[grafo["posicion"][e]] = 1 / len(dados)
    p = pagerank(grafo["vecinos"], semilla)
    puntos = {i: p[i] for i, j in enumerate(grafo["juegos"]) if p[i] > 0 and j["id"] not in dados}
    return [grafo["juegos"][i]["id"] for i in ordenar(grafo, puntos, cuantos)]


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


def intervalo(valores, azar, remuestras):
    """Media e intervalo del 95 % por remuestreo de usuarios."""
    n = len(valores)
    medias = sorted(sum(valores[int(azar.random() * n)] for _ in range(n)) / n for _ in range(remuestras))
    return {"media": round(sum(valores) / n, 4), "bajo": round(medias[int(0.025 * remuestras)], 4),
            "alto": round(medias[int(0.975 * remuestras) - 1], 4)}


def _sin_contexto(grafo):
    fuera = {len(grafo["juegos"]) + i for i, (tipo, _) in enumerate(grafo["claves"])
             if tipo in ("plataforma", "decada")}
    vecinos = [[] if n in fuera else [(j, w) for j, w in v if j not in fuera] for n, v in enumerate(grafo["vecinos"])]
    return {**grafo, "vecinos": vecinos}


def _rareza_al_cuadrado(grafo):
    return {**grafo, "vecinos": [[(j, w * w) for j, w in v] for v in grafo["vecinos"]]}


VARIANTES = {"sin plataforma ni década": _sin_contexto, "rareza al cuadrado": _rareza_al_cuadrado}


def _sugeridos(grafo, dados, k):
    try:
        return [r["id"] for r in recomendar(grafo, dados, cuantos=k)]
    except ErrorAtajo:
        return []


def _diferencias(propios, otros, resumen):
    return {x: resumen([a - b for a, b in zip(propios[x], otros[x])]) for x in METRICAS}


def _resumidor(semilla, remuestras):
    azar = random.Random(semilla)
    estado = azar.getstate()

    def resumen(valores):
        azar.setstate(estado)
        return intervalo(valores, azar, remuestras)

    return resumen


def probar_variantes(grafo, semilla, usuarios, por_usuario=8, ocultos=3, k=10, remuestras=2000):
    """Diferencia de cada variante contra el producto, en usuarios de validación distintos de los de prueba."""
    resumen = _resumidor(semilla, remuestras)
    salida = {nombre: {} for nombre in VARIANTES}
    for escenario, exponente in ESCENARIOS.items():
        *_, casos = _casos(grafo, semilla, usuarios, por_usuario, ocultos, exponente)
        valores = {}
        for nombre, variante in {"": lambda g: g, **VARIANTES}.items():
            cambiado = variante(grafo)
            filas = [evaluar(_sugeridos(cambiado, dados, k), escondidos, k) for dados, escondidos in casos]
            valores[nombre] = {x: [f[x] for f in filas] for x in METRICAS}
        for nombre in VARIANTES:
            salida[nombre][escenario] = _diferencias(valores[nombre], valores[""], resumen)
    return [{"nombre": nombre, "mejora": mejora(datos), "escenarios": datos} for nombre, datos in salida.items()]


def mejora(escenarios):
    """Una variante se adopta si su NDCG sube con el intervalo sobre cero en algún escenario y no baja en ninguno."""
    ndcgs = [e["ndcg"] for e in escenarios.values()]
    return any(d["bajo"] > 0 for d in ndcgs) and not any(d["alto"] < 0 for d in ndcgs)


def _comparar(grafo, semilla, usuarios, entrenamiento, por_usuario, ocultos, k, remuestras, exponente):
    azar, popular, gustos, casos = _casos(grafo, semilla, usuarios, por_usuario, ocultos, exponente)
    juegos = grafo["juegos"]
    votos = {j["id"]: 0 for j in juegos}
    for _ in range(entrenamiento):
        for id in usuario(grafo, azar, popular, gustos, por_usuario):
            votos[id] += 1
    populares = sorted(votos, key=lambda id: (-votos[id], id))
    resultados = {m: {x: [] for x in METRICAS} for m in METODOS}
    for dados, escondidos in casos:
        resto = [j["id"] for j in juegos if j["id"] not in dados]
        listas = {
            "atajo": _sugeridos(grafo, dados, k),
            "popularidad": [id for id in populares if id not in dados],
            "pagerank": por_pagerank(grafo, dados, k),
            "azar": sorted(resto, key=lambda _: azar.random()),
        }
        for metodo, lista in listas.items():
            for metrica, valor in evaluar(lista, escondidos, k).items():
                resultados[metodo][metrica].append(valor)
    resumen = _resumidor(semilla, remuestras)

    return {
        "metodos": {m: {x: resumen(v) for x, v in r.items()} for m, r in resultados.items()},
        "diferencias": {m: _diferencias(resultados["atajo"], resultados[m], resumen) for m in METODOS if m != "atajo"},
    }


def medir(juegos, semilla=SEMILLA, usuarios=500, entrenamiento=2000, por_usuario=8, ocultos=3, k=10,
          remuestras=2000, validacion=500):
    """Compara atajo con popularidad, PageRank y azar, con y sin sesgo a lo popular."""
    if min(usuarios, entrenamiento, ocultos, k, remuestras, validacion) < 1 or not ocultos < por_usuario <= len(juegos):
        raise ErrorAtajo("Para medir, las cantidades deben ser positivas y 0 < ocultos < por_usuario ≤ juegos.")
    grafo = construir_grafo(juegos)
    comunes = (grafo, semilla, usuarios, entrenamiento, por_usuario, ocultos, k, remuestras)
    return {
        "parametros": {"semilla": semilla, "usuarios": usuarios, "entrenamiento": entrenamiento,
                       "por_usuario": por_usuario, "ocultos": ocultos, "k": k, "remuestras": remuestras,
                       "juegos": len(juegos), "validacion": validacion},
        "escenarios": {nombre: _comparar(*comunes, exponente) for nombre, exponente in ESCENARIOS.items()},
        "variantes": probar_variantes(grafo, semilla + 1, validacion, por_usuario, ocultos, k, remuestras),
    }
