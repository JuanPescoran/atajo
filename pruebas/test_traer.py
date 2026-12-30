import json
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

from atajo import ErrorAtajo
from atajo.traer import AGENTE, pedir, traer

GRABADO = (Path(__file__).parent / "grabado" / "wikidata.json").read_bytes()


def fallo(codigo, cabeceras=None):
    return urllib.error.HTTPError("u", codigo, "x", cabeceras or {}, None)


def servicio(*respuestas):
    pendientes, pedidos = list(respuestas), []

    def enviar(pedido):
        pedidos.append(pedido)
        respuesta = pendientes.pop(0)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    return enviar, pedidos


def test_convierte_la_respuesta_y_se_identifica():
    enviar, pedidos = servicio(GRABADO)
    juegos = traer(tamano=500, enviar=enviar, esperar=None)
    assert [j["juego"] for j in juegos] == ["Juego de ejemplo uno", "Sample game two", "Juego de ejemplo uno (2016)"]
    assert juegos[0]["plataforma"] == ["Consola D", "PC"]
    assert juegos[0]["fuente"] == ["http://www.wikidata.org/entity/Q1000001"]
    assert pedidos[0].get_header("User-agent") == AGENTE


def test_pagina_espera_y_reintenta():
    pausas = []
    vacia = json.dumps({"results": {"bindings": []}}).encode()
    enviar, pedidos = servicio(fallo(429, {"Retry-After": "7"}), GRABADO, urllib.error.URLError("x"), vacia)
    assert len(traer(tamano=4, pausa=5, enviar=enviar, esperar=pausas.append)) == 3
    assert pausas == [7, 5, 10]
    assert "OFFSET 4" in urllib.parse.unquote_plus(pedidos[-1].full_url)


@pytest.mark.parametrize("respuestas,mensaje", [
    ([fallo(400)], "400"), ([fallo(503)] * 4, "503"), ([urllib.error.URLError("x")] * 4, "conexión"),
    ([b"<html>"], "JSON"),
])
def test_errores_con_mensaje(respuestas, mensaje):
    enviar, _ = servicio(*respuestas)
    with pytest.raises(ErrorAtajo, match=mensaje):
        pedir("x", enviar, lambda _: None)


def test_parametros_malos():
    with pytest.raises(ErrorAtajo, match="paginas"):
        traer(paginas=0)
