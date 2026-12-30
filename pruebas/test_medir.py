import pytest

from atajo import ErrorAtajo
from atajo.catalogo import leer
from atajo.medir import ESCENARIOS, METODOS, VARIANTES, evaluar, medir, mejora, ndcg, pagerank

CHICO = {"usuarios": 20, "entrenamiento": 50, "remuestras": 100, "validacion": 10}


@pytest.mark.parametrize("puntajes,k,esperado", [
    ([0.1, 0.2, 0.3, 4, 70], None, 0.696), ([0.05, 1.1, 1.0, 0.5, 0.0], None, 0.494),
    ([0.05, 1.1, 1.0, 0.5, 0.0], 4, 0.352),
])
def test_ndcg_como_scikit_learn(puntajes, k, esperado):
    assert ndcg([10, 0, 0, 1, 5], puntajes, k) == pytest.approx(esperado, abs=5e-4)


def test_recall_y_ndcg_de_una_lista():
    assert evaluar(["a", "b", "c"], {"a", "z"}, 3) == pytest.approx({"recall": 0.5, "ndcg": 0.613147}, abs=1e-6)


def test_medir_repite_y_reporta_todo():
    primero = medir(leer(), **CHICO)
    assert primero == medir(leer(), **CHICO)
    assert set(primero["escenarios"]) == set(ESCENARIOS)
    assert set(primero["escenarios"]["con_sesgo"]["metodos"]) == set(METODOS)
    assert [v["nombre"] for v in primero["variantes"]] == list(VARIANTES)
    for fila in primero["escenarios"]["sin_sesgo"]["metodos"].values():
        for dato in fila.values():
            assert 0 <= dato["bajo"] <= dato["media"] <= dato["alto"] <= 1


def test_medir_rechaza_cantidades_imposibles():
    with pytest.raises(ErrorAtajo, match="ocultos"):
        medir(leer(), ocultos=8)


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
