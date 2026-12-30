import csv
import hashlib
import io
from datetime import date

import pytest

from atajo import ErrorAtajo, catalogo, steam

CABECERA = ("AppID,Name,Release date,Estimated owners,Positive,Negative,Developers,Publishers,Genres,Tags,"
            "Content descriptors").split(",")
BASE = {"AppID": "1", "Name": "Faro", "Release date": "Aug 1, 2023", "Positive": "90", "Negative": "10",
        "Developers": "Taller Uno, Inc.,Casa Dos", "Publishers": "Casa Dos", "Genres": "Action,RPG",
        "Tags": "Action,Co-op,Stealth"}


def archivo(tmp_path, *cambios, cabecera=CABECERA):
    ruta = tmp_path / "games.csv"
    with open(ruta, "w", encoding="utf-8", newline="") as salida:
        escritor = csv.DictWriter(salida, cabecera, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows({**BASE, **c} for c in cambios)
    return ruta


def test_lee_una_fila_como_viene_de_steam(tmp_path):
    assert list(steam.filas(archivo(tmp_path, {"Name": " Faro™:  Uno® "}))) == [{
        "id": "1", "juego": "Faro: Uno", "anio": 2023, "estudio": ["Taller Uno, Inc.", "Casa Dos"], "editor": ["Casa Dos"],
        "genero": ["Action", "RPG"], "etiqueta": ["Action", "Co-op", "Stealth"], "resenas": 100}]


@pytest.mark.parametrize("cambio", [
    {"Content descriptors": "1,3,5"}, {"Content descriptors": "2,4"}, {"Tags": "Action,Hentai"},
    {"Genres": "Utilities,Audio Production"}, {"Positive": "0", "Negative": "0"}, {"Name": "™"},
])
def test_deja_fuera_lo_de_adultos_los_programas_y_lo_vacio(tmp_path, cambio):
    assert list(steam.filas(archivo(tmp_path, cambio))) == []


def test_una_escena_subida_de_tono_no_saca_a_un_juego_conocido(tmp_path):
    fila = {"Name": "Ciudad Abierta", "Tags": "Open World,Sexual Content,Action,Nudity,Mature", "Content descriptors": "1,2,5"}
    assert [f["etiqueta"] for f in steam.filas(archivo(tmp_path, fila))] == [["Open World", "Action"]]


def test_errores_que_dicen_que_corregir(tmp_path):
    with pytest.raises(ErrorAtajo, match="faltan columnas: Tags"):
        list(steam.filas(archivo(tmp_path, {}, cabecera=[c for c in CABECERA if c != "Tags"])))
    with pytest.raises(ErrorAtajo, match="Fila 2.*Positive"):
        list(steam.filas(archivo(tmp_path, {"Positive": "muchas"})))
    ruta = archivo(tmp_path, {})
    ruta.write_text(ruta.read_text(encoding="utf-8") + "2,cortada\n", encoding="utf-8")
    with pytest.raises(ErrorAtajo, match="Fila 3.*cortado"):
        list(steam.filas(ruta))
    with pytest.raises(ErrorAtajo, match="Revisa la ruta"):
        list(steam.filas(tmp_path / "no.csv"))


def test_los_mas_resenados_primero_y_los_homonimos_con_anio(tmp_path):
    ruta = archivo(tmp_path, {"AppID": "1", "Positive": "5"}, {"AppID": "2", "Name": "Faro", "Release date": "2005"},
                   {"AppID": "3", "Name": "Otro", "Positive": "9999"}, {"AppID": "4", "Name": "Poco", "Positive": "1"})
    assert [(j["id"], j["juego"]) for j in steam.armar(ruta, 3)] == [
        ("3", "Otro"), ("2", "Faro (2005)"), ("1", "Faro (2023)")]


def test_traer_deja_el_catalogo_y_de_donde_salio(tmp_path):
    ruta, salida = archivo(tmp_path, {}, {"AppID": "2", "Name": "Puente"}), tmp_path / "nueva" / "catalogo.json"
    juegos = steam.traer(ruta, salida, date(2026, 12, 30), "prueba")
    assert catalogo.leer(salida) == juegos
    assert juegos[0]["genero"][0] == "Acción"
    fuente = (salida.parent / "FUENTE.md").read_text(encoding="utf-8")
    assert "2026-12-30" in fuente and steam.huella(ruta) in fuente and "MIT" in fuente


def test_un_catalogo_que_pesa_de_mas_no_se_guarda(tmp_path, monkeypatch):
    monkeypatch.setattr(steam, "MAXIMO_BYTES", 10)
    with pytest.raises(ErrorAtajo, match="tope"):
        steam.traer(archivo(tmp_path, {}), tmp_path / "c.json", date(2026, 12, 30), "prueba")
    assert not (tmp_path / "c.json").exists()


def test_bajar_exige_la_version_fijada_y_no_repite(tmp_path):
    destino, bajadas = tmp_path / "games.csv", []

    def abrir(pedido, timeout):
        bajadas.append(pedido.full_url)
        return io.BytesIO(b"contenido")

    with pytest.raises(ErrorAtajo, match="versión fijada"):
        steam.bajar(destino, abrir)
    assert not destino.exists()
    buena = hashlib.sha256(b"contenido").hexdigest()
    steam.bajar(destino, abrir, buena)
    steam.bajar(destino, abrir, buena)
    assert len(bajadas) == 2 and steam.VERSION in bajadas[0]
