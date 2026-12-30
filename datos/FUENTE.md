# De dónde sale el catálogo

| Archivo | Página | Copia consultada por la herramienta |
|---|---|---|
| `crudo/mejores.csv` | https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best | 28 de diciembre de 2026 |
| `crudo/vendidos.csv` | https://en.wikipedia.org/wiki/List_of_best-selling_video_games | 21 de diciembre de 2026 |

Contenido de Wikipedia bajo CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), escrito por sus colaboradores. Aquí se tomaron datos de las tablas y se cambió lo siguiente al armar `catalogo.json`:

- géneros traducidos al español;
- se juntaron las filas del mismo juego de las dos listas;
- se unificaron «2K Games», «Namco Bandai» y «Warner Bros. Games», y se quitaron «Various» y «Multi-platform»;
- sagas que la tabla de ventas no trae, deducidas del título; BioShock, Burnout, Donkey Kong y Pac-Man se nombraron a mano porque sus títulos las comparten.

## Cotejo

Un revisor que no armó el catálogo comparó 30 filas al azar (semilla 7) con las dos páginas y halló bien las 30 en los datos tomados de ellas: 27 de la lista de los mejores y 3 solo de ventas. Leyó las páginas con una herramienta que resume, no el HTML. Las sagas deducidas del título no salen de la página. Las demás filas no se cotejaron.
