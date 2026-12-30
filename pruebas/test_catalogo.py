import json

import pytest

from atajo import ErrorAtajo
from atajo.armar import armar
from atajo.catalogo import leer, validar

BUENA = {"id": "doom", "juego": "Doom", "anio": 1993, "genero": "", "saga": "", "estudio": [], "editor": [],
         "plataforma": [], "fuente": ["x"]}


def test_el_catalogo_publicado_sale_de_las_tablas_copiadas():
    juegos = leer()
    assert juegos == armar()
    assert 100 <= len(juegos) <= 250


def test_une_las_dos_tablas_y_deduce_sagas():
    por_id = {j["id"]: j for j in leer()}
    assert len(por_id["mario-kart-8"]["fuente"]) == 2
    assert por_id["mario-kart-8"]["saga"] == "Mario Kart"
    assert por_id["doom-2"]["saga"] == por_id["doom"]["saga"] == "Doom"
    assert por_id["adventure"]["estudio"] == ["Atari, Inc."]
    assert por_id["terraria"]["saga"] == ""


@pytest.mark.parametrize("cambio,dato", [
    ({"juego": " "}, "juego"), ({"anio": "1993"}, "anio"), ({"anio": True}, "anio"), ({"anio": 3}, "anio"),
    ({"genero": None}, "genero"), ({"estudio": "id"}, "estudio"), ({"fuente": []}, "fuente"),
])
def test_dice_que_dato_esta_mal(cambio, dato):
    with pytest.raises(ErrorAtajo, match=dato):
        validar([{**BUENA, **cambio}])


def test_repetidos_vacio_y_archivo_roto(tmp_path):
    with pytest.raises(ErrorAtajo, match="repetido"):
        validar([BUENA, {**BUENA, "id": "otro", "juego": "DOOM"}])
    with pytest.raises(ErrorAtajo, match="al menos un juego"):
        validar([])
    (tmp_path / "c.json").write_text("{", encoding="utf-8")
    with pytest.raises(ErrorAtajo, match="JSON"):
        leer(tmp_path / "c.json")
    with pytest.raises(ErrorAtajo, match="ruta"):
        leer(tmp_path / "no.json")
    (tmp_path / "c.json").write_text(json.dumps([BUENA]), encoding="utf-8")
    with pytest.raises(ErrorAtajo):
        leer(tmp_path / "c.json")
