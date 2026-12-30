import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from atajo import ErrorAtajo, casos, catalogo, jugadores, steam
from atajo.medir import METODOS, cruzar, medir
from atajo.nucleo import aviso, construir_grafo, razon, recomendar
from atajo.texto import buscar

MEDICION = catalogo.RUTA.parent / "medicion.json"
NOMBRES = {"azar": "Al azar", "popular_jugadores": "Popular (jugadores)", "popular_resenas": "Popular (reseñas)",
           "parecido": "Solo parecido", "colaborativo": "Colaborativo por coseno", "mezcla": "Mezcla (reseñas)",
           "mezcla_jugadores": "Mezcla (jugadores)"}
CSV_STEAM = jugadores.CACHE / "steam-games.csv"
CSV_JUGADORES = jugadores.CACHE / "steam-200k.csv"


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


def leer_medicion(ruta=MEDICION):
    """La medición publicada; de ahí sale el λ por defecto."""
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ErrorAtajo(f"No pude leer {ruta}; corre «atajo medir» o indica «--lambda».") from error


def _recomendar(args):
    juegos = catalogo.leer(args.catalogo)
    if not 3 <= len(args.juegos) <= 5:
        raise ErrorAtajo(f"Escribe de 3 a 5 juegos entre comillas; llegaron {len(args.juegos)}.")
    lam = leer_medicion()["lambda"] if args.lam is None else args.lam
    preguntar = input if sys.stdin.isatty() else None
    elegidos = [elegir(juegos, n, preguntar)["id"] for n in args.juegos]
    nombres = {j["id"]: j["juego"] for j in juegos}
    print("Partes de: " + ", ".join(nombres[e] for e in elegidos))
    lista = recomendar(construir_grafo(juegos), elegidos, lam, args.cuantos)
    for n, sugerido in enumerate(lista, 1):
        print(f"\n{n}. {sugerido['juego']}")
        popular = [f for f in sugerido["camino"] if f["tipo"] == "popularidad"]
        demas = [f for f in sugerido["camino"] if f["tipo"] != "popularidad"]
        for fila in popular + demas[:3]:
            print(f"   {razon(fila, nombres)}")
        if resto := demas[3:]:
            cuantas = "1 razón más" if len(resto) == 1 else f"{len(resto)} razones más"
            print(f"   y {cuantas}: {sum(f['porcentaje'] for f in resto):.1f} %")
    if falta := aviso(lista, args.cuantos):
        print(f"\n{falta}")


def tabla(medicion):
    """La medición en tablas de texto con formato Markdown."""
    def celda(d, signo=""):
        return f"{d['media']:{signo}.3f} ({d['bajo']:{signo}.3f} a {d['alto']:{signo}.3f})"

    lineas = ["| Método | NDCG@10 | Recall@10 | Juegos distintos | Percentil de reseñas |", "|---|---|---|---|---|"]
    for metodo in METODOS:
        d = medicion["metodos"][metodo]
        lineas.append(f"| {NOMBRES[metodo]} | {celda(d['ndcg'])} | {celda(d['recall'])} | {d['distintos']} "
                      f"| {d['conocidos']:.2f} |")
    lineas += ["", "| Diferencia de NDCG@10 | Media e intervalo |", "|---|---|"]
    lineas += [f"| {NOMBRES[d['de']]} menos {NOMBRES[d['contra']]} | {celda(d, '+')} |"
               for d in medicion["diferencias_ndcg"]]
    return "\n".join(lineas) + "\n"


def _medir(args):
    personas = jugadores.leer(args.jugadores)
    juegos, personas, cruce = cruzar(steam.filas(args.steam), personas)
    resultado = medir(juegos, personas)
    resultado["datos"] = {"sha256_steam": steam.huella(args.steam), "sha256_jugadores": steam.huella(args.jugadores),
                          **cruce}
    args.salida.write_text(json.dumps(resultado, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(tabla(resultado))
    print(f"λ elegido: {resultado['lambda']}" + ("" if resultado["cumple_la_regla"] else
          " (ningún λ cumple la regla; es el de más NDCG)"))
    print(f"Nombres jugados: {cruce['nombres_jugados']}; no se encontraron: {cruce['perdidos']}.")


def _jugadores(args):
    print(f"Guardado en {jugadores.bajar(args.salida, args.csv)}")


def _traer(args):
    ruta, origen = args.csv, f"archivo local «{args.csv.name}»" if args.csv else steam.DIRECCION
    if ruta is None:
        ruta = steam.bajar(CSV_STEAM)
    juegos = steam.traer(ruta, args.salida, date.today(), origen, args.cuantos)
    print(f"{len(juegos)} juegos guardados en {args.salida} ({args.salida.stat().st_size} bytes)")


def _casos(_):
    casos.escribir()
    print(f"Casos de paridad guardados en {casos.SALIDA}")


def _argumentos(argv):
    raiz = argparse.ArgumentParser(prog="atajo", description="Recomienda juegos y muestra las razones.")
    ordenes = raiz.add_subparsers(required=True, metavar="orden")
    orden = ordenes.add_parser("recomendar", help="sugiere juegos a partir de 3 a 5 que te gustaron")
    orden.add_argument("juegos", nargs="+")
    orden.add_argument("--cuantos", type=int, default=5)
    orden.add_argument("--lambda", dest="lam", type=float, help="0 busca lo parecido; 1, lo conocido")
    orden.add_argument("--catalogo", type=Path, default=catalogo.RUTA)
    orden.set_defaults(hacer=_recomendar)
    orden = ordenes.add_parser("traer", help="arma el catálogo desde el CSV de Steam")
    orden.add_argument("--csv", type=Path, help="games.csv ya bajado; sin esto se baja de Hugging Face")
    orden.add_argument("--salida", type=Path, default=catalogo.RUTA)
    orden.add_argument("--cuantos", type=int, default=steam.CUANTOS)
    orden.set_defaults(hacer=_traer)
    orden = ordenes.add_parser("jugadores", help="baja las partidas con las que se mide")
    orden.add_argument("--csv", type=Path, help="steam-200k.csv ya bajado")
    orden.add_argument("--salida", type=Path, default=CSV_JUGADORES)
    orden.set_defaults(hacer=_jugadores)
    orden = ordenes.add_parser("medir", help="repite la evaluación con jugadores reales")
    orden.add_argument("--steam", type=Path, default=CSV_STEAM)
    orden.add_argument("--jugadores", type=Path, default=CSV_JUGADORES)
    orden.add_argument("--salida", type=Path, default=MEDICION)
    orden.set_defaults(hacer=_medir)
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
