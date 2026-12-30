# De dónde salen los datos

| | Catálogo | Partidas para medir |
|---|---|---|
| Conjunto | [Steam Games Dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), de FronkonGames | «Steam Video Games», de Tamber, en [una copia en GitHub](https://github.com/jessanrendell/steam) |
| Licencia | MIT, según su página | No está clara |
| Versión | `f977f06`, del 27 de diciembre de 2026 | `5c5e799` |
| SHA-256 | `ed7af9b3a8f73561fa327a03ba719abb165fe36dd920ed28a33e40ebc03d10c2` | `bfa7e698bd8227ae7e836b63812af841cca1be932b063f133c173ad4e4200443` |
| Cómo se baja | `atajo traer` | `atajo jugadores` |
| Qué se guarda aquí | 46 juegos de muestra en `muestra.csv`; el catálogo entero se arma al publicar | Nada: solo los resultados, en `medicion.json` |

Las dos versiones están fijadas en el código y, si el archivo que llega tiene otra huella, no se usa.

Del catálogo se toman nombre, año, estudio, editor, géneros, hasta 10 etiquetas y número de reseñas de los 3,000 juegos con más reseñas. Se quitan el contenido para adultos, los programas y tres etiquetas de contenido sexual. `etiquetas.json` tiene la traducción de las más comunes.
