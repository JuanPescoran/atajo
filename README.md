# <img src="web/public/favicon.svg" width="28" alt=""> Atajo

Escribes de 3 a 5 juegos que te gustaron y Atajo sugiere otros, mostrando qué comparte cada uno con los tuyos; es para quien quiere descubrir algo sin crear una cuenta ni tener historial.

**Antes de usarlo:** en la medición con usuarios sintéticos que tienden a jugar lo popular, recomendar simplemente lo más popular le gana a Atajo por mucho. Los números están abajo.

Nació de un proyecto universitario en grupo. Esta versión está escrita desde cero.

![La página con tres juegos elegidos y el camino de luz hasta el sugerido](docs/captura.png)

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

Eliges de 3 a 5 juegos y cada uno toma un color. La luz va de tus juegos a los atributos compartidos y de ahí a los sugeridos; al tocar uno queda solo su camino, con el aporte de cada atributo en %. En el celular se ve un camino por vez.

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
Al medirlo, un coseno entre atributos, mucho más simple, le ganaba con usuarios sin gustos populares; con gustos populares no se distinguían.
Ganó lo simple: hoy recomienda el coseno, y PageRank queda solo en la evaluación, como comparación.

Cada juego es la lista de sus atributos (saga, género, estudio o editor, plataforma y década) que comparte con al menos otro juego. Cada atributo pesa `ln(1 + N/n_a)`: `N` es la cantidad de juegos con algún atributo compartido y `n_a` cuántos tienen ese. Lo raro pesa más que lo común.

Doom y Doom II tienen los mismos atributos:

| Atributo | Juegos que lo tienen | Peso | Peso al cuadrado | Aporte |
|---|---|---|---|---|
| saga Doom | 2 | 4,723 | 22,31 | 39,0 % |
| estudio id Software | 2 | 4,723 | 22,31 | 39,0 % |
| género Disparos en primera persona | 14 | 2,829 | 8,00 | 14,0 % |
| década de 1990 | 56 | 1,606 | 2,58 | 4,5 % |
| plataforma PC | 70 | 1,432 | 2,05 | 3,6 % |

El coseno entre dos juegos es la suma de `peso²` de lo que comparten, dividida entre el largo de cada uno (la raíz de la suma de sus `peso²`). Aquí los dos largos son la raíz de 57,25, así que el coseno es 57,25 / 57,25 = 1.

El puntaje de un candidato es la suma de su coseno con cada uno de tus juegos. Cada término de esa suma es un atributo compartido con un juego tuyo, y su parte del total es el porcentaje que ves: **las razones son el cálculo mismo y suman 100**.

- No salen los juegos que diste ni dos de la misma saga seguidos; los empates se resuelven por identificador.
- Un juego que no comparte nada con los tuyos no se sugiere. Si salen menos de los pedidos, Atajo lo dice y explica por qué.

## Cómo se comprobó

- PageRank con dos nodos unidos y α = 0,85 da 0,540541 y 0,459459, como la cuenta a mano.
- NDCG: coincide con los tres ejemplos de [scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.ndcg_score.html) (0,696, 0,494 y 0,352).
- El puntaje y los porcentajes coinciden con el coseno calculado a mano en un catálogo de cuatro juegos.
- En PageRank la masa suma 1. En el producto, repetir da lo mismo y agregar un juego sin nada en común no cambia ni el orden ni los puntajes.
- TypeScript repite los puntajes y caminos de Python con tolerancia 1e-9.

### Medición

500 usuarios sintéticos con semilla 2026. Cada uno tiene dos gustos (atributos) y 8 juegos; se ocultan 3 y se intenta recuperarlos entre los 223 del catálogo. «Popularidad» cuenta los juegos de 2000 usuarios aparte; «pagerank» usa la misma regla de saga que el producto. Entre paréntesis va el intervalo del 95 % por remuestreo de usuarios.

**Con sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.067 (0.055 a 0.081) | 0.045 (0.036 a 0.054) |
| popularidad | 0.405 (0.381 a 0.430) | 0.357 (0.334 a 0.383) |
| pagerank | 0.077 (0.063 a 0.091) | 0.046 (0.037 a 0.055) |
| azar | 0.059 (0.047 a 0.070) | 0.036 (0.029 a 0.045) |

**Sin sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.129 (0.111 a 0.147) | 0.093 (0.080 a 0.108) |
| popularidad | 0.071 (0.058 a 0.085) | 0.048 (0.038 a 0.057) |
| pagerank | 0.113 (0.097 a 0.130) | 0.077 (0.065 a 0.090) |
| azar | 0.039 (0.029 a 0.049) | 0.027 (0.020 a 0.035) |

**Variantes en validación (diferencia de NDCG@10 contra el producto)**

| Variante | Con sesgo | Sin sesgo | ¿Se adoptó? |
|---|---|---|---|
| sin plataforma ni década | -0.002 (-0.010 a +0.006) | -0.020 (-0.030 a -0.010) | no |
| rareza al cuadrado | -0.002 (-0.007 a +0.002) | -0.011 (-0.018 a -0.005) | no |

Qué dicen:

- **Cuando los usuarios son de gustos populares, Atajo pierde contra recomendar lo popular** (Recall@10 0.338 menos). Tampoco se distingue ahí de PageRank ni del azar: los intervalos de esas diferencias incluyen el cero.
- Sin ese sesgo, Atajo le gana a popularidad, a PageRank y al azar.
- Atajo no usa ninguna señal de popularidad: no tiene datos de quién jugó qué.

Las dos variantes del coseno se probaron con otros 500 usuarios (semilla 2027). Una se adoptaba solo si su NDCG@10 subía con el intervalo entero sobre cero en algún escenario y no bajaba en ninguno. Ninguna lo logró: quitar plataforma y década, o elevar el peso al cuadrado, empeora sin sesgo.

### Datos

`datos/catalogo.json` tiene 223 juegos con la fuente en cada fila, sacados de dos listas de Wikipedia en inglés: [los considerados mejores](https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best) y [los más vendidos](https://en.wikipedia.org/wiki/List_of_best-selling_video_games) (CC BY-SA 4.0). Detalle en [datos/FUENTE.md](datos/FUENTE.md).

## Límites

- **La medición de prueba no está intacta:** el cambio de PageRank al coseno se decidió mirando esos mismos usuarios, así que la ventaja sobre PageRank puede estar algo inflada.
- Los usuarios sintéticos prueban que el algoritmo recupera lo sembrado, no que a una persona le guste. Además, sus gustos se siembran sobre los mismos atributos que usa el algoritmo, lo que favorece a Atajo y a PageRank.
- **Las filas del catálogo no se cotejaron a mano contra la página.** Las copió una herramienta automática de lectura web, que puede equivocarse.
- El catálogo es una selección pequeña: no están todas las filas de la lista de los mejores. De 1980 a 1996 se tomaron las primeras seis de cada año y unas pocas más; de 1997 en adelante, hasta cuatro por año.
- Los juegos que solo vienen de la lista de ventas no tienen género. Las plataformas que la página llama «Multi-platform» quedan vacías.
- Algunas sagas se deducen del título (campo `origen_saga`). La regla puede unir de más o de menos.
- `atajo traer` **nunca se probó contra Wikidata**: solo contra una respuesta escrita a mano con el formato documentado. Las propiedades de la consulta tampoco se verificaron en línea.
- Los nombres de los juegos están como en la fuente, en inglés. La búsqueda tolera un solo error de tecla y no conoce apodos ni siglas.
- La página muestra cinco sugeridos como máximo y pide al menos tres juegos; la orden de terminal acepta otros números.
- La página compilada no abre con doble clic: necesita un servidor, como GitHub Pages o `npm run ver`.
- La página se probó en un celular simulado, no en uno real ni con un lector de pantalla.

## Licencia

[MIT](LICENSE) para el código. La letra es [Sora](https://github.com/sora-xor/sora-font), bajo SIL Open Font License 1.1, incluida con el paquete `@fontsource-variable/sora`. Los datos derivados de Wikipedia se comparten con su licencia, CC BY-SA 4.0; los de Wikidata son CC0.
