import re
import unicodedata

from atajo import ErrorAtajo

ROMANOS = {
    "i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8",
    "ix": "9", "x": "10", "xi": "11", "xii": "12", "xiii": "13", "xiv": "14", "xv": "15",
}


def normalizar(texto):
    """Minúsculas, sin tildes ni signos y con los números romanos como cifras."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    junto = re.sub(r"[.'’]", "", sin_tildes.lower())
    palabras = "".join(c if c.isalnum() else " " for c in junto).split()
    return " ".join(ROMANOS.get(p, p) for p in palabras)


def sin_anio(titulo):
    """El título sin el año o el AppID entre paréntesis que distingue a dos juegos homónimos."""
    return re.sub(r" \((?:(?:19|20)\d\d|AppID \d+)\)$", "", titulo)


def a_un_error(a, b):
    """Dice si dos textos difieren en a lo más una tecla: cambiada, de más, de menos o dos invertidas."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        invertidas = a[i + 2:] == b[i + 2:] and a[i:i + 2] == b[i:i + 2][::-1]
        return a[i + 1:] == b[i + 1:] or invertidas
    largo, corto = (a, b) if len(a) > len(b) else (b, a)
    return largo[i + 1:] == corto[i:]


def _numeros(texto):
    return sorted(p for p in texto.split() if p.isdigit())


def buscar(juegos, consulta):
    """Devuelve los juegos que calzan con la consulta: ninguno, uno o varios entre los que preguntar."""
    if not isinstance(consulta, str) or not normalizar(consulta):
        raise ErrorAtajo("Escribe el nombre de un juego; llegó un texto vacío.")
    q = normalizar(consulta)
    nombres = [((normalizar(j["juego"]), normalizar(sin_anio(j["juego"]))), j) for j in juegos]
    exactos = [j for formas, j in nombres if q in formas]
    if exactos:
        return exactos
    if len(q) >= 4:
        parecidos = [j for formas, j in nombres if any(_numeros(n) == _numeros(q) and a_un_error(q, n) for n in formas)]
        if parecidos:
            return parecidos
    if len(q) >= 3:
        return [j for (n, _), j in nombres if f" {q} " in f" {n} "]
    return []
