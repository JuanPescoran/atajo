import json

import pytest

from atajo import ErrorAtajo
from atajo.catalogo import escribir, leer, validar

BUENA = {"id": "1", "juego": "Faro", "anio": 1993, "estudio": [], "editor": [], "genero": ["Acción"],
         "etiqueta": ["Sigilo"], "resenas": 10}


def test_lo_que_se_guarda_se_lee_igual(tmp_path):
    juegos = [BUENA, {**BUENA, "id": "2", "juego": "Puente", "anio": None, "etiqueta": []}]
    escribir(juegos, tmp_path / "c.json")
    assert leer(tmp_path / "c.json") == juegos


@pytest.mark.parametrize("cambio,dato", [
    ({"juego": " "}, "juego"), ({"id": 7}, "id"), ({"anio": "1993"}, "anio"), ({"anio": True}, "anio"),
    ({"anio": 3}, "anio"), ({"genero": None}, "genero"), ({"estudio": "id"}, "estudio"), ({"etiqueta": [""]}, "etiqueta"),
    ({"resenas": -1}, "resenas"), ({"resenas": True}, "resenas"),
])
def test_dice_que_dato_esta_mal(cambio, dato):
    with pytest.raises(ErrorAtajo, match=dato):
        validar([{**BUENA, **cambio}])


def test_repetidos_y_vacio():
    with pytest.raises(ErrorAtajo, match="repetido"):
        validar([BUENA, {**BUENA, "id": "2", "juego": "FARO"}])
    with pytest.raises(ErrorAtajo, match="al menos un juego"):
        validar([])


@pytest.mark.parametrize("texto,mensaje", [
    ("{", "JSON"), ("[" * 100000, "JSON"), ('{"juegos":[[1,2]]}', "forma"), ("[]", "forma"),
    ('{"genero":[],"etiqueta":[],"juegos":[["1","Faro",null,[],[],[5],[],3]]}', "forma"),
])
def test_un_archivo_roto_da_un_mensaje(tmp_path, texto, mensaje):
    (tmp_path / "c.json").write_text(texto, encoding="utf-8")
    with pytest.raises(ErrorAtajo, match=mensaje):
        leer(tmp_path / "c.json")


def test_si_falta_dice_como_armarlo(tmp_path):
    with pytest.raises(ErrorAtajo, match="atajo traer"):
        leer(tmp_path / "no.json")


def test_la_tabla_de_etiquetas_no_junta_dos_en_una():
    from atajo.steam import ETIQUETAS
    tabla = json.loads(ETIQUETAS.read_text(encoding="utf-8"))
    vistas = {}
    for ingles, castellano in tabla.items():
        vistas.setdefault(castellano, set()).add(ingles.lower())
    assert {k: v for k, v in vistas.items() if len(v) > 1} == {}
