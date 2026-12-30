import csv
import shutil
import urllib.request
from pathlib import Path

from atajo import ErrorAtajo
from atajo.steam import descargar, huella
from atajo.texto import normalizar

COMMIT = "5c5e7995a69674ffee307ac79a228247be4d1926"
DIRECCION = f"https://raw.githubusercontent.com/jessanrendell/steam/{COMMIT}/steam-200k.csv"
SHA256 = "bfa7e698bd8227ae7e836b63812af841cca1be932b063f133c173ad4e4200443"
CACHE = Path(".cache")


def bajar(destino, desde=None, abrir=urllib.request.urlopen, sha256=SHA256):
    """Deja steam-200k.csv en `destino`, bajado o copiado de `desde`, y comprueba que sea el archivo fijado."""
    destino = Path(destino)
    if desde is None:
        descargar(destino, DIRECCION, abrir)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copyfile(desde, destino)
        except OSError as error:
            raise ErrorAtajo(f"No pude copiar {desde}: {error.strerror}. Revisa la ruta.") from error
    if huella(destino) != sha256:
        destino.unlink()
        raise ErrorAtajo(f"El archivo no es el steam-200k.csv del commit {COMMIT[:7]} (SHA-256 distinto); "
                         "descárgalo de nuevo desde esa versión.")
    return destino


def leer(ruta, horas=1.0):
    """Por persona, los nombres normalizados de los juegos que jugó `horas` o más."""
    personas = {}
    try:
        with open(ruta, encoding="utf-8-sig", errors="replace", newline="") as archivo:
            for numero, fila in enumerate(csv.reader(archivo), 1):
                if fila[:2] == ["user_id", "game_title"]:
                    continue
                try:
                    persona, juego, accion, valor = fila[:4]
                    jugado = accion == "play" and float(valor) >= horas
                except ValueError as error:
                    raise ErrorAtajo(f"Fila {numero} de {ruta}: se esperaba persona, juego, acción y horas.") from error
                if jugado and (nombre := normalizar(juego)):
                    personas.setdefault(persona, set()).add(nombre)
    except OSError as error:
        raise ErrorAtajo(f"No pude abrir {ruta}: {error.strerror}. Corre antes «atajo jugadores».") from error
    if not personas:
        raise ErrorAtajo(f"{ruta} no trae ninguna partida de {horas:g} horas o más.")
    return personas
