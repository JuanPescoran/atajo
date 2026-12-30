import argparse
import json
import os
import sys
from pathlib import Path

from atajo import ErrorAtajo, armar, casos, catalogo
from atajo.medir import ESCENARIOS, METODOS, medir
from atajo.nucleo import aviso, construir_grafo, razon, recomendar
from atajo.texto import buscar
from atajo.traer import traer

MEDICION = catalogo.RUTA.parent / "medicion.json"
NOMBRES_ESCENARIOS = {
    "con_sesgo": "Con sesgo a lo popular", "sin_sesgo": "Sin sesgo a lo popular",
    "con_sesgo_sin_contexto": "Con sesgo, gustos sin plataforma ni década",
    "sin_sesgo_sin_contexto": "Sin sesgo, gustos sin plataforma ni década",
}


def elegir(juegos, nombre, preguntar=None):
    """Convierte un nombre escrito en un juego; si calzan varios, pregunta."""
    hallados = buscar(juegos, nombre)
    if len(hallados) == 1:
        return hallados[0]
    if not hallados:
        raise ErrorAtajo(f"No encontré «{nombre}» en el catálogo de {len(juegos)} juegos; prueba con otro nombre.")
    opciones = hallados[:8]
    if preguntar is None:
        titulos = "; ".join(j["juego"] for j in opciones)
        raise ErrorAtajo(f"«{nombre}» calza con {len(hallados)} juegos: {titulos}. Escribe el título completo.")
    print(f"«{nombre}» puede ser:")
    for n, juego in enumerate(opciones, 1):
        print(f"  {n}. {juego['juego']}")
    respuesta = preguntar("¿Cuál? Escribe el número: ").strip()
    if not respuesta.isdecimal() or not 1 <= int(respuesta) <= len(opciones):
        raise ErrorAtajo(f"«{respuesta}» no es una opción; escribe un número del 1 al {len(opciones)}.")
    return opciones[int(respuesta) - 1]


def _recomendar(args):
    juegos = catalogo.leer(args.catalogo)
    if not 3 <= len(args.juegos) <= 5:
        raise ErrorAtajo(f"Escribe de 3 a 5 juegos entre comillas; llegaron {len(args.juegos)}.")
    preguntar = input if sys.stdin.isatty() else None
    elegidos = [elegir(juegos, n, preguntar)["id"] for n in args.juegos]
    nombres = {j["id"]: j["juego"] for j in juegos}
    print("Partes de: " + ", ".join(nombres[e] for e in elegidos))
    grafo = construir_grafo(juegos)
    lista = recomendar(grafo, elegidos, cuantos=args.cuantos)
    for n, sugerido in enumerate(lista, 1):
        print(f"\n{n}. {sugerido['juego']}")
        for fila in sugerido["camino"][:3]:
            print(f"   {razon(fila, nombres)}")
        resto = sugerido["camino"][3:]
        if resto:
            cuantas = "1 razón más" if len(resto) == 1 else f"{len(resto)} razones más"
            suma = f"{sum(f['porcentaje'] for f in resto):.1f}".replace(".", ",")
            print(f"   y {cuantas}: {suma} %")
    if falta := aviso(grafo, elegidos, lista, args.cuantos):
        print(f"\n{falta}")


def _signo(x):
    return f"{x:+.3f}"


def tabla(medicion):
    """La medición en tablas de texto con formato Markdown."""
    total = len(medicion["parametros"]["semillas"])
    lineas = []
    for escenario in ESCENARIOS:
        datos = medicion["escenarios"][escenario]["metodos"]
        lineas += [f"**{NOMBRES_ESCENARIOS[escenario]}**", "", "| Método | Recall@10 | NDCG@10 |", "|---|---|---|"]
        for metodo in METODOS:
            celdas = [f"{d['media']:.3f} ({d['bajo']:.3f} a {d['alto']:.3f})"
                      for d in (datos[metodo]["recall"], datos[metodo]["ndcg"])]
            lineas.append(f"| {metodo} | {celdas[0]} | {celdas[1]} |")
        lineas.append("")
    otros = [m for m in METODOS if m != "atajo"]
    lineas += [f"**En cuántas de las {total} semillas gana atajo (Recall@10 y NDCG@10)**", "",
               "| Escenario | " + " | ".join(f"a {m}" for m in otros) + " |", "|---" * (len(otros) + 1) + "|"]
    for escenario in ESCENARIOS:
        gana = medicion["escenarios"][escenario]["victorias"]["atajo"]
        celdas = " | ".join(f"{gana[m]['recall']} y {gana[m]['ndcg']}" for m in otros)
        lineas.append(f"| {NOMBRES_ESCENARIOS[escenario]} | {celdas} |")
    lineas += ["", "**Variantes en validación (diferencia de NDCG@10 contra el producto)**", "",
               "| Variante | Con sesgo | Sin sesgo | ¿Se adoptó? |", "|---|---|---|---|"]
    for variante in medicion["variantes"]:
        celdas = [f"{_signo(d['media'])} ({_signo(d['bajo'])} a {_signo(d['alto'])}), gana en {d['victorias']}"
                  for d in (variante["escenarios"][e]["ndcg"] for e in ("con_sesgo", "sin_sesgo"))]
        adoptada = "sí" if variante["mejora"] else "no"
        lineas.append(f"| {variante['nombre']} | {celdas[0]} | {celdas[1]} | {adoptada} |")
    lineas.append("")
    return "\n".join(lineas)


def _medir(args):
    resultado = medir(catalogo.leer())
    if args.comprobar:
        if resultado != json.loads(MEDICION.read_text(encoding="utf-8")):
            raise ErrorAtajo("datos/medicion.json ya no coincide; corre «atajo medir» y actualiza el README.")
        print("datos/medicion.json coincide con lo que da el código.")
        return
    MEDICION.write_text(json.dumps(resultado, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(tabla(resultado))


def _traer(args):
    juegos = traer(args.paginas, args.tamano, args.pausa)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    armar.escribir(juegos, args.salida)
    print(f"{len(juegos)} juegos guardados en {args.salida}")


def _armar(_):
    juegos = armar.armar()
    armar.escribir(juegos)
    print(f"{len(juegos)} juegos guardados en {catalogo.RUTA}")


def _casos(_):
    casos.escribir(catalogo.leer())
    print(f"Casos de paridad guardados en {casos.SALIDA}")


def _argumentos(argv):
    raiz = argparse.ArgumentParser(prog="atajo", description="Recomienda juegos y muestra el camino.")
    ordenes = raiz.add_subparsers(required=True, metavar="orden")
    orden = ordenes.add_parser("recomendar", help="sugiere juegos a partir de 3 a 5 que te gustaron")
    orden.add_argument("juegos", nargs="+")
    orden.add_argument("--cuantos", type=int, default=5)
    orden.add_argument("--catalogo", type=Path, default=catalogo.RUTA)
    orden.set_defaults(hacer=_recomendar)
    orden = ordenes.add_parser("medir", help="repite la evaluación")
    orden.add_argument("--comprobar", action="store_true", help="compara con datos/medicion.json sin escribir")
    orden.set_defaults(hacer=_medir)
    orden = ordenes.add_parser("traer", help="arma un catálogo grande desde Wikidata")
    orden.add_argument("--salida", type=Path, default=Path("catalogo-wikidata.json"))
    orden.add_argument("--paginas", type=int, default=20)
    orden.add_argument("--tamano", type=int, default=500)
    orden.add_argument("--pausa", type=float, default=5)
    orden.set_defaults(hacer=_traer)
    ordenes.add_parser("armar", help="rehace el catálogo desde datos/crudo").set_defaults(hacer=_armar)
    ordenes.add_parser("casos", help="genera los casos que repite TypeScript").set_defaults(hacer=_casos)
    return raiz.parse_args(argv)


def principal(argv=None):
    """Punto de entrada de la orden «atajo»."""
    for salida in (sys.stdout, sys.stderr):
        salida.reconfigure(errors="replace")
    args = _argumentos(argv)
    try:
        args.hacer(args)
    except ErrorAtajo as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except OSError as error:
        print(f"Error: no pude leer o escribir {error.filename}: {error.strerror}.", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("Cancelado.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal())
