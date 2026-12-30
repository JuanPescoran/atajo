import csv
import hashlib
import json
import re
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

from atajo import ErrorAtajo
from atajo.catalogo import RUTA, escribir, validar
from atajo.texto import normalizar

PAGINA = "https://huggingface.co/datasets/FronkonGames/steam-games-dataset"
VERSION = "f977f06c8474ae16a21f9f70cab2247c926738d8"
DIRECCION = f"{PAGINA}/resolve/{VERSION}/games.csv"
SHA256 = "ed7af9b3a8f73561fa327a03ba719abb165fe36dd920ed28a33e40ebc03d10c2"
ETIQUETAS = RUTA.parent / "etiquetas.json"
CUANTOS = 3000
MAXIMO_ETIQUETAS = 10
MAXIMO_BYTES = 900_000
COLUMNAS = ("AppID", "Name", "Release date", "Positive", "Negative", "Developers", "Publishers", "Genres", "Tags",
            "Content descriptors")
DESCRIPTORES_ADULTOS = {"3", "4"}
ETIQUETAS_ADULTOS = {"Hentai", "NSFW"}
ETIQUETAS_CALLADAS = {"Sexual Content", "Nudity", "Mature"}
NO_SON_JUEGOS = {"Utilities", "Audio Production", "Video Production", "Design & Illustration", "Photo Editing",
                 "Animation & Modeling", "Web Publishing", "Software Training", "Game Development"}
_SEPARADOR = re.compile(r",(?!\s*(?:Inc|INC|LLC|L\.L\.C|Ltd|LTD|Co|S\.A|GmbH|Limited)\b)")


def descargar(destino, direccion=DIRECCION, abrir=urllib.request.urlopen):
    """Baja un archivo grande por partes; solo deja `destino` si llegó completo."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    pedido = urllib.request.Request(direccion, headers={"User-Agent": "atajo/0.2"})
    try:
        with abrir(pedido, timeout=120) as respuesta, open(parcial, "wb") as salida:
            while trozo := respuesta.read(1 << 20):
                salida.write(trozo)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        parcial.unlink(missing_ok=True)
        raise ErrorAtajo(f"No pude bajar {direccion}: {error}. Bájalo a mano y pásalo con «--csv».") from error
    parcial.replace(destino)
    return destino


def huella(ruta):
    """SHA-256 de un archivo."""
    with open(ruta, "rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def bajar(destino, abrir=urllib.request.urlopen, sha256=SHA256):
    """Deja en `destino` la versión fijada del CSV; si ya estaba, no la baja otra vez."""
    destino = Path(destino)
    if not (destino.exists() and huella(destino) == sha256):
        descargar(destino, DIRECCION, abrir)
    if huella(destino) != sha256:
        destino.unlink()
        raise ErrorAtajo(f"Lo que bajó de {DIRECCION} no es la versión fijada (SHA-256 distinto); prueba otra vez.")
    return destino


def _lista(texto, separador=re.compile(",")):
    return list(dict.fromkeys(p.strip() for p in separador.split(texto) if p.strip()))


def _entero(fila, campo, numero):
    valor = fila[campo].strip()
    if valor and not valor.isdecimal():
        raise ErrorAtajo(f"Fila {numero} del CSV: «{campo}» debe ser un entero; llegó «{valor[:40]}».")
    return int(valor or 0)


def filas(ruta):
    """Juegos del CSV de Steam: sin contenido para adultos, sin programas y sin filas sin nombre o sin reseñas."""
    csv.field_size_limit(10**9)
    try:
        with open(ruta, encoding="utf-8-sig", errors="replace", newline="") as archivo:
            lector = csv.reader(archivo)
            cabecera = next(lector, [])
            if faltan := [c for c in COLUMNAS if c not in cabecera]:
                raise ErrorAtajo(f"Al CSV {ruta} le faltan columnas: {', '.join(faltan)}. Usa el games.csv de {PAGINA}.")
            lugar = {c: cabecera.index(c) for c in COLUMNAS}
            for numero, valores in enumerate(lector, 2):
                if len(valores) != len(cabecera):
                    raise ErrorAtajo(f"Fila {numero} del CSV: trae {len(valores)} columnas y la cabecera "
                                     f"{len(cabecera)}; el archivo está cortado o mal armado.")
                fila = {c: valores[i] for c, i in lugar.items()}
                resenas = _entero(fila, "Positive", numero) + _entero(fila, "Negative", numero)
                etiquetas = _lista(fila["Tags"])
                adulto = (DESCRIPTORES_ADULTOS & set(re.findall(r"\d+", fila["Content descriptors"]))
                          or ETIQUETAS_ADULTOS & set(etiquetas[:MAXIMO_ETIQUETAS]))
                generos = _lista(fila["Genres"])
                if adulto or NO_SON_JUEGOS & set(generos) or not resenas or not normalizar(fila["Name"]):
                    continue
                etiquetas = [e for e in etiquetas if e not in ETIQUETAS_CALLADAS]
                anio = re.search(r"\b(?:19[5-9]\d|20\d\d)\b", fila["Release date"])
                yield {"id": fila["AppID"].strip(), "juego": " ".join(re.sub("[™®©]", "", fila["Name"]).split()),
                       "anio": int(anio[0]) if anio else None, "estudio": _lista(fila["Developers"], _SEPARADOR),
                       "editor": _lista(fila["Publishers"], _SEPARADOR), "genero": generos,
                       "etiqueta": etiquetas[:MAXIMO_ETIQUETAS], "resenas": resenas}
    except OSError as error:
        raise ErrorAtajo(f"No pude abrir el CSV {ruta}: {error.strerror}. Revisa la ruta.") from error


def traducir(juegos, tabla=ETIQUETAS):
    """Pone en español los géneros y etiquetas que están en la tabla; los demás quedan igual."""
    nombres = json.loads(Path(tabla).read_text(encoding="utf-8"))
    return [{**j, **{c: list(dict.fromkeys(nombres.get(v, v) for v in j[c])) for c in ("genero", "etiqueta")}}
            for j in juegos]


def distinguir(juegos):
    """Agrega el año, y si no basta el AppID, a los juegos que comparten nombre."""
    def con(juego, sufijo):
        return {**juego, "juego": f"{juego['juego']} ({sufijo})"}

    iguales = Counter(normalizar(j["juego"]) for j in juegos)
    nuevos = [con(j, j["anio"]) if iguales[normalizar(j["juego"])] > 1 and j["anio"] else j for j in juegos]
    quedan = Counter(normalizar(j["juego"]) for j in nuevos)
    return [con(j, f"AppID {j['id']}") if quedan[normalizar(j["juego"])] > 1 else j for j in nuevos]


def armar(ruta, cuantos=CUANTOS, tabla=ETIQUETAS):
    """Las filas del catálogo: los `cuantos` juegos con más reseñas."""
    mejores = sorted(filas(ruta), key=lambda j: (-j["resenas"], j["id"]))[:cuantos]
    if not mejores:
        raise ErrorAtajo(f"El CSV {ruta} no deja ningún juego con nombre y reseñas.")
    return validar(traducir(distinguir(mejores), tabla))


def traer(ruta, salida, fecha, origen, cuantos=CUANTOS):
    """Arma el catálogo y deja al lado FUENTE.md con la fecha, el origen, la huella y las filas."""
    salida = Path(salida)
    juegos = armar(ruta, cuantos)
    salida.parent.mkdir(parents=True, exist_ok=True)
    escribir(juegos, salida)
    if (peso := salida.stat().st_size) >= MAXIMO_BYTES:
        salida.unlink()
        raise ErrorAtajo(f"El catálogo pesa {peso} bytes y el tope es {MAXIMO_BYTES}; pide menos con «--cuantos».")
    (salida.parent / "FUENTE.md").write_text(
        "# De dónde sale el catálogo\n\n"
        f"«Steam Games Dataset» de FronkonGames ({PAGINA}), licencia MIT según su página.\n\n"
        "| Dato | Valor |\n|---|---|\n"
        f"| Fecha | {fecha.isoformat()} |\n| Origen del CSV | {origen} |\n| SHA-256 del CSV | {huella(ruta)} |\n"
        f"| Filas en el catálogo | {len(juegos)} |\n", encoding="utf-8", newline="\n")
    return juegos
