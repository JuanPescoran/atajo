# <img src="web/public/favicon.svg" width="28" alt=""> Atajo

[![CI](https://github.com/JuanPescoran/atajo/actions/workflows/ci.yml/badge.svg)](https://github.com/JuanPescoran/atajo/actions/workflows/ci.yml)

> **Cerrado el 31 de diciembre de 2026.** La siguiente idea, encontrar un juego para todo un grupo, se midió antes de construirla con 80 grupos de jugadores reales de Steam. Encontró uno que ya le gustaba a la mitad en 47; pedírselo a Claude, en 52; la lista de los más conocidos, en 42. El código queda como referencia; [el detalle](docs/decisiones.md#por-qué-se-cerró).

Escribes de 3 a 5 juegos de Steam que te gustaron y Atajo sugiere otros, con la razón exacta de cada uno; es para quien quiere descubrir algo sin crear una cuenta ni entregar su historial.

Nació de un proyecto universitario en grupo. Esta versión está escrita desde cero.

![La página con tres juegos elegidos y el camino de luz hasta un sugerido](docs/captura.png)

<sub>Con la muestra de 46 juegos que trae el repositorio.</sub>

[Demo](https://juanpescoran.github.io/atajo/) · **In English:** type three to five Steam games you liked and get suggestions with the exact reason for each one, adding up to 100 %. A slider trades hidden gems for well-known games, and popularity is shown as a reason instead of being hidden. The first version lost to a plain "most popular" list; this one was measured on 1,090 real Steam players with cross-validation and beats the most-reviewed list, though it still loses to methods that know what other people play. Python for data and evaluation, TypeScript for the in-browser engine, with a parity test between both.

## Cómo probarlo

La [demo](https://juanpescoran.github.io/atajo/) trae los 3,000 juegos. En tu computadora necesitas Python 3.11 o superior y, para la página, Node 22.12 o superior.

```
python -m pip install -e .
atajo traer
atajo recomendar "Hollow Knight" "Dead Cells" "Celeste"
```

`atajo traer` baja 549 MB una sola vez y arma `datos/catalogo.json`, que no se sube al repositorio. Con `--lambda 0` salen los más escondidos y con `--lambda 1` los más conocidos.

```
cd web
npm ci
npm run dev
```

Sin el catálogo, la página usa una muestra de 46 juegos, y lo dice.

Pruebas, desde la raíz: `python -m pip install --require-hashes -r requisitos-pruebas.txt` y `python -m pytest`. En `web/`: `npm run tipos` y `npm run pruebas`. Para repetir la medición: `atajo jugadores` y `atajo medir`, que tarda un par de minutos.

## El cálculo del corazón

Cada juego es la lista de sus etiquetas, géneros, estudio y editor. Cada atributo pesa `ln(1 + N/n_a)`, donde `n_a` es cuántos juegos lo tienen: lo raro pesa más. El **parecido** con tus juegos es la suma de los cosenos, y lo **conocido** es `ln(1 + reseñas)`. Los dos se llevan a una escala de 0 a 1 entre los candidatos y se mezclan:

```
puntaje = (1 − λ) · parecido + λ · conocido
```

Las razones son los términos de esa suma, así que **no son una explicación aparte: son el cálculo**, y suman 100. Si un juego sale sobre todo porque es famoso, Atajo lo dice: «es conocido, 48 %». Un juego que no comparte nada con los tuyos no entra, por famoso que sea.

Tú mueves λ con el control «más escondidos ↔ más conocidos». El valor inicial, 60 de 100, salió de una regla escrita antes de medir: el más variado que no pierde contra la lista de los más reseñados.

## Cómo se comprobó

La primera versión solo miraba el parecido, se probaba con usuarios inventados y perdía contra recomendar lo popular. Esta se mide con 1,090 personas reales de Steam que jugaron al menos 8 juegos una hora o más. A cada una se le toman 4 juegos al azar y se mira si los demás aparecen entre 10 sugeridos. Es validación cruzada de 5 partes: nadie está a la vez en lo que se usa para elegir λ y en lo que se mide. Entre paréntesis va el intervalo del 95 %, remuestreando personas.

| Método | NDCG@10 | Recall@10 | Juegos distintos | Percentil de reseñas |
|---|---|---|---|---|
| Al azar | 0.010 (0.008 a 0.013) | 0.010 (0.008 a 0.013) | 2,099 | 0.50 |
| Popular (jugadores) | 0.321 (0.308 a 0.333) | 0.310 (0.299 a 0.322) | 15 | 0.99 |
| Popular (reseñas) | 0.247 (0.235 a 0.259) | 0.231 (0.220 a 0.241) | 13 | 1.00 |
| Solo parecido | 0.121 (0.113 a 0.130) | 0.117 (0.109 a 0.126) | 1,196 | 0.73 |
| Colaborativo por coseno | 0.282 (0.270 a 0.295) | 0.269 (0.257 a 0.281) | 1,095 | 0.86 |
| Mezcla (reseñas) | 0.270 (0.259 a 0.282) | 0.259 (0.249 a 0.270) | 472 | 0.97 |
| Mezcla (jugadores) | 0.331 (0.319 a 0.343) | 0.315 (0.304 a 0.327) | 308 | 0.97 |

| Diferencia de NDCG@10 | Media e intervalo |
|---|---|
| Mezcla (reseñas) menos Popular (reseñas) | +0.023 (+0.012 a +0.035) |
| Mezcla (jugadores) menos Popular (jugadores) | +0.010 (+0.002 a +0.019) |
| Mezcla (reseñas) menos Popular (jugadores) | -0.050 (-0.062 a -0.038) |
| Solo parecido menos Popular (reseñas) | -0.126 (-0.141 a -0.111) |
| Mezcla (reseñas) menos Colaborativo por coseno | -0.012 (-0.026 a +0.001) |

Qué dice:

- **Contra los más reseñados, gana** por +0.023 (+0.012 a +0.035) de NDCG@10, y reparte sus sugerencias entre 472 juegos en vez de 13.
- **Contra los más jugados por esas mismas personas, pierde** por -0.050 (-0.062 a -0.038). Ese dato exige saber qué juega la gente, y Atajo no lo tiene.
- **Contra «quien jugó esto también jugó…», empata** por -0.012 (-0.026 a +0.001). También necesita el historial de otros.
- Si Atajo tuviera ese historial, la misma mezcla gana contra lo más jugado por +0.010 (+0.002 a +0.019).

Además: Python y TypeScript dan el mismo puntaje con tolerancia de 1e-9 y los mismos porcentajes; las propiedades se prueban con entradas al azar, y la medición se repite en GitHub en cada PR que toca los datos o el cálculo.

## Límites

- Mide si recupera lo que la gente ya jugaba, no si una sugerencia nueva le va a gustar.
- Las partidas son de hace unos diez años y las reseñas son de hoy. El cruce es por nombre: de 3,072 nombres jugados no se encontraron 960.
- Con el valor inicial, un juego enorme como Counter-Strike 2 puede salirle a quien no juega nada parecido. La razón lo delata y el control lo corrige.
- La regla solo mira un tipo de acierto. No dice cuál es el mejor λ para ti.
- Solo hay juegos de Steam con muchas reseñas: nada de consolas, celulares ni otras tiendas. Quedan fuera el contenido para adultos y los programas.
- Las etiquetas las ponen los usuarios de Steam. Las comunes están traducidas y las demás quedan en inglés.
- La búsqueda tolera un solo error de tecla y no conoce apodos ni siglas.
- La página se probó en un celular simulado, no en uno real ni con un lector de pantalla.

## Datos y licencia

El código es [MIT](LICENSE). El catálogo se arma con [Steam Games Dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), de FronkonGames, con licencia MIT según su página; la versión y su SHA-256 están fijados en `src/atajo/steam.py` y el detalle, en [datos/FUENTE.md](datos/FUENTE.md). Las partidas para medir son las de «Steam Video Games», de Tamber, tomadas de [una copia en GitHub](https://github.com/jessanrendell/steam): no tienen una licencia clara, así que se bajan para medir y no se redistribuyen. La letra es [Sora](https://github.com/sora-xor/sora-font), bajo SIL Open Font License 1.1.
