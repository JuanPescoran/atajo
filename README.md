# <img src="web/public/favicon.svg" width="28" alt=""> Atajo

[![CI](https://github.com/JuanPescoran/atajo/actions/workflows/ci.yml/badge.svg)](https://github.com/JuanPescoran/atajo/actions/workflows/ci.yml)

Escribes de 3 a 5 juegos que te gustaron y Atajo sugiere otros, mostrando qué comparte cada uno con los tuyos; es para quien quiere descubrir algo sin crear una cuenta ni tener historial.

**Antes de usarlo:** en la medición con usuarios sintéticos que tienden a jugar lo popular, recomendar simplemente lo más popular le gana a Atajo por mucho. Los números están abajo.

Nació de un proyecto universitario en grupo. Esta versión está escrita desde cero.

![La página con tres juegos elegidos y el camino de luz hasta un sugerido](docs/captura.png)

[Demo](https://juanpescoran.github.io/atajo/) · **In English:** type three to five games you liked and get suggestions with the exact reason for each one: the shared attributes and how much each weighs, adding up to 100 %. It started with personalized PageRank, was measured, and moved to a simpler method that scored better. The evaluation is published even where it loses. Python for data and evaluation, TypeScript for the in-browser engine, with a parity test between both.

## Cómo probarlo

Necesitas Python 3.11 o superior. Si tu sistema no deja instalar fuera de un entorno virtual, crea uno antes.

```
python -m pip install -e .
atajo recomendar "Doom" "Tetris" "The Legend of Zelda"
```

La página, que calcula en tu navegador (Node 22.12 o superior, o 24 en adelante):

```
cd web
npm ci
npm run dev
```

Eliges de 3 a 5 juegos y cada uno toma un color. La luz va de tus juegos a los atributos compartidos y de ahí a los sugeridos. Abre con el camino del primero encendido, con el aporte de cada atributo en %; al tocar otro, cambia. En computadora los demás caminos quedan muy tenues; en el celular se ve uno por vez.

El recorrido de la página compilada necesita Playwright con Chromium, así que no corre en CI. Dentro de `web/`:

```
npm run compilar
python -m pip install playwright
python -m playwright install chromium
python pruebas/recorrido.py
```

Para las pruebas, desde la raíz:

```
python -m pip install --require-hashes -r requisitos-pruebas.txt
python -m pytest
```

Otras órdenes: `atajo medir` repite la evaluación, `atajo armar` rehace el catálogo, `atajo casos` regenera los casos que compara TypeScript y `atajo traer` arma un catálogo grande desde Wikidata. Un catálogo propio se usa con `atajo recomendar ... --catalogo archivo.json`.

## El cálculo del corazón

Atajo empezó con PageRank personalizado sobre un grafo de juegos y atributos.
Al medirlo, un coseno entre atributos, mucho más simple, salió mejor con usuarios sin gustos populares, y hoy es el que recomienda.
Con 20 semillas esa ventaja se mantiene en ese caso, pero no en todos; PageRank queda en la evaluación, como comparación.

Cada juego es la lista de sus atributos (saga, género, estudio o editor, plataforma y década) que comparte con al menos otro juego. Cada atributo pesa `ln(1 + N/n_a)`: `N` es la cantidad de juegos con algún atributo compartido y `n_a` cuántos tienen ese. Lo raro pesa más que lo común.

Doom y Doom II tienen los mismos atributos:

| Atributo | Juegos que lo tienen | Peso | Peso al cuadrado | Aporte |
|---|---|---|---|---|
| saga Doom | 2 | 4.723 | 22.31 | 38.9 % |
| estudio id Software | 2 | 4.723 | 22.31 | 39.0 % |
| género Disparos en primera persona | 14 | 2.829 | 8.00 | 14.0 % |
| década de 1990 | 56 | 1.606 | 2.58 | 4.5 % |
| plataforma PC | 70 | 1.432 | 2.05 | 3.6 % |

El coseno entre dos juegos es la suma de `peso²` de lo que comparten, dividida entre el largo de cada uno (la raíz de la suma de sus `peso²`). Aquí los dos largos son la raíz de 57.25, así que el coseno es 57.25 / 57.25 = 1.

El puntaje de un candidato es la suma de su coseno con cada uno de tus juegos. Cada término de esa suma es un atributo compartido con un juego tuyo, y su parte del total es el porcentaje que ves: **las razones son el cálculo mismo y suman 100**. Se muestran con un decimal: cada una se corta en las décimas y las que faltan para 100 van a las de mayor resto, la misma regla en Python y en TypeScript.

- No salen los juegos que diste ni dos de la misma saga seguidos; los empates se resuelven por identificador.
- Un juego que no comparte nada con los tuyos no se sugiere. Si salen menos de los pedidos, Atajo lo dice y explica por qué.

## Cómo se comprobó

- PageRank con dos nodos unidos y α = 0.85 da 0.540541 y 0.459459, como la cuenta a mano.
- NDCG: coincide con los tres ejemplos de [scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.ndcg_score.html) (0.696, 0.494 y 0.352).
- El puntaje y los porcentajes coinciden con el coseno calculado a mano en un catálogo de cuatro juegos.
- En PageRank la masa suma 1. En el producto, repetir da lo mismo y agregar un juego sin nada en común no cambia ni el orden ni los puntajes.
- TypeScript repite los puntajes y caminos de Python con tolerancia 1e-9, y los porcentajes mostrados exactamente.
- La consulta de `atajo traer` se ejecuta con rdflib sobre un grafo pequeño con nombres solo en inglés.

### Medición

La medición se repite con 20 semillas (2026 a 2045). En cada una, 500 usuarios sintéticos tienen dos gustos (atributos) y 8 juegos; se ocultan 3 y se intenta recuperarlos entre los 223 del catálogo. «popularidad» cuenta los juegos de 2,000 usuarios aparte; «pagerank» usa la misma regla de saga que el producto. Se mide además con gustos que no usan plataforma ni década, para ver cuánto depende el resultado de cómo se fabrican los usuarios. Cada celda es la media de las 20 semillas y, entre paréntesis, la peor y la mejor.

**Con sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.085 (0.066 a 0.116) | 0.057 (0.044 a 0.086) |
| popularidad | 0.396 (0.379 a 0.415) | 0.341 (0.326 a 0.357) |
| pagerank | 0.076 (0.051 a 0.099) | 0.048 (0.034 a 0.065) |
| azar | 0.047 (0.035 a 0.059) | 0.030 (0.021 a 0.036) |

**Sin sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.120 (0.107 a 0.143) | 0.085 (0.076 a 0.100) |
| popularidad | 0.070 (0.054 a 0.082) | 0.047 (0.038 a 0.058) |
| pagerank | 0.105 (0.093 a 0.119) | 0.068 (0.060 a 0.078) |
| azar | 0.045 (0.037 a 0.054) | 0.029 (0.024 a 0.036) |

**Con sesgo, gustos sin plataforma ni década**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.081 (0.063 a 0.123) | 0.055 (0.044 a 0.084) |
| popularidad | 0.413 (0.387 a 0.437) | 0.360 (0.339 a 0.383) |
| pagerank | 0.076 (0.057 a 0.099) | 0.049 (0.035 a 0.071) |
| azar | 0.046 (0.038 a 0.051) | 0.029 (0.023 a 0.035) |

**Sin sesgo, gustos sin plataforma ni década**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.110 (0.095 a 0.125) | 0.077 (0.065 a 0.086) |
| popularidad | 0.070 (0.060 a 0.085) | 0.045 (0.037 a 0.059) |
| pagerank | 0.104 (0.090 a 0.115) | 0.069 (0.057 a 0.079) |
| azar | 0.046 (0.037 a 0.061) | 0.029 (0.021 a 0.036) |

**En cuántas de las 20 semillas gana atajo (Recall@10 y NDCG@10)**

| Escenario | a popularidad | a pagerank | a azar |
|---|---|---|---|
| Con sesgo a lo popular | 0 y 0 | 15 y 16 | 20 y 20 |
| Sin sesgo a lo popular | 20 y 20 | 20 y 20 | 20 y 20 |
| Con sesgo, gustos sin plataforma ni década | 0 y 0 | 14 y 16 | 20 y 20 |
| Sin sesgo, gustos sin plataforma ni década | 20 y 20 | 16 y 18 | 20 y 20 |

**Variantes en validación (diferencia de NDCG@10 contra el producto)**

| Variante | Con sesgo | Sin sesgo | ¿Se adoptó? |
|---|---|---|---|
| sin plataforma ni década | -0.008 (-0.040 a +0.007), gana en 4 | -0.012 (-0.020 a -0.003), gana en 0 | no |
| rareza al cuadrado | -0.005 (-0.011 a +0.006), gana en 1 | -0.009 (-0.014 a -0.003), gana en 0 | no |

Qué dicen. Solo se afirma que un método le gana a otro si queda por encima en las 20 semillas:

- **Con gustos populares, Atajo pierde contra recomendar lo popular en las 20 semillas**, con o sin plataforma y década en los gustos, y por mucho.
- Atajo le gana al azar en las 20 semillas de los cuatro escenarios.
- Sin sesgo popular le gana a popularidad en las 20.
- **Frente a PageRank, depende.** Le gana en las 20 solo sin sesgo y con los gustos completos. Con sesgo gana en 15 de 20 (Recall); sin plataforma ni década en los gustos, en 16 sin sesgo y 14 con sesgo. Buena parte de su ventaja viene de que los usuarios sintéticos tienen gustos de plataforma y década.
- Atajo no usa ninguna señal de popularidad: no tiene datos de quién jugó qué.

Las dos variantes del coseno se probaron con 20 semillas que la medición no usa (3026 a 3045). Una se adoptaba solo si su NDCG@10 subía en las 20 de algún escenario y en ninguno bajaba en las 20. Ninguna lo logró.

### Datos

`datos/catalogo.json` tiene 223 juegos con la fuente en cada fila, sacados de dos listas de Wikipedia en inglés: [los considerados mejores](https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best) y [los más vendidos](https://en.wikipedia.org/wiki/List_of_best-selling_video_games) (CC BY-SA 4.0). Detalle en [datos/FUENTE.md](datos/FUENTE.md).

## Límites

- El cambio de PageRank al coseno se decidió mirando los usuarios de la semilla 2026, una de las 20.
- Los usuarios sintéticos prueban que el algoritmo recupera lo sembrado, no que a una persona le guste. Además, sus gustos se siembran sobre los mismos atributos que usa el algoritmo, lo que favorece a Atajo y a PageRank. El escenario sin plataforma ni década quita solo una parte de esa ventaja.
- Las filas las copió una herramienta automática de lectura web. Un revisor cotejó 30 al azar con las páginas, usando la misma clase de herramienta, y las 30 coincidían en los datos tomados de ellas; el resto no se cotejó.
- El catálogo es una selección pequeña: no están todas las filas de la lista de los mejores. De 1980 a 1996 se tomaron las primeras seis de cada año y unas pocas más; de 1997 en adelante, hasta cuatro por año.
- Los juegos que solo vienen de la lista de ventas no tienen género. Las plataformas que la página llama «Multi-platform» quedan vacías.
- Algunas sagas se deducen del título (campo `origen_saga`) y cuatro se nombraron a mano. Puede haber sagas sin marcar, y entonces dos de ellas pueden salir seguidas.
- `atajo traer` **nunca se probó contra Wikidata**: solo contra una respuesta escrita a mano con el formato documentado. Las propiedades de la consulta tampoco se verificaron en línea.
- Dos juegos con el mismo título se distinguen por el año, como «Título (2005)».
- Los nombres de los juegos están como en la fuente, en inglés. La búsqueda tolera un solo error de tecla y no conoce apodos ni siglas.
- La página y la orden de terminal piden de 3 a 5 juegos. La página muestra cinco sugeridos como máximo.
- La página compilada no abre con doble clic: necesita un servidor, como GitHub Pages o `npm run ver`.
- La página se probó en un celular simulado, no en uno real ni con un lector de pantalla.

## Licencia

[MIT](LICENSE) para el código. La letra es [Sora](https://github.com/sora-xor/sora-font), bajo SIL Open Font License 1.1, incluida con el paquete `@fontsource-variable/sora`. Los datos derivados de Wikipedia se comparten con su licencia, CC BY-SA 4.0; los de Wikidata son CC0.
