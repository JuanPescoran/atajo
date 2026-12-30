"""Recorre la página compilada en celular y computadora. Necesita Playwright con Chromium; no corre en CI.

Uso, desde web/ y después de `npm run compilar`: python pruebas/recorrido.py
"""

import functools
import http.server
import os
import pathlib
import shutil
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright


class Mudo(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def recorrer(navegador, url, ancho, alto, quieto):
    contexto = navegador.new_context(
        viewport={"width": ancho, "height": alto},
        has_touch=ancho < 900,
        is_mobile=ancho < 900,
        reduced_motion="reduce" if quieto else "no-preference",
    )
    pagina = contexto.new_page()
    consola, fuera = [], []
    pagina.on("console", lambda m: consola.append(m.text))
    pagina.on("pageerror", lambda e: consola.append(str(e)))
    pagina.on("request", lambda r: fuera.append(r.url) if not r.url.startswith(url) else None)
    pagina.goto(url)
    juegos = pagina.get_by_role("combobox")
    destino = pagina.locator(".destino:visible")
    expect(juegos).to_have_count(3)
    expect(destino.first).to_contain_text("EarthBound")

    pagina.get_by_role("button", name="Vaciar").click()
    expect(pagina.get_by_role("status")).to_have_text("Faltan 3 juegos para encender el camino.")
    for i, texto in enumerate(["doo", "tetrsi", "chrono tri"]):
        juegos.nth(i).fill(texto)
        expect(juegos.nth(i)).to_have_attribute("aria-expanded", "true")
        juegos.nth(i).press("Enter")
    expect(juegos.nth(1)).to_have_value("Tetris")
    expect(destino.first).to_be_visible()

    primero = destino.first.inner_text()
    if ancho < 900:
        pagina.get_by_role("button", name="Sugerido siguiente").press("Enter")
        assert destino.first.inner_text() != primero
    else:
        expect(destino.first).to_have_attribute("aria-pressed", "true")
        expect(pagina.locator("svg.luz g:not(.tenue)").first).to_be_attached()
        expect(pagina.locator("svg.luz g.tenue").first).to_be_attached()
        destino.nth(1).press("Enter")
        expect(destino.nth(1)).to_have_attribute("aria-pressed", "true")
        expect(destino.first).to_have_attribute("aria-pressed", "false")
    expect(pagina.locator(".razones h2")).to_be_visible()

    juegos.nth(1).fill("Doom")
    juegos.nth(1).press("Enter")
    expect(pagina.get_by_text("Ya está arriba; elige otro.")).to_be_visible()
    juegos.nth(1).fill("<img src=x>")
    expect(pagina.get_by_text("No está entre los 223 del catálogo")).to_be_visible()
    assert pagina.locator("img").count() == 0

    pagina.get_by_role("button", name="+ Otro juego").click()
    pagina.get_by_role("button", name="+ Otro juego").click()
    expect(juegos).to_have_count(5)
    pagina.get_by_role("button", name="Quitar el juego 5").click()
    expect(juegos).to_have_count(4)

    expect(pagina.locator("#medicion table")).to_have_count(4)
    expect(pagina.locator(".respuesta li")).to_have_count(4)
    expect(pagina.locator(".respuesta")).to_contain_text("pierde en 20 de 20")
    expect(pagina.locator(".respuesta")).to_contain_text("gana en 20 de 20")
    expect(pagina.locator("#medicion")).to_contain_text("0.396")
    assert pagina.evaluate("document.documentElement.scrollWidth") <= ancho, "desborda a lo ancho"
    if quieto:
        assert pagina.evaluate("document.getAnimations().length") == 0, "se mueve con movimiento reducido"
    assert not consola, consola
    assert not fuera, fuera
    contexto.close()


def main():
    compilado = pathlib.Path(__file__).parent.parent / "dist"
    if not (compilado / "index.html").is_file():
        sys.exit("No existe web/dist; corre antes: npm run compilar")
    with tempfile.TemporaryDirectory() as raiz:
        shutil.copytree(compilado, pathlib.Path(raiz) / "atajo")
        servidor = http.server.ThreadingHTTPServer(("localhost", 0), functools.partial(Mudo, directory=raiz))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            sin_caja = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
            navegador = p.chromium.launch(args=sin_caja)
            for ancho, alto, quieto in ((360, 640, False), (1280, 800, False), (360, 640, True)):
                recorrer(navegador, f"http://localhost:{servidor.server_address[1]}/atajo/", ancho, alto, quieto)
                print(f"bien: {ancho}x{alto}{' sin movimiento' if quieto else ''}")
            navegador.close()
        servidor.shutdown()


if __name__ == "__main__":
    main()
