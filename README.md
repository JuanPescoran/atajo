# Atajo

Escribes de 3 a 5 juegos que te gustaron y Atajo sugiere otros, mostrando por qué camino llegó a cada uno; es para quien quiere descubrir algo sin crear una cuenta ni tener historial.

**Antes de usarlo:** en la medición con usuarios sintéticos que tienden a jugar lo popular, recomendar simplemente lo más popular le gana a Atajo por mucho. Los números están abajo.

Nació de un proyecto universitario en grupo. Esta versión está escrita desde cero.

## Cómo probarlo

Necesitas Python 3.11 o superior. Si tu sistema no deja instalar fuera de un entorno virtual, crea uno antes.

```
python -m pip install -e .
atajo recomendar "Doom" "Tetris" "The Legend of Zelda"
```

La página (Node 22.12 o superior, o 24 en adelante):

```
cd web
npm ci
npm run dev
```

Para las pruebas, desde la raíz:

```
python -m pip install --require-hashes -r requisitos-pruebas.txt
python -m pytest
```

Otras órdenes: `atajo medir` repite la evaluación, `atajo armar` rehace el catálogo, `atajo casos` regenera los casos que compara TypeScript y `atajo traer` arma un catálogo grande desde Wikidata. Un catálogo propio se usa con `atajo recomendar ... --catalogo archivo.json`.

## El cálculo del corazón

Cada juego se une a sus atributos (saga, género, estudio o editor, plataforma y década). Solo cuentan los atributos que comparten dos juegos o más. Una unión pesa `ln(1 + N/n_a)`: `N` es la cantidad de juegos con alguna unión y `n_a` cuántos tienen ese atributo.

Con los 223 juegos del catálogo, Doom queda así:

| Atributo | Juegos que lo tienen | Peso |
|---|---|---|
| saga Doom | 2 | 4,723 |
| estudio id Software | 2 | 4,723 |
| género Disparos en primera persona | 14 | 2,829 |
| década de 1990 | 56 | 1,606 |
| plataforma PC | 70 | 1,432 |

Lo raro pesa más que lo común. Sobre ese grafo corre un PageRank personalizado, `p = (1−α)·s + α·Pᵀp` con α = 0,85, donde `s` reparte la masa entre tus juegos. Con solo dos nodos unidos y la semilla en A:

- `p_A = 0,15 + 0,85 · p_B`
- `p_B = 0,85 · p_A`
- de ahí `p_A = 0,15 / (1 − 0,7225) = 0,540541` y `p_B = 0,459459`

El puntaje de un juego es `p / grado^β`, con β = 0,5 y `grado` igual a la suma de sus pesos. No salen los juegos que diste ni dos de la misma saga seguidos; los empates se resuelven por identificador.

**El camino** reparte entre los atributos del juego sugerido la masa que le llegó por cada uno; los porcentajes suman 100. Al partir de Doom, Tetris y The Legend of Zelda, el primer sugerido es Doom II: 46,5 % por el estudio id Software, 46,5 % por la saga Doom y 5,1 % por el género. Si un atributo no lo tiene ninguno de tus juegos, se dice que llegó por un camino más largo.

## Cómo se comprobó

- Dos nodos: el resultado coincide con la cuenta de arriba.
- NDCG: coincide con los tres ejemplos de [scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.ndcg_score.html) (0,696, 0,494 y 0,352).
- La masa suma 1, repetir da lo mismo y agregar un juego sin nada en común no cambia ni el orden ni los puntajes.
- TypeScript repite los puntajes y caminos de Python con tolerancia 1e-9.

### Medición

500 usuarios sintéticos con semilla 2026. Cada uno tiene dos gustos (atributos) y 8 juegos; se ocultan 3 y se intenta recuperarlos entre los 223 del catálogo. «Popularidad» cuenta los juegos de 2000 usuarios aparte; «vecinos» es el coseno entre atributos. Entre paréntesis va el intervalo del 95 % por remuestreo de usuarios.

**Con sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.071 (0.058 a 0.084) | 0.041 (0.033 a 0.050) |
| popularidad | 0.405 (0.381 a 0.430) | 0.357 (0.334 a 0.383) |
| vecinos | 0.069 (0.057 a 0.083) | 0.046 (0.037 a 0.056) |
| azar | 0.059 (0.047 a 0.070) | 0.036 (0.029 a 0.045) |

**Sin sesgo a lo popular**

| Método | Recall@10 | NDCG@10 |
|---|---|---|
| atajo | 0.112 (0.096 a 0.129) | 0.076 (0.064 a 0.089) |
| popularidad | 0.071 (0.058 a 0.085) | 0.048 (0.038 a 0.057) |
| vecinos | 0.130 (0.112 a 0.149) | 0.095 (0.082 a 0.110) |
| azar | 0.039 (0.029 a 0.049) | 0.027 (0.020 a 0.035) |

Qué dicen:

- **Con sesgo a lo popular, Atajo pierde contra popularidad** (Recall@10 0.335 menos) y no se distingue de vecinos ni del azar: el intervalo de la diferencia incluye el cero.
- Sin ese sesgo, Atajo le gana a popularidad y al azar, **pero pierde contra vecinos por coseno**, que es más simple.
- Atajo no usa ninguna señal de popularidad: no tiene datos de quién jugó qué.

β se miró con otros 300 usuarios (semilla 2027, con sesgo):

| β | NDCG@10 |
|---|---|
| 0,0 | 0.0595 |
| 0,25 | 0.0593 |
| 0,5 | 0.0590 |
| 0,75 | 0.0578 |
| 1,0 | 0.0556 |

β = 0 sale apenas más alto. Se dejó 0,5 a propósito, para frenar a los juegos con muchas uniones; no es un valor óptimo demostrado.

### Datos

`datos/catalogo.json` tiene 223 juegos con la fuente en cada fila, sacados de dos listas de Wikipedia en inglés: [los considerados mejores](https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best) y [los más vendidos](https://en.wikipedia.org/wiki/List_of_best-selling_video_games) (CC BY-SA 4.0). Detalle en [datos/FUENTE.md](datos/FUENTE.md).

## Límites

- Los usuarios sintéticos prueban que el algoritmo recupera lo sembrado, no que a una persona le guste. Además, sus gustos se siembran sobre los mismos atributos que usa el algoritmo, lo que favorece a Atajo y a vecinos.
- **Las filas del catálogo no se cotejaron a mano contra la página.** Las copió una herramienta automática de lectura web, que puede equivocarse.
- El catálogo es una selección pequeña: no están todas las filas de la lista de los mejores. De 1980 a 1996 se tomaron las primeras seis de cada año y unas pocas más; de 1997 en adelante, hasta cuatro por año.
- Los juegos que solo vienen de la lista de ventas no tienen género. Las plataformas que la página llama «Multi-platform» quedan vacías.
- Algunas sagas se deducen del título (campo `origen_saga`). La regla puede unir de más o de menos.
- `atajo traer` **nunca se probó contra Wikidata**: solo contra una respuesta escrita a mano con el formato documentado. Las propiedades de la consulta tampoco se verificaron en línea.
- Los nombres de los juegos están como en la fuente, en inglés. La búsqueda tolera un solo error de tecla y no conoce apodos ni siglas.
- La página es provisional: solo texto.

## Licencia

[MIT](LICENSE) para el código. Los datos derivados de Wikipedia se comparten con su licencia, CC BY-SA 4.0; los de Wikidata son CC0.
