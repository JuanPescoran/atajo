import json
from pathlib import Path

from atajo import ErrorAtajo
from atajo.texto import normalizar

RUTA = Path(__file__).resolve().parents[2] / "datos" / "catalogo.json"
CAMPOS = ("id", "juego", "anio", "estudio", "editor", "genero", "etiqueta", "resenas")
CON_VOCABULARIO = ("genero", "etiqueta")


def validar(juegos):
    """Comprueba la forma del catálogo y devuelve la misma lista; el mensaje de error nombra la fila y el dato."""
    if not isinstance(juegos, list) or not juegos:
        raise ErrorAtajo("El catálogo debe traer al menos un juego.")
    ids, nombres = set(), set()
    for n, juego in enumerate(juegos, 1):
        for campo in ("id", "juego"):
            if not isinstance(juego.get(campo), str) or not juego[campo].strip():
                raise ErrorAtajo(f"Fila {n}: falta «{campo}»; escribe un texto no vacío.")
        donde = f"Fila {n} ({juego['juego']})"
        anio = juego.get("anio")
        if anio is not None and (type(anio) is not int or not 1950 <= anio <= 2100):
            raise ErrorAtajo(f"{donde}: «anio» debe ser un entero entre 1950 y 2100, o null; llegó {anio!r}.")
        if type(juego.get("resenas")) is not int or juego["resenas"] < 0:
            raise ErrorAtajo(f"{donde}: «resenas» debe ser un entero de 0 en adelante.")
        for campo in ("estudio", "editor", *CON_VOCABULARIO):
            valor = juego.get(campo)
            if not isinstance(valor, list) or not all(isinstance(v, str) and v for v in valor):
                raise ErrorAtajo(f"{donde}: «{campo}» debe ser una lista de textos; usa [] si no se sabe.")
        nombre = normalizar(juego["juego"])
        if juego["id"] in ids or nombre in nombres:
            raise ErrorAtajo(f"{donde}: está repetido; deja una sola fila con ese nombre e id.")
        ids.add(juego["id"])
        nombres.add(nombre)
    return juegos


def escribir(juegos, ruta=RUTA):
    """Guarda el catálogo compacto: géneros y etiquetas como posiciones de una lista, una fila por línea."""
    listas = {c: sorted({v for j in juegos for v in j[c]}) for c in CON_VOCABULARIO}
    lugar = {c: {v: i for i, v in enumerate(lista)} for c, lista in listas.items()}

    def texto(valor):
        return json.dumps(valor, ensure_ascii=False, separators=(",", ":"))

    cuerpo = ",\n".join(texto([[lugar[c][v] for v in j[c]] if c in lugar else j[c] for c in CAMPOS]) for j in juegos)
    cabeza = "".join(f'"{c}":{texto(lista)},\n' for c, lista in listas.items())
    Path(ruta).write_text(f'{{{cabeza}"juegos":[\n{cuerpo}\n]}}\n', encoding="utf-8", newline="\n")


def leer(ruta=RUTA):
    """Lee y valida un catálogo en JSON."""
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise ErrorAtajo(f"No pude abrir el catálogo {ruta}: {error.strerror}. Ármalo con «atajo traer».") from error
    except (ValueError, RecursionError) as error:
        raise ErrorAtajo(f"El catálogo {ruta} no es un JSON en UTF-8 válido: {error}.") from error
    try:
        juegos = [dict(zip(CAMPOS, fila, strict=True)) for fila in datos["juegos"]]
        for juego in juegos:
            for campo in CON_VOCABULARIO:
                juego[campo] = [datos[campo][i] for i in juego[campo]]
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ErrorAtajo(f"El catálogo {ruta} no tiene la forma que escribe «atajo traer»; vuelve a armarlo.") from error
    return validar(juegos)
