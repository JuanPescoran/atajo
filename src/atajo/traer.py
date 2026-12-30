import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

from atajo import ErrorAtajo
from atajo.catalogo import validar
from atajo.texto import normalizar, sin_anio

SERVICIO = "https://query.wikidata.org/sparql"
AGENTE = "atajo/0.1 (recomendador de juegos; armado manual de catalogo)"
REINTENTABLES = {429, 500, 502, 503, 504}
CAMPOS = {"genero": "P136", "estudio": "P178", "editor": "P123", "saga": "P179", "plataforma": "P400"}


def consulta(limite, desde, enlaces=20):
    """Consulta SPARQL de una página de videojuegos (Q7889) con artículo en `enlaces` wikis o más."""
    etiquetas = "\n".join(
        f"  OPTIONAL {{ ?juego wdt:{p} ?{c} .\n"
        f"    OPTIONAL {{ ?{c} rdfs:label ?{c}Es . FILTER(LANG(?{c}Es) = \"es\") }}\n"
        f"    OPTIONAL {{ ?{c} rdfs:label ?{c}En . FILTER(LANG(?{c}En) = \"en\") }} }}"
        for c, p in CAMPOS.items())
    grupos = " ".join(
        f"(GROUP_CONCAT(DISTINCT COALESCE(?{c}Es, ?{c}En); separator=\"|\") AS ?{c}s)" for c in CAMPOS)
    return f"""SELECT ?juego (SAMPLE(?es) AS ?nombreEs) (SAMPLE(?en) AS ?nombreEn) (MIN(YEAR(?fecha)) AS ?anio) {grupos}
WHERE {{
  {{ SELECT ?juego WHERE {{ ?juego wdt:P31 wd:Q7889 ; wikibase:sitelinks ?n . FILTER(?n >= {enlaces}) }}
    ORDER BY ?juego LIMIT {limite} OFFSET {desde} }}
  OPTIONAL {{ ?juego rdfs:label ?es . FILTER(LANG(?es) = "es") }}
  OPTIONAL {{ ?juego rdfs:label ?en . FILTER(LANG(?en) = "en") }}
  OPTIONAL {{ ?juego wdt:P577 ?fecha }}
{etiquetas}
}}
GROUP BY ?juego
ORDER BY ?juego"""


def _enviar(pedido):
    with urllib.request.urlopen(pedido, timeout=90) as respuesta:
        return respuesta.read()


def pedir(texto, enviar=_enviar, esperar=time.sleep, intentos=4):
    """Manda una consulta y devuelve sus filas; reintenta si el servicio está ocupado."""
    pedido = urllib.request.Request(
        f"{SERVICIO}?{urllib.parse.urlencode({'query': texto, 'format': 'json'})}",
        headers={"User-Agent": AGENTE, "Accept": "application/sparql-results+json"})
    for intento in range(1, intentos + 1):
        try:
            return json.loads(enviar(pedido))["results"]["bindings"]
        except urllib.error.HTTPError as error:
            if error.code not in REINTENTABLES or intento == intentos:
                raise ErrorAtajo(f"Wikidata respondió {error.code}; vuelve a intentarlo más tarde.") from error
            pausa = error.headers.get("Retry-After", "") if error.headers else ""
            esperar(int(pausa) if pausa.isdigit() else 10 * intento)
        except (urllib.error.URLError, TimeoutError) as error:
            if intento == intentos:
                raise ErrorAtajo("No pude llegar a Wikidata; revisa la conexión a internet.") from error
            esperar(10 * intento)
        except (ValueError, KeyError, TypeError) as error:
            raise ErrorAtajo("Wikidata no devolvió el JSON esperado (results.bindings).") from error


def _valor(fila, campo):
    return fila.get(campo, {}).get("value", "")


def _nombre(fila):
    return (_valor(fila, "nombreEs") or _valor(fila, "nombreEn")).strip()


def convertir(filas):
    """Pasa las filas de Wikidata a filas del catálogo; los homónimos se distinguen por año y, si no, por su Q."""
    unicas = {_valor(f, "juego"): f for f in filas if _valor(f, "juego") and normalizar(sin_anio(_nombre(f)))}
    cuantos = Counter(normalizar(sin_anio(_nombre(f))) for f in unicas.values())
    juegos, nombres = [], set()
    for url, fila in unicas.items():
        nombre, clave = _nombre(fila), url.rsplit("/", 1)[-1]
        anio = _valor(fila, "anio")
        anio = int(anio) if anio.isdigit() and 1950 <= int(anio) <= 2100 else None
        if cuantos[normalizar(sin_anio(nombre))] > 1:
            nombre, base = f"{sin_anio(nombre)} ({anio or clave})", sin_anio(nombre)
            if normalizar(nombre) in nombres:
                nombre = f"{base} ({anio}, {clave})"
        nombres.add(normalizar(nombre))
        listas = {c: sorted(v for v in _valor(fila, f"{c}s").split("|") if v) for c in CAMPOS}
        juegos.append({
            "id": clave, "juego": nombre, "anio": anio,
            "genero": listas["genero"][0] if listas["genero"] else "", "estudio": listas["estudio"],
            "editor": listas["editor"], "saga": listas["saga"][0] if listas["saga"] else "",
            "plataforma": listas["plataforma"], "fuente": [url],
        })
    return juegos


def traer(paginas=20, tamano=500, pausa=5, enviar=_enviar, esperar=time.sleep):
    """Recorre las páginas hasta que una venga incompleta o se llegue a `paginas`."""
    if min(paginas, tamano) < 1 or pausa < 0:
        raise ErrorAtajo("«paginas» y «tamano» deben ser de 1 en adelante, y «pausa» no puede ser negativa.")
    filas = []
    for pagina in range(paginas):
        if pagina:
            esperar(pausa)
        nuevas = pedir(consulta(tamano, pagina * tamano), enviar, esperar)
        filas += nuevas
        if len(nuevas) < tamano:
            break
    return validar(convertir(filas))
