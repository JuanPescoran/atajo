import pytest

from atajo import ErrorAtajo
from atajo.catalogo import leer
from atajo.medir import BETAS, ESCENARIOS, METODOS, evaluar, medir, ndcg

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
    assert [f["beta"] for f in primero["validacion_beta"]] == list(BETAS)
    for fila in primero["escenarios"]["sin_sesgo"]["metodos"].values():
        for dato in fila.values():
            assert 0 <= dato["bajo"] <= dato["media"] <= dato["alto"] <= 1


def test_medir_rechaza_cantidades_imposibles():
    with pytest.raises(ErrorAtajo, match="ocultos"):
        medir(leer(), ocultos=8)
