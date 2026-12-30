import json

from atajo.catalogo import RUTA
from atajo.catalogo import escribir as guardar_catalogo
from atajo.nucleo import aviso, construir_grafo, recomendar
from atajo.steam import armar
from atajo.texto import buscar, normalizar

RAIZ = RUTA.parents[1]
MUESTRA = RAIZ / "pruebas" / "datos" / "juegos.csv"
SALIDA = RAIZ / "web" / "pruebas" / "casos_paridad.json"
CATALOGO_DE_PRUEBA = SALIDA.with_name("catalogo_prueba.json")
MUESTRA_REAL = RUTA.with_name("muestra.csv")
CATALOGO_DE_MUESTRA = RUTA.with_name("muestra.json")
GUSTOS = (["1000", "1001", "1002"], ["1005", "1010", "1015", "1020"], ["2000", "1047", "1033"], ["1003"])
CONSULTAS = ("FARO PERDIDO", "faro perdido 2021", "nube rojo", "nubes rojo", "pokémon II", "M.U.L.E.", "Baldur’s Gate",
             "faro", "zz")
LAMBDAS = (0, 0.3, 0.75, 1)


def casos(juegos):
    """El catálogo de muestra y lo que Python responde sobre él; TypeScript tiene que repetirlo."""
    grafo = construir_grafo(juegos)
    return {
        "juegos": juegos,
        "normalizar": [{"texto": t, "esperado": normalizar(t)} for t in CONSULTAS],
        "buscar": [{"consulta": c, "ids": [j["id"] for j in buscar(juegos, c)]} for c in CONSULTAS],
        "recomendar": [_caso(grafo, g, lam, 6) for g in GUSTOS for lam in LAMBDAS] + [_caso(grafo, GUSTOS[0], 0.55, 70)],
    }


def _caso(grafo, elegidos, lam, cuantos):
    lista = recomendar(grafo, elegidos, lam, cuantos)
    return {"elegidos": elegidos, "lambda": lam, "cuantos": cuantos, "aviso": aviso(lista, cuantos), "lista": lista}


def muestra():
    """El catálogo inventado de las pruebas."""
    return armar(MUESTRA)


def escribir():
    """Guarda los casos de paridad y la muestra de 46 juegos con la que la página compila sin el catálogo entero."""
    juegos = muestra()
    SALIDA.write_text(json.dumps(casos(juegos), ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8", newline="\n")
    guardar_catalogo(juegos, CATALOGO_DE_PRUEBA)
    guardar_catalogo(armar(MUESTRA_REAL), CATALOGO_DE_MUESTRA)
