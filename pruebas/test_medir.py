import random

import pytest

from atajo import ErrorAtajo
from atajo.catalogo import leer
from atajo.medir import (ESCENARIOS, METODOS, SEMILLAS, SEMILLAS_VALIDACION, VARIANTES, casos_de, evaluar, medir, mejora,
                         mundo, ndcg, pagerank, rankeadores, resumir, victorias)
from atajo.nucleo import construir_grafo, ordenar, recomendar

CHICO = {"usuarios": 20, "entrenamiento": 50, "semillas": (1, 2, 3), "semillas_validacion": (9,)}
GRAFO = construir_grafo(leer())


@pytest.mark.parametrize("puntajes,k,esperado", [
    ([0.1, 0.2, 0.3, 4, 70], None, 0.696), ([0.05, 1.1, 1.0, 0.5, 0.0], None, 0.494),
    ([0.05, 1.1, 1.0, 0.5, 0.0], 4, 0.352),
])
def test_ndcg_como_scikit_learn(puntajes, k, esperado):
    assert ndcg([10, 0, 0, 1, 5], puntajes, k) == pytest.approx(esperado, abs=5e-4)


def test_recall_y_ndcg_de_una_lista():
    assert evaluar(["a", "b", "c"], {"a", "z"}, 3) == pytest.approx({"recall": 0.5, "ndcg": 0.613147}, abs=1e-6)


def test_medir_usa_veinte_semillas_que_no_se_cruzan_con_las_de_validacion():
    assert len(set(SEMILLAS)) == len(set(SEMILLAS_VALIDACION)) == 20
    assert not set(SEMILLAS) & set(SEMILLAS_VALIDACION)


def test_medir_repite_y_reporta_todo():
    primero = medir(leer(), **CHICO)
    assert primero == medir(leer(), **CHICO)
    assert list(primero["escenarios"]) == list(ESCENARIOS)
    assert [v["nombre"] for v in primero["variantes"]] == list(VARIANTES)
    for escenario in primero["escenarios"].values():
        assert list(escenario["metodos"]) == list(METODOS)
        for fila in escenario["metodos"].values():
            for dato in fila.values():
                assert 0 <= dato["bajo"] <= dato["media"] <= dato["alto"] <= 1
        gana = escenario["victorias"]
        assert gana["atajo"]["azar"]["recall"] + gana["azar"]["atajo"]["recall"] <= 3
    assert primero["escenarios"]["sin_sesgo"]["metodos"]["atajo"]["recall"]["media"] > 0


def test_el_intervalo_va_de_la_peor_a_la_mejor_semilla_y_se_cuentan_las_victorias():
    assert resumir([0.1, 0.4, 0.1]) == {"media": 0.2, "bajo": 0.1, "alto": 0.4}
    por_semilla = [{"a": {"recall": 0.5, "ndcg": 0.1}, "b": {"recall": 0.4, "ndcg": 0.1}},
                   {"a": {"recall": 0.2, "ndcg": 0.3}, "b": {"recall": 0.4, "ndcg": 0.1}}]
    assert victorias(por_semilla) == {"a": {"b": {"recall": 1, "ndcg": 1}}, "b": {"a": {"recall": 1, "ndcg": 0}}}


def test_los_ocultos_no_se_le_dan_al_recomendador():
    for dados, escondidos in casos_de(GRAFO, 5, 30, 8, 3, 1.0)[-1]:
        assert len(dados) == 5 and len(escondidos) == 3 and not set(dados) & escondidos


def test_el_sesgo_popular_y_los_gustos_sin_contexto():
    popular, gustos = mundo(GRAFO, random.Random(1), 1.0)
    assert sorted(popular, reverse=True)[:3] == [1, 1 / 2, 1 / 3]
    assert set(mundo(GRAFO, random.Random(1), 0.0)[0]) == {1.0}
    sin = mundo(GRAFO, random.Random(1), 1.0, ("plataforma", "decada"))[1]
    tipos = lambda lista: {GRAFO["claves"][a - len(GRAFO["juegos"])][0] for a in lista}
    assert {"plataforma", "decada"} <= tipos(gustos)
    assert tipos(sin) == tipos(gustos) - {"plataforma", "decada"}


def test_la_medicion_ordena_igual_que_el_producto_y_que_pagerank_directo():
    por_coseno, por_pagerank = rankeadores(GRAFO)
    for dados, _ in casos_de(GRAFO, 7, 25, 8, 3, 0.0)[-1]:
        assert por_coseno(dados, 10) == [r["id"] for r in recomendar(GRAFO, dados, 10)]
        semilla = [0.0] * len(GRAFO["vecinos"])
        for e in dados:
            semilla[GRAFO["posicion"][e]] = 1 / len(dados)
        p = pagerank(GRAFO["vecinos"], semilla)
        puntos = {i: p[i] for i, j in enumerate(GRAFO["juegos"]) if p[i] > 0 and j["id"] not in dados}
        assert por_pagerank(dados, 10) == [GRAFO["juegos"][i]["id"] for i in ordenar(GRAFO, puntos, 10)]


def test_medir_rechaza_cantidades_imposibles():
    with pytest.raises(ErrorAtajo, match="ocultos"):
        medir(leer(), ocultos=8)
    with pytest.raises(ErrorAtajo, match="semillas"):
        medir(leer(), semillas=())


def test_pagerank_dos_nodos_unidos():
    p = pagerank([[(1, 1.0)], [(0, 1.0)]], [1.0, 0.0])
    assert p == pytest.approx([0.540541, 0.459459], abs=1e-6)


def test_pagerank_conserva_la_masa_y_dice_si_no_converge():
    assert sum(pagerank([[(1, 2.0)], [(0, 2.0)], []], [0.5, 0.0, 0.5])) == pytest.approx(1, abs=1e-12)
    with pytest.raises(ErrorAtajo, match="convergió"):
        pagerank([[(1, 1.0)], [(0, 1.0)]], [1.0, 0.0], max_vueltas=3)
    with pytest.raises(ErrorAtajo, match="alfa"):
        pagerank([[]], [1.0], alfa=1)


@pytest.mark.parametrize("con,sin,esperado", [((-0.01, 0.01), (0.001, 0.02), True),
                                              ((-0.01, 0.01), (-0.001, 0.02), False),
                                              ((-0.02, -0.01), (0.001, 0.02), False)])
def test_una_variante_se_adopta_solo_si_el_intervalo_no_cruza_cero(con, sin, esperado):
    assert mejora({n: {"ndcg": {"bajo": b, "alto": a}} for n, (b, a) in (("con", con), ("sin", sin))}) is esperado


def test_un_empate_salvo_por_redondeo_no_es_victoria():
    por_semilla = [{"a": {"recall": 0.1 + 0.2, "ndcg": 0.0}, "b": {"recall": 0.3, "ndcg": 0.0}}]
    assert victorias(por_semilla)["a"]["b"] == victorias(por_semilla)["b"]["a"] == {"recall": 0, "ndcg": 0}
