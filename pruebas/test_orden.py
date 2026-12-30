import json
import os
import subprocess
import sys

import pytest

from atajo import ErrorAtajo, casos, catalogo
from atajo.__main__ import MEDICION, elegir, principal, tabla

NOMBRES = ["PUENTE ROJO", "nube de", "bosque cobre"]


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


@pytest.fixture
def chico(tmp_path):
    ruta = tmp_path / "catalogo.json"
    catalogo.escribir(casos.muestra(), ruta)
    return str(ruta)


def test_recomendar_desde_la_terminal(chico, capsys):
    assert principal(["recomendar", *NOMBRES, "--catalogo", chico]) == 0
    salida = capsys.readouterr().out
    assert "1. " in salida and "es muy conocido" in salida


@pytest.mark.parametrize("juegos,mensaje", [
    (NOMBRES[:2], "de 3 a 5"), ([*NOMBRES[:2], "noexiste"], "No encontré"), ([NOMBRES[0], "Puente Rojo", NOMBRES[1]], "repetido"),
    ([*NOMBRES[:2], "faro perdido"], "título completo"),
])
def test_errores_de_la_terminal(juegos, mensaje, chico, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    assert principal(["recomendar", *juegos, "--catalogo", chico]) == 1
    assert mensaje in capsys.readouterr().err


def test_si_hay_varios_pregunta():
    juegos = casos.muestra()
    assert elegir(juegos, "faro perdido", lambda _: "2")["juego"] == "Faro Perdido (2021)"
    with pytest.raises(ErrorAtajo, match="opción"):
        elegir(juegos, "faro perdido", lambda _: "99")


def test_los_casos_de_paridad_estan_al_dia():
    guardados = json.loads(casos.SALIDA.read_text(encoding="utf-8"))
    cerca(json.loads(json.dumps(casos.casos(casos.muestra()))), guardados)
    assert catalogo.leer(casos.CATALOGO_DE_PRUEBA) == casos.muestra()
    assert catalogo.leer(casos.CATALOGO_DE_MUESTRA) == casos.armar(casos.MUESTRA_REAL)


def test_el_readme_muestra_la_medicion_publicada():
    medicion = json.loads(MEDICION.read_text(encoding="utf-8"))
    assert tabla(medicion) in (catalogo.RUTA.parents[1] / "README.md").read_text(encoding="utf-8")


def test_cortar_la_salida_no_es_un_error(chico):
    orden = [sys.executable, "-m", "atajo", "recomendar", *NOMBRES, "--catalogo", chico]
    entorno = {**os.environ, "PYTHONPATH": str(catalogo.RUTA.parents[1] / "src"), "PYTHONUNBUFFERED": "1"}
    with subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=entorno) as proceso:
        proceso.stdout.close()
        errores = proceso.stderr.read()
    assert (proceso.returncode, errores) == (0, b"")
