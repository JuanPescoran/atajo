import json
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

from atajo import ErrorAtajo
from atajo.catalogo import validar
from atajo.traer import AGENTE, consulta, convertir, pedir, traer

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
    assert [j["juego"] for j in juegos] == ["Juego de ejemplo uno (1993)", "Sample game two", "Juego de ejemplo uno (2016)"]
    assert juegos[0]["plataforma"] == ["Wii", "computadora personal"]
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


def test_la_consulta_pide_el_nombre_en_espanol_o_en_ingles_valor_por_valor():
    rdflib = pytest.importorskip("rdflib")
    prefijos = {"wd": "http://www.wikidata.org/entity/", "wdt": "http://www.wikidata.org/prop/direct/",
                "wikibase": "http://wikiba.se/ontology#", "rdfs": "http://www.w3.org/2000/01/rdf-schema#"}
    cabecera = "".join(f"@prefix {p}: <{u}> .\n" for p, u in prefijos.items())
    grafo = rdflib.Graph().parse(data=cabecera + """
        wd:Q1 wdt:P31 wd:Q7889 ; wikibase:sitelinks 30 ; rdfs:label "Uno"@es, "One"@en ; wdt:P400 wd:P1, wd:P2, wd:P3 ;
            wdt:P577 "1990-01-01T00:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
        wd:P1 rdfs:label "computadora personal"@es, "personal computer"@en .
        wd:P2 rdfs:label "PlayStation 2"@en .
        wd:P3 rdfs:label "Wii"@en .
    """, format="turtle")
    filas = grafo.query(consulta(10, 0), initNs=prefijos)
    [fila] = [{str(v): {"value": str(f[v])} for v in filas.vars if f[v] is not None} for f in filas]
    assert convertir([fila])[0]["plataforma"] == ["PlayStation 2", "Wii", "computadora personal"]


def test_los_homonimos_no_se_pierden():
    def fila(q, anio=None):
        datos = {"juego": {"value": f"http://www.wikidata.org/entity/{q}"}, "nombreEn": {"value": "Twin"}}
        return {**datos, **({"anio": {"value": anio}} if anio else {})}

    juegos = convertir([fila("Q1", "1990"), fila("Q2", "2005"), fila("Q3", "2005"), fila("Q4"), fila("Q1", "1990")])
    assert [j["juego"] for j in juegos] == ["Twin (1990)", "Twin (2005)", "Twin (2005, Q3)", "Twin (Q4)"]
    assert validar(juegos)
