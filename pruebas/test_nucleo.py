import math

import pytest

from atajo import ErrorAtajo
from atajo.catalogo import leer
from atajo.nucleo import aviso, construir_grafo, razon, recomendar

JUEGOS = leer()
GRAFO = construir_grafo(JUEGOS)
GUSTOS = ["doom", "tetris", "the-legend-of-zelda"]


def juego(id, saga="", genero="", anio=None):
    return {"id": id, "juego": id, "anio": anio, "genero": genero, "saga": saga, "estudio": [], "editor": [],
            "plataforma": [], "fuente": ["x"]}


@pytest.mark.parametrize("cambio,dato", [
    ({"cuantos": 0}, "cantidad de sugerencias"), ({"cuantos": 2.5}, "cantidad de sugerencias"), ({"elegidos": []}, "al menos"),
    ({"elegidos": ["no"]}, "«no»"), ({"elegidos": ["doom", "doom"]}, "repetido"), ({"elegidos": "doom"}, "al menos"),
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


def test_las_razones_son_los_terminos_del_coseno():
    grafo = construir_grafo([juego("a", saga="s", genero="g"), juego("b", saga="s", genero="g"),
                             juego("c", genero="g"), juego("d", genero="g")])
    primero = recomendar(grafo, ["a", "c"])[0]
    raro, comun = math.log(1 + 4 / 2), math.log(1 + 4 / 4)
    norma = math.hypot(raro, comun)
    esperado = {("saga", "a"): raro * raro / norma ** 2, ("genero", "a"): comun * comun / norma ** 2,
                ("genero", "c"): comun / norma}
    total = sum(esperado.values())
    assert primero["puntaje"] == pytest.approx(total)
    assert {(f["tipo"], f["con"]): f["aporte"] for f in primero["camino"]} == pytest.approx(
        {k: 100 * v / total for k, v in esperado.items()})
    assert razon(primero["camino"][0], {"a": "A", "c": "C"}).startswith("saga s: ")


def test_solo_sugiere_lo_que_comparte_y_avisa_si_faltan():
    lista = recomendar(GRAFO, ["adventure"], cuantos=200)
    assert 0 < len(lista) < 200
    assert all(r["camino"] and sum(f["aporte"] for f in r["camino"]) == pytest.approx(100) for r in lista)
    assert f"Salen {len(lista)} de 200" in aviso(GRAFO, ["adventure"], lista, 200)
    assert aviso(GRAFO, GUSTOS, recomendar(GRAFO, GUSTOS), 10) == ""
    saga = construir_grafo([juego("a", saga="s"), juego("b", saga="s"), juego("c", saga="s")])
    corta = recomendar(saga, ["a"])
    assert [r["id"] for r in corta] == ["b"]
    assert "misma saga" in aviso(saga, ["a"], corta, 10)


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


def grafo_de_dieciseis_iguales():
    estudios = [f"e{n:02}" for n in range(16)]
    return construir_grafo([{**juego(i), "estudio": estudios} for i in ("a", "b")] + [juego("c", genero="g")])


def test_los_porcentajes_mostrados_suman_cien():
    camino = recomendar(grafo_de_dieciseis_iguales(), ["a"])[0]["camino"]
    assert [f["porcentaje"] for f in camino] == [6.3] * 8 + [6.2] * 8
    assert razon(camino[0], {"a": "A"}) == "estudio o editor e00: 6.3 % (lo compartes con A)"
    for sugerido in recomendar(GRAFO, GUSTOS, cuantos=100):
        assert sum(round(f["porcentaje"] * 10) for f in sugerido["camino"]) == 1000


def test_el_empate_lo_decide_el_id_y_no_el_orden_de_las_filas():
    grafo = construir_grafo([juego("c", genero="g"), juego("b", genero="g"), juego("a", genero="g")])
    assert [r["id"] for r in recomendar(grafo, ["c"])] == ["a", "b"]
