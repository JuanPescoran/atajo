import json
import shutil

import pytest

from atajo import ErrorAtajo
from atajo.armar import CRUDO, armar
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


def copiar_crudo(tmp_path, mejores):
    for nombre in ("mejores.csv", "vendidos.csv"):
        shutil.copy(CRUDO / nombre, tmp_path / nombre)
    with open(tmp_path / "mejores.csv", "a", encoding="utf-8") as archivo:
        archivo.write(mejores + "\n")


def test_dos_juegos_con_el_mismo_titulo_se_distinguen_por_anio(tmp_path):
    copiar_crudo(tmp_path, "2005;God of War;Action-adventure;Santa Monica Studio;Sony Computer Entertainment;PS2")
    juegos = armar(tmp_path)
    assert len(juegos) == len(leer()) + 1
    por_id = {j["id"]: j for j in juegos}
    assert por_id["god-of-war-2005"]["juego"] == "God of War (2005)"
    assert por_id["god-of-war-2018"]["juego"] == "God of War (2018)"
    assert por_id["god-of-war-2005"]["saga"] == por_id["god-of-war-2018"]["saga"] == "God of War"


def test_mismo_titulo_y_anio_o_venta_ambigua_es_error(tmp_path):
    copiar_crudo(tmp_path, "2018;God of War;Action-adventure;Otro;;PS4")
    with pytest.raises(ErrorAtajo, match="God of War"):
        armar(tmp_path)
    copiar_crudo(tmp_path, "1990;Minecraft;Sandbox;Otro;;PC")
    with open(tmp_path / "vendidos.csv", "a", encoding="utf-8") as archivo:
        archivo.write("Minecraft;2000;;PC;Otro;Otro\n")
    with pytest.raises(ErrorAtajo, match="Minecraft"):
        armar(tmp_path)


def test_el_catalogo_exige_el_anio_en_los_dos_homonimos():
    otro = {**BUENA, "id": "doom-2016", "juego": "Doom (2016)", "anio": 2016}
    with pytest.raises(ErrorAtajo, match="año entre paréntesis"):
        validar([dict(BUENA), otro])
    assert validar([{**BUENA, "juego": "Doom (1993)"}, otro])


@pytest.mark.parametrize("saga,ids", [
    ("BioShock", ["bioshock", "bioshock-infinite"]), ("Burnout", ["burnout-3-takedown", "burnout-paradise"]),
    ("Donkey Kong", ["donkey-kong", "donkey-kong-country"]), ("Pac-Man", ["pac-man", "ms-pac-man"]),
])
def test_sagas_evidentes_por_titulo(saga, ids):
    por_id = {j["id"]: j for j in leer()}
    assert [por_id[i]["saga"] for i in ids] == [saga, saga]


def test_un_json_demasiado_anidado_da_un_mensaje(tmp_path):
    (tmp_path / "c.json").write_text("[" * 100000, encoding="utf-8")
    with pytest.raises(ErrorAtajo, match="JSON"):
        leer(tmp_path / "c.json")
