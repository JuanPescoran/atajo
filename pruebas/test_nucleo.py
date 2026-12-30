import math

import pytest

from atajo import ErrorAtajo
from atajo.casos import muestra
from atajo.nucleo import aviso, construir_grafo, razon, recomendar, repartir

JUEGOS = muestra()
GRAFO = construir_grafo(JUEGOS)
GUSTOS = ["1000", "1001", "1002"]


def juego(id, genero=(), etiqueta=(), resenas=0, estudio=()):
    return {"id": id, "juego": id, "anio": None, "genero": list(genero), "etiqueta": list(etiqueta),
            "estudio": list(estudio), "editor": [], "resenas": resenas}


@pytest.mark.parametrize("cambio,dato", [
    ({"cuantos": 0}, "cantidad de sugerencias"), ({"cuantos": 2.5}, "cantidad de sugerencias"),
    ({"elegidos": []}, "al menos"), ({"elegidos": ["no"]}, "«no»"), ({"elegidos": ["1000", "1000"]}, "repetido"),
    ({"elegidos": "1000"}, "al menos"), ({"lam": 1.1}, "0 a 1"), ({"lam": "0.5"}, "0 a 1"), ({"lam": float("nan")}, "0 a 1"),
])
def test_entradas_malas(cambio, dato):
    with pytest.raises(ErrorAtajo, match=dato):
        recomendar(GRAFO, **{"elegidos": GUSTOS, "lam": 0.5, **cambio})


def test_no_repite_lo_dado_y_es_repetible():
    lista = recomendar(GRAFO, GUSTOS, 0.5, 50)
    assert not set(GUSTOS) & {r["id"] for r in lista}
    assert len({r["id"] for r in lista}) == len(lista)
    assert lista == recomendar(GRAFO, GUSTOS, 0.5, 50)


def test_la_mezcla_a_mano():
    grafo = construir_grafo([juego("a", ["g"], ["raro"]), juego("b", ["g"], ["raro"], resenas=9),
                             juego("c", ["g"], resenas=99), juego("d", ["g"], resenas=999)])
    raro, comun = math.log(1 + 4 / 2), math.log(1 + 4 / 4)
    parecido = {"b": 1.0, "c": comun / math.hypot(raro, comun), "d": comun / math.hypot(raro, comun)}
    popular = {"b": 0.0, "c": 0.5, "d": 1.0}
    for lam in (0, 0.25, 0.6, 1):
        esperado = {i: (1 - lam) * parecido[i] + lam * popular[i] for i in "bcd"}
        lista = recomendar(grafo, ["a"], lam)
        assert {r["id"]: r["puntaje"] for r in lista} == pytest.approx(esperado)
        assert [r["id"] for r in lista] == sorted(esperado, key=lambda i: (-round(esperado[i], 12), i))


def test_la_popularidad_sale_como_razon_y_todo_suma_cien():
    for lam in (0, 0.3, 0.55, 1):
        for r in recomendar(GRAFO, GUSTOS, lam, 40):
            assert sum(round(f["porcentaje"] * 10) for f in r["camino"]) == 1000
            assert sum(f["aporte"] for f in r["camino"]) == pytest.approx(100)
    solo_popular = recomendar(GRAFO, GUSTOS, 1)[0]["camino"]
    assert [f["tipo"] for f in solo_popular] == ["popularidad"]
    assert razon(solo_popular[0], {}).startswith("es muy conocido: 100.0 % (")
    assert not any(f["tipo"] == "popularidad" for r in recomendar(GRAFO, GUSTOS, 0) for f in r["camino"])


def test_lo_famoso_que_no_comparte_nada_no_entra():
    famoso = juego("famoso", ["otro"], resenas=10**9)
    grafo = construir_grafo([juego("a", ["g"]), juego("b", ["g"]), famoso, juego("z", ["otro"])])
    lista = recomendar(grafo, ["a"], 1)
    assert [r["id"] for r in lista] == ["b"]
    assert "ningún otro comparte" in aviso(lista, 10) and aviso(lista, 1) == ""
    with pytest.raises(ErrorAtajo, match="comparte"):
        recomendar(construir_grafo([juego("a", ["g"]), juego("b", ["x"])]), ["a"], 0.5)


def test_mover_lambda_lleva_de_escondidos_a_conocidos():
    resenas = {j["id"]: j["resenas"] for j in JUEGOS}
    medias = [sum(resenas[r["id"]] for r in recomendar(GRAFO, GUSTOS, lam, 5)) for lam in (0, 0.5, 1)]
    assert medias[0] <= medias[1] <= medias[2] and medias[0] < medias[2]


def test_empates_por_id_y_no_por_orden_de_filas():
    grafo = construir_grafo([juego("c", ["g"]), juego("b", ["g"]), juego("a", ["g"])])
    assert [r["id"] for r in recomendar(grafo, ["c"], 0.5)] == ["a", "b"]


def test_repartir_suma_cien_aunque_haya_empates():
    assert repartir([6.25] * 16) == [6.3] * 8 + [6.2] * 8
    assert sum(round(x * 10) for x in repartir([100 / 3] * 3)) == 1000
