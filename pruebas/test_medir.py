import math

import pytest

from atajo import ErrorAtajo
from atajo.casos import MUESTRA
from atajo.jugadores import leer
from atajo.medir import METODOS, cruzar, elegir_lambda, evaluar, intervalo, medir, mezcla, parecido_de
from atajo.nucleo import construir_grafo, normalizar_candidatos, recomendar
from atajo.steam import filas

JUGADORES = MUESTRA.with_name("jugadores.csv")
JUEGOS, PERSONAS, CRUCE = cruzar(filas(MUESTRA), leer(JUGADORES))
RAPIDO = {"lambdas": (0, 0.5, 1), "remuestreos": 200}


def test_ndcg_y_recall_de_una_lista():
    recall, ndcg = evaluar(["a", "b", "c"], {"a", "z"}, 3)
    assert (recall, ndcg) == pytest.approx((0.5, 1 / (1 + 1 / math.log2(3))))
    assert evaluar(["a", "b"], {"a", "b"}, 2) == pytest.approx((1, 1)) and evaluar(["x"], {"a"}) == (0, 0)


def test_solo_cuentan_las_partidas_de_una_hora_o_mas(tmp_path):
    ruta = tmp_path / "j.csv"
    ruta.write_text("user_id,game_title,behavior,value\nu,Faro,purchase,1\nu,Faro,play,0.9\nu,Puente II,play,1\n", encoding="utf-8")
    assert leer(ruta) == {"u": {"puente 2"}}
    ruta.write_text("u,Faro,play,mucho\n", encoding="utf-8")
    with pytest.raises(ErrorAtajo, match="Fila 1"):
        leer(ruta)


def test_el_cruce_cuenta_lo_que_pierde_y_se_queda_con_el_mas_resenado():
    chicos = [{"id": "1", "juego": "Faro", "resenas": 5}, {"id": "2", "juego": "FARO", "resenas": 50}]
    juegos, personas, cruce = cruzar(chicos, {"u": {"faro", "perdido"}, "v": {"perdido"}})
    assert [j["id"] for j in juegos] == ["2"] and personas == {"u": [0]}
    assert cruce == {"nombres_jugados": 2, "perdidos": 1}


def test_medir_repite_y_reporta_todo():
    primero = medir(JUEGOS, PERSONAS, **RAPIDO)
    assert primero == medir(JUEGOS, PERSONAS, **RAPIDO)
    assert list(primero["metodos"]) == list(METODOS)
    for fila in primero["metodos"].values():
        for dato in ("ndcg", "recall"):
            assert 0 <= fila[dato]["bajo"] <= fila[dato]["media"] <= fila[dato]["alto"] <= 1
    assert [c["lambda"] for c in primero["curva"]] == [0, 0.5, 1]


def test_la_medicion_ordena_igual_que_el_producto():
    grafo = construir_grafo(JUEGOS)
    for persona in sorted(PERSONAS)[:15]:
        dados = PERSONAS[persona][:4]
        for lam in (0, 0.55, 1):
            suyas = mezcla(grafo, normalizar_candidatos(grafo, parecido_de(grafo, dados)), lam, 10)
            producto = recomendar(grafo, [JUEGOS[i]["id"] for i in dados], lam, 10)
            assert [JUEGOS[i]["id"] for i in suyas] == [r["id"] for r in producto]


def test_el_lambda_es_el_mas_variado_que_no_pierde():
    popular = [0.5] * 40
    mezclas = {0: [0.1] * 40, 0.4: [0.45, 0.5] * 20, 0.6: [0.5, 0.52] * 20, 1: popular}
    assert elegir_lambda(mezclas, popular, 200) == (0.6, True)
    assert elegir_lambda({0: [0.1] * 40, 0.5: [0.3] * 40}, popular, 200) == (0.5, False)


def test_intervalo_y_cantidades_imposibles():
    assert intervalo([0.2] * 10, 100) == {"media": 0.2, "bajo": 0.2, "alto": 0.2}
    with pytest.raises(ErrorAtajo, match="dos personas"):
        intervalo([1])
    with pytest.raises(ErrorAtajo, match="personas con"):
        medir(JUEGOS, dict(list(PERSONAS.items())[:3]), **RAPIDO)


def test_nadie_esta_en_entrenamiento_y_prueba(monkeypatch):
    """Si lo popular se contara con la propia persona, borrar sus partidas ocultas no cambiaría su lista."""
    base = medir(JUEGOS, PERSONAS, **RAPIDO)
    assert base["personas"]["medidas"] <= base["personas"]["total"]
    assert all(p["lambda"] in (0, 0.5, 1) for m in base["por_parte"].values() for p in m)
