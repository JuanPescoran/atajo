import csv
import json
import re
from pathlib import Path

from atajo import ErrorAtajo
from atajo.catalogo import RUTA, validar
from atajo.texto import normalizar

CRUDO = RUTA.parent / "crudo"
SAGAS_DE_TITULO = ("BioShock", "Burnout", "Donkey Kong", "Pac-Man")
URL_MEJORES = "https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best"
URL_VENDIDOS = "https://en.wikipedia.org/wiki/List_of_best-selling_video_games"
MISMO_JUEGO = {"mario kart 8 deluxe": "mario kart 8", "pokemon red blue yellow": "pokemon red and blue"}
MISMA_EMPRESA = {"2K Games": "2K", "Namco Bandai": "Bandai Namco", "Warner Bros. Games": "Warner Bros."}
GENEROS = {
    "Action": "Acción", "Action role-playing": "Rol de acción", "Action-adventure": "Acción y aventura",
    "Adventure": "Aventura", "Artillery": "Artillería", "Beat 'em up": "Peleas callejeras",
    "Block breaker": "Rompebloques", "Business simulation": "Simulación de negocios",
    "City-building": "Construcción de ciudades", "Digital collectible card": "Cartas coleccionables",
    "Fighting": "Pelea", "First-person shooter": "Disparos en primera persona",
    "Flight simulation": "Simulación de vuelo", "God game": "Simulador de dios", "Hack and slash": "Hack and slash",
    "Kart racing": "Carreras de karts", "Life simulation": "Simulación de vida", "MMORPG": "Rol en línea masivo",
    "MOBA": "Arena en línea", "Maze": "Laberinto", "Platform": "Plataformas", "Puzzle": "Rompecabezas",
    "Puzzle-platform": "Plataformas y acertijos", "Racing": "Carreras", "Rail shooter": "Disparos sobre rieles",
    "Real-time strategy": "Estrategia en tiempo real", "Rhythm": "Ritmo", "Roguelike": "Roguelike",
    "Role-playing": "Rol", "Run and gun": "Correr y disparar", "Sandbox": "Mundo abierto de construcción",
    "Shoot 'em up": "Matamarcianos", "Space flight simulator": "Simulación espacial", "Sports": "Deportes",
    "Stealth": "Sigilo", "Strategy": "Estrategia", "Survival horror": "Terror y supervivencia",
    "Tactical role-playing": "Rol táctico", "Third-person shooter": "Disparos en tercera persona",
    "Top-down shooter": "Disparos vistos desde arriba", "Turn-based strategy": "Estrategia por turnos",
    "Vehicle simulation": "Simulación de vehículos",
}


def _empresas(texto):
    partes = re.split(r" / |, (?!Inc\.)", re.sub(r" \(Deluxe\)", "", texto))
    return [MISMA_EMPRESA.get(p, p) for p in (p.strip() for p in partes) if p and p != "Various"]


def _plataformas(texto):
    return [p for p in re.split(r" / |, ", texto) if p and p != "Multi-platform"]


def _unir(a, b):
    return a + [x for x in b if x not in a]


def _clave(titulo):
    nombre = normalizar(titulo)
    return MISMO_JUEGO.get(nombre, nombre)


def _base(titulo):
    palabras = normalizar(titulo.split(":")[0]).split()
    while len(palabras) > 1 and palabras[-1].isdigit():
        palabras.pop()
    return " ".join(palabras)


def _poner_sagas(juegos):
    sagas = sorted({j["saga"] for j in juegos if j["saga"]} | set(SAGAS_DE_TITULO))
    for juego in (j for j in juegos if not j["saga"] and not j.pop("_en_tabla", False)):
        nombre = f" {normalizar(juego['juego'])} "
        calzan = [(nombre.index(f" {normalizar(s)} ") + len(normalizar(s)), len(s), s)
                  for s in sagas if f" {normalizar(s)} " in nombre]
        if calzan:
            juego["saga"], juego["origen_saga"] = max(calzan)[2], "titulo"
    bases = {}
    for juego in juegos:
        bases.setdefault(_base(juego["juego"]), []).append(juego)
    for grupo in (g for g in bases.values() if len(g) > 1):
        conocidas = [j["saga"] for j in grupo if j["saga"]]
        primero = min(grupo, key=lambda j: len(j["juego"]))["juego"].split(":")[0]
        saga = conocidas[0] if conocidas else re.sub(r" ([IVX]+|\d+)$", "", primero)
        for juego in (j for j in grupo if not j["saga"]):
            juego["saga"], juego["origen_saga"] = saga, "titulo"
    for juego in juegos:
        juego.pop("_en_tabla", None)


def _filas(ruta):
    with open(ruta, encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=";", quoting=csv.QUOTE_NONE))


def armar(crudo=CRUDO):
    """Une las dos tablas copiadas de Wikipedia en las filas del catálogo."""
    juegos = {}
    for fila in _filas(Path(crudo) / "mejores.csv"):
        clave = (_clave(fila["titulo"]), int(fila["anio"]))
        if clave in juegos:
            raise ErrorAtajo(f"mejores.csv repite «{fila['titulo']}» ({fila['anio']}); deja una sola fila.")
        juegos[clave] = {
            "juego": fila["titulo"], "anio": int(fila["anio"]), "genero": GENEROS[fila["genero"]],
            "estudio": _empresas(fila["estudio"]), "editor": _empresas(fila["editor"]), "saga": "",
            "origen_saga": "", "plataforma": _plataformas(fila["plataforma"]), "fuente": [URL_MEJORES],
        }
    for fila in _filas(Path(crudo) / "vendidos.csv"):
        nombre, anio = _clave(fila["titulo"]), int(fila["anio"])
        iguales = [c for c in juegos if c[0] == nombre]
        if len(iguales) > 1 and (nombre, anio) not in iguales:
            raise ErrorAtajo(f"vendidos.csv: «{fila['titulo']}» ({anio}) puede ser varios juegos; corrige el año.")
        clave = iguales[0] if len(iguales) == 1 else (nombre, anio)
        juego = juegos.setdefault(clave, {
            "juego": fila["titulo"], "anio": int(fila["anio"]), "genero": "", "estudio": [], "editor": [],
            "saga": "", "origen_saga": "", "plataforma": [], "fuente": [],
        })
        for campo in ("estudio", "editor"):
            juego[campo] = _unir(juego[campo], _empresas(fila[campo]))
        juego["plataforma"] = _unir(juego["plataforma"], _plataformas(fila["plataforma"]))
        juego["fuente"] = _unir(juego["fuente"], [URL_VENDIDOS])
        juego["_en_tabla"] = True
        if fila["saga"]:
            juego["saga"], juego["origen_saga"] = fila["saga"], "tabla"
    filas = list(juegos.values())
    _poner_sagas(filas)
    nombres = [nombre for nombre, _ in juegos]
    for (nombre, anio), juego in zip(juegos, filas):
        if nombres.count(nombre) > 1:
            juego["juego"] = f"{juego['juego']} ({anio})"
    filas = [{"id": normalizar(j["juego"]).replace(" ", "-"), **j} for j in filas]
    return validar(sorted(filas, key=lambda j: j["id"]))


def escribir(juegos, ruta=RUTA):
    """Guarda el catálogo con una fila por línea."""
    filas = ",\n".join("  " + json.dumps(j, ensure_ascii=False) for j in juegos)
    Path(ruta).write_text('{"juegos": [\n' + filas + "\n]}\n", encoding="utf-8", newline="\n")
