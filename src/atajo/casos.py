import json

from atajo.catalogo import RUTA
from atajo.nucleo import aviso, construir_grafo, recomendar
from atajo.texto import normalizar, buscar

SALIDA = RUTA.parents[1] / "web" / "pruebas" / "casos_paridad.json"
GUSTOS = (
    ["doom", "tetris", "the-legend-of-zelda"], ["terraria", "hades", "celeste", "hollow-knight"],
    ["minecraft", "garrys-mod", "phasmophobia"], ["call-of-duty-2", "halo-3", "bioshock", "dead-space", "doom-2"],
    ["adventure"],
)
CONSULTAS = ("DOOM", "doom 2", "pokémon red and blue", "fallot 4", "fallout 3", "mega man", "skyrim", "pacman",
             "M.U.L.E.", "Baldur’s Gate", "zelda", "zz", "final fantasy")
CUANTOS = (1, 10, 40)


def casos(juegos):
    """Resultados de Python que el motor de TypeScript tiene que repetir."""
    grafo = construir_grafo(juegos)
    return {
        "normalizar": [{"texto": t, "esperado": normalizar(t)} for t in CONSULTAS],
        "buscar": [{"consulta": c, "ids": [j["id"] for j in buscar(juegos, c)]} for c in CONSULTAS],
        "recomendar": [_caso(grafo, g, n) for g in GUSTOS for n in CUANTOS],
    }


def _caso(grafo, elegidos, cuantos):
    lista = recomendar(grafo, elegidos, cuantos)
    return {"elegidos": elegidos, "cuantos": cuantos, "aviso": aviso(grafo, elegidos, lista, cuantos), "lista": lista}


def escribir(juegos, ruta=SALIDA):
    """Guarda los casos de paridad en JSON."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(casos(juegos), ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")
