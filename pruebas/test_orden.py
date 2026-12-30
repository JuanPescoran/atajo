import json

import pytest

from atajo import ErrorAtajo, casos, catalogo
from atajo.__main__ import elegir, principal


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
