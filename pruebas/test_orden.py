import json
import os
import subprocess
import sys

import pytest

from atajo import ErrorAtajo, casos, catalogo
from atajo.__main__ import MEDICION, elegir, principal, tabla


def cerca(a, b):
    if isinstance(a, dict):
        assert a.keys() == b.keys()
        for clave in a:
            cerca(a[clave], b[clave])
    elif isinstance(a, list):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            cerca(x, y)
    elif isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, abs=1e-9)
    else:
        assert a == b


def test_recomendar_desde_la_terminal(capsys):
    assert principal(["recomendar", "doom", "TETRIS", "the legend of zelda"]) == 0
    salida = capsys.readouterr().out
    assert "1. " in salida and "%" in salida


@pytest.mark.parametrize("juegos,mensaje", [
    (["doom", "tetris"], "de 3 a 5"), (["doom", "tetris", "noexiste"], "No encontré"),
    (["doom", "tetris", "mario"], "título completo"), (["doom", "DOOM", "tetris"], "repetido"),
])
def test_errores_de_la_terminal(juegos, mensaje, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    assert principal(["recomendar", *juegos]) == 1
    assert mensaje in capsys.readouterr().err


def test_si_hay_dos_pregunta():
    juegos = catalogo.leer()
    assert elegir(juegos, "mega man", lambda _: "2")["juego"].startswith("Mega Man")
    with pytest.raises(ErrorAtajo, match="opción"):
        elegir(juegos, "mega man", lambda _: "9")


def test_los_casos_de_paridad_estan_al_dia():
    guardados = json.loads(casos.SALIDA.read_text(encoding="utf-8"))
    cerca(json.loads(json.dumps(casos.casos(catalogo.leer()))), guardados)


def test_el_readme_muestra_la_medicion_publicada():
    medicion = json.loads(MEDICION.read_text(encoding="utf-8"))
    assert tabla(medicion) in (catalogo.RUTA.parents[1] / "README.md").read_text(encoding="utf-8")


def test_traer_guarda_en_una_carpeta_nueva(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("atajo.__main__.traer", lambda *_: catalogo.leer()[:3])
    destino = tmp_path / "salida" / "c.json"
    assert principal(["traer", "--salida", str(destino)]) == 0
    assert len(catalogo.leer(destino)) == 3


def test_una_sola_razon_de_mas_va_en_singular(capsys):
    assert principal(["recomendar", "doom", "tetris", "the legend of zelda", "--cuantos", "10"]) == 0
    salida = capsys.readouterr().out
    assert "y 1 razón más" in salida and "y 1 razones" not in salida


def test_cortar_la_salida_no_es_un_error():
    orden = [sys.executable, "-m", "atajo", "recomendar", "doom", "tetris", "the legend of zelda"]
    entorno = {**os.environ, "PYTHONPATH": str(catalogo.RUTA.parents[1] / "src"), "PYTHONUNBUFFERED": "1"}
    with subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=entorno) as proceso:
        proceso.stdout.close()
        errores = proceso.stderr.read()
    assert (proceso.returncode, errores) == (0, b"")
