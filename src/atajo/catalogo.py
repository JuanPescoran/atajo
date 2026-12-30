import json
from pathlib import Path

from atajo import ErrorAtajo
from atajo.texto import normalizar, sin_anio

RUTA = Path(__file__).resolve().parents[2] / "datos" / "catalogo.json"
LISTAS = ("estudio", "editor", "plataforma", "fuente")


def validar(juegos):
    """Comprueba la forma del catálogo y devuelve la misma lista; el mensaje de error nombra la fila y el dato."""
    if not isinstance(juegos, list) or not juegos:
        raise ErrorAtajo("El catálogo debe traer una lista «juegos» con al menos un juego.")
    ids, nombres = set(), set()
    for n, juego in enumerate(juegos, 1):
        if not isinstance(juego, dict):
            raise ErrorAtajo(f"Fila {n}: debe ser un objeto con los datos de un juego.")
        for campo in ("id", "juego"):
            if not isinstance(juego.get(campo), str) or not juego[campo].strip():
                raise ErrorAtajo(f"Fila {n}: falta «{campo}»; escribe un texto no vacío.")
        donde = f"Fila {n} ({juego['juego']})"
        anio = juego.get("anio")
        if anio is not None and (type(anio) is not int or not 1950 <= anio <= 2100):
            raise ErrorAtajo(f"{donde}: «anio» debe ser un entero entre 1950 y 2100, o null; llegó {anio!r}.")
        for campo in ("genero", "saga"):
            if not isinstance(juego.get(campo), str):
                raise ErrorAtajo(f"{donde}: «{campo}» debe ser un texto; déjalo vacío si no se sabe.")
        for campo in LISTAS:
            valor = juego.get(campo)
            if not isinstance(valor, list) or not all(isinstance(v, str) and v for v in valor):
                raise ErrorAtajo(f"{donde}: «{campo}» debe ser una lista de textos; usa [] si no se sabe.")
        if not juego["fuente"]:
            raise ErrorAtajo(f"{donde}: falta «fuente»; pon la dirección de donde salió el dato.")
        nombre = normalizar(juego["juego"])
        if juego["id"] in ids or nombre in nombres:
            raise ErrorAtajo(f"{donde}: está repetido; deja una sola fila con ese nombre e id.")
        ids.add(juego["id"])
        nombres.add(nombre)
    bases = {}
    for juego in juegos:
        bases.setdefault(normalizar(sin_anio(juego["juego"])), []).append(juego["juego"])
    for titulos in bases.values():
        if len(titulos) > 1 and any(sin_anio(t) == t for t in titulos):
            raise ErrorAtajo(f"Hay homónimos ({', '.join(titulos)}): pon el año entre paréntesis en cada uno.")
    return juegos


def leer(ruta=RUTA):
    """Lee y valida un catálogo en JSON."""
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise ErrorAtajo(f"No pude abrir el catálogo {ruta}: {error.strerror}. Revisa la ruta.") from error
    except (ValueError, RecursionError) as error:
        raise ErrorAtajo(f"El catálogo {ruta} no es un JSON en UTF-8 válido: {error}.") from error
    return validar(datos.get("juegos") if isinstance(datos, dict) else None)
