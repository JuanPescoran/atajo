import math

import pytest

from atajo import ErrorAtajo
from atajo.catalogo import leer
from atajo.nucleo import construir_grafo, pagerank, razon, recomendar

JUEGOS = leer()
GRAFO = construir_grafo(JUEGOS)
GUSTOS = ["doom", "tetris", "the-legend-of-zelda"]


def juego(id, saga="", genero="", anio=None):
    return {"id": id, "juego": id, "anio": anio, "genero": genero, "saga": saga, "estudio": [], "editor": [],
            "plataforma": [], "fuente": ["x"]}


def test_dos_nodos_unidos():
    p = pagerank([[(1, 1.0)], [(0, 1.0)]], [1.0, 0.0])
    assert p == pytest.approx([0.540541, 0.459459], abs=1e-6)


def test_la_masa_suma_uno_tambien_con_nodos_sin_salida():
    p = pagerank([[(1, 2.0)], [(0, 2.0)], []], [0.5, 0.0, 0.5])
    assert sum(p) == pytest.approx(1, abs=1e-12)
    assert pagerank([[]], [1.0]) == pytest.approx([1.0])


def test_no_converger_es_error():
    with pytest.raises(ErrorAtajo, match="convergió"):
        pagerank([[(1, 1.0)], [(0, 1.0)]], [1.0, 0.0], max_vueltas=3)


@pytest.mark.parametrize("cambio,dato", [
    ({"alfa": 1}, "alfa"), ({"alfa": math.nan}, "alfa"), ({"beta": -1}, "beta"), ({"beta": math.inf}, "beta"),
    ({"cuantos": 0}, "cuantos"), ({"cuantos": 2.5}, "cuantos"), ({"elegidos": []}, "al menos"),
    ({"elegidos": ["no"]}, "'no'"), ({"elegidos": ["doom", "doom"]}, "repetido"), ({"elegidos": "doom"}, "al menos"),
])
def test_entradas_malas(cambio, dato):
    with pytest.raises(ErrorAtajo, match=dato):
        recomendar(GRAFO, **{"elegidos": GUSTOS, **cambio})


def test_no_repite_lo_dado_ni_sagas_seguidas_y_es_repetible():
    lista = recomendar(GRAFO, GUSTOS, cuantos=50)
    assert len(lista) == 50
    assert not set(GUSTOS) & {r["id"] for r in lista}
    sagas = [JUEGOS[GRAFO["posicion"][r["id"]]]["saga"] for r in lista]
    assert not any(a and a == b for a, b in zip(sagas, sagas[1:]))
    assert lista == recomendar(GRAFO, GUSTOS, cuantos=50)


def test_el_camino_explica_toda_la_masa():
    primero = recomendar(GRAFO, GUSTOS)[0]
    assert sum(f["aporte"] for f in primero["camino"]) == pytest.approx(100)
    assert any(f["con"] for f in primero["camino"])
    propios = {(f["tipo"], f["valor"]) for f in primero["camino"]}
    assert propios <= set(GRAFO["claves"])
    assert "%" in razon(primero["camino"][0], {g: g for g in GUSTOS})


def test_agregar_un_juego_sin_nada_en_comun_no_cambia_nada():
    antes = recomendar(GRAFO, GUSTOS, cuantos=30)
    solo = juego("zz-aislado", saga="Zz", genero="Zz", anio=2100)
    assert recomendar(construir_grafo(JUEGOS + [solo]), GUSTOS, cuantos=30) == antes


def test_empates_por_id_y_juegos_aislados():
    grafo = construir_grafo([juego("c", genero="g"), juego("a", genero="g"), juego("b", genero="g"), juego("d")])
    assert [r["id"] for r in recomendar(grafo, ["c"])] == ["a", "b"]
    with pytest.raises(ErrorAtajo, match="comparte"):
        recomendar(grafo, ["d"])


def test_un_atributo_comun_pesa_menos_que_uno_raro():
    grafo = construir_grafo([juego("a", saga="s", genero="g"), juego("b", saga="s", genero="g"),
                             juego("c", genero="g"), juego("d", genero="g")])
    pesos = {grafo["claves"][a - 4][0]: w for a, w in grafo["vecinos"][0]}
    assert pesos["saga"] > pesos["genero"]
