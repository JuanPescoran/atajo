import math
import random

from atajo import ErrorAtajo
from atajo.nucleo import construir_grafo, ordenar, puntuar

SEMILLAS = tuple(range(2026, 2046))
SEMILLAS_VALIDACION = tuple(range(3026, 3046))
ALFA = 0.85
TOLERANCIA = 1e-12
MAX_VUELTAS = 1000
METODOS = ("atajo", "popularidad", "pagerank", "azar")
METRICAS = ("recall", "ndcg")
CONTEXTO = ("plataforma", "decada")
ESCENARIOS = {"con_sesgo": (1.0, ()), "sin_sesgo": (0.0, ()),
              "con_sesgo_sin_contexto": (1.0, CONTEXTO), "sin_sesgo_sin_contexto": (0.0, CONTEXTO)}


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


def rankeadores(grafo):
    """Dos funciones (dados, k) -> ids: el coseno del producto y PageRank, calculando cada semilla una sola vez.

    Sirve porque los dos puntajes son la suma de lo que da cada juego elegido por separado."""
    parecidos, masas = {}, {}
    juegos = grafo["juegos"]

    def coseno(id):
        if id not in parecidos:
            parecidos[id] = {i: sum(t[2] for t in filas) for i, filas in puntuar(grafo, [id]).items()}
        return parecidos[id]

    def masa(id):
        if id not in masas:
            semilla = [0.0] * len(grafo["vecinos"])
            semilla[grafo["posicion"][id]] = 1.0
            p = pagerank(grafo["vecinos"], semilla)
            masas[id] = {i: p[i] for i in range(len(juegos)) if p[i] > 0}
        return masas[id]

    def ranquear(de_cada_uno):
        def sugerir(dados, k):
            puntos = {}
            for id in dados:
                for i, valor in de_cada_uno(id).items():
                    puntos[i] = puntos.get(i, 0.0) + valor
            for id in dados:
                puntos.pop(grafo["posicion"][id], None)
            return [juegos[i]["id"] for i in ordenar(grafo, puntos, k)]

        return sugerir

    return ranquear(coseno), ranquear(masa)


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


def mundo(grafo, azar, exponente=1.0, sin=()):
    """Popularidad sembrada (ley de Zipf sobre un orden al azar) y atributos que sirven de gusto, salvo los de `sin`."""
    cuantos = len(grafo["juegos"])
    orden = sorted(range(cuantos), key=lambda _: azar.random())
    popular = [0.0] * cuantos
    for puesto, i in enumerate(orden, 1):
        popular[i] = 1 / puesto ** exponente
    gustos = [a for a in range(cuantos, len(grafo["vecinos"]))
              if len(grafo["vecinos"][a]) >= 5 and grafo["claves"][a - cuantos][0] not in sin]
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


def casos_de(grafo, semilla, usuarios, por_usuario, ocultos, exponente, sin=()):
    """Usuarios de una semilla: el azar, su mundo y, por cada uno, los juegos dados y los ocultos."""
    azar = random.Random(semilla)
    popular, gustos = mundo(grafo, azar, exponente, sin)
    casos = []
    for _ in range(usuarios):
        suyos = usuario(grafo, azar, popular, gustos, por_usuario)
        suyos.sort(key=lambda _: azar.random())
        casos.append((suyos[ocultos:], set(suyos[:ocultos])))
    return azar, popular, gustos, casos


def resumir(valores):
    """Media entre semillas y el intervalo que va de la peor a la mejor."""
    return {"media": round(math.fsum(valores) / len(valores), 4), "bajo": round(min(valores), 4),
            "alto": round(max(valores), 4)}


def victorias(por_semilla):
    """En cuántas semillas cada método queda por encima de cada otro; un empate no cuenta."""
    metodos = list(por_semilla[0])
    return {a: {b: {x: sum(s[a][x] - s[b][x] > 1e-9 for s in por_semilla) for x in METRICAS} for b in metodos if b != a}
            for a in metodos}


def _promedios(casos, sugerir, k):
    filas = [evaluar(sugerir(dados, k), escondidos, k) for dados, escondidos in casos]
    return {x: math.fsum(f[x] for f in filas) / len(filas) for x in METRICAS}


def _sin_contexto(grafo):
    fuera = {len(grafo["juegos"]) + i for i, (tipo, _) in enumerate(grafo["claves"])
             if tipo in ("plataforma", "decada")}
    vecinos = [[] if n in fuera else [(j, w) for j, w in v if j not in fuera] for n, v in enumerate(grafo["vecinos"])]
    return {**grafo, "vecinos": vecinos}


def _rareza_al_cuadrado(grafo):
    return {**grafo, "vecinos": [[(j, w * w) for j, w in v] for v in grafo["vecinos"]]}


VARIANTES = {"sin plataforma ni década": _sin_contexto, "rareza al cuadrado": _rareza_al_cuadrado}


def probar_variantes(grafo, semillas, usuarios, por_usuario=8, ocultos=3, k=10):
    """Diferencia de cada variante contra el producto, con semillas que la medición no usa."""
    ordenadores = {nombre: rankeadores(variante(grafo))[0] for nombre, variante in VARIANTES.items()}
    base = rankeadores(grafo)[0]
    salida = {nombre: {} for nombre in VARIANTES}
    for escenario in ("con_sesgo", "sin_sesgo"):
        exponente, sin = ESCENARIOS[escenario]
        diferencias = {nombre: [] for nombre in VARIANTES}
        for semilla in semillas:
            *_, casos = casos_de(grafo, semilla, usuarios, por_usuario, ocultos, exponente, sin)
            referencia = _promedios(casos, base, k)
            for nombre, sugerir in ordenadores.items():
                propios = _promedios(casos, sugerir, k)
                diferencias[nombre].append({x: propios[x] - referencia[x] for x in METRICAS})
        for nombre, filas in diferencias.items():
            salida[nombre][escenario] = {
                x: {**resumir([f[x] for f in filas]), "victorias": sum(f[x] > 1e-9 for f in filas)} for x in METRICAS}
    return [{"nombre": nombre, "mejora": mejora(datos), "escenarios": datos} for nombre, datos in salida.items()]


def mejora(escenarios):
    """Una variante se adopta si su NDCG sube en todas las semillas de algún escenario y en ninguno baja en todas."""
    ndcgs = [e["ndcg"] for e in escenarios.values()]
    return any(d["bajo"] > 0 for d in ndcgs) and not any(d["alto"] < 0 for d in ndcgs)


def _comparar(grafo, ordenadores, semilla, usuarios, entrenamiento, por_usuario, ocultos, k, exponente, sin):
    azar, popular, gustos, casos = casos_de(grafo, semilla, usuarios, por_usuario, ocultos, exponente, sin)
    ids = [j["id"] for j in grafo["juegos"]]
    votos = dict.fromkeys(ids, 0)
    for _ in range(entrenamiento):
        for id in usuario(grafo, azar, popular, gustos, por_usuario):
            votos[id] += 1
    populares = sorted(votos, key=lambda id: (-votos[id], id))
    metodos = {
        "atajo": ordenadores[0],
        "popularidad": lambda dados, k: [id for id in populares if id not in dados][:k],
        "pagerank": ordenadores[1],
        "azar": lambda dados, k: sorted((i for i in ids if i not in dados), key=lambda _: azar.random())[:k],
    }
    return {m: _promedios(casos, metodos[m], k) for m in METODOS}


def medir(juegos, semillas=SEMILLAS, usuarios=500, entrenamiento=2000, por_usuario=8, ocultos=3, k=10,
          semillas_validacion=SEMILLAS_VALIDACION):
    """Compara atajo con popularidad, PageRank y azar en cuatro escenarios y con varias semillas."""
    if min(usuarios, entrenamiento, ocultos, k) < 1 or not ocultos < por_usuario <= len(juegos):
        raise ErrorAtajo("Para medir, las cantidades deben ser positivas y 0 < ocultos < por_usuario ≤ juegos.")
    if not semillas or not semillas_validacion:
        raise ErrorAtajo("Para medir hacen falta semillas de prueba y semillas de validación.")
    grafo = construir_grafo(juegos)
    ordenadores = rankeadores(grafo)
    escenarios = {}
    for nombre, (exponente, sin) in ESCENARIOS.items():
        filas = [_comparar(grafo, ordenadores, s, usuarios, entrenamiento, por_usuario, ocultos, k, exponente, sin)
                 for s in semillas]
        escenarios[nombre] = {
            "metodos": {m: {x: resumir([f[m][x] for f in filas]) for x in METRICAS} for m in METODOS},
            "victorias": victorias(filas),
        }
    return {
        "parametros": {"semillas": list(semillas), "semillas_validacion": list(semillas_validacion),
                       "usuarios": usuarios, "entrenamiento": entrenamiento, "por_usuario": por_usuario,
                       "ocultos": ocultos, "k": k, "juegos": len(juegos)},
        "escenarios": escenarios,
        "variantes": probar_variantes(grafo, semillas_validacion, usuarios, por_usuario, ocultos, k),
    }
