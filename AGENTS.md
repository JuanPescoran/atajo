# Atajo

Recomendador de juegos que muestra el camino de cada sugerencia.

Autonomía: 1

## Comandos
- Instalar: `python -m pip install -e .` y `python -m pip install --require-hashes -r requisitos-pruebas.txt`
- Probar Python: `python -m pytest`
- Web, dentro de `web/`: `npm ci`, `npm run tipos`, `npm run pruebas`, `npm run compilar`

## Mapa
- `src/atajo/nucleo.py` coseno por atributos y razones; `web/src/nucleo/` es su copia en TypeScript.
- `src/atajo/medir.py` evaluación y PageRank comparado; `traer.py` Wikidata; `armar.py` arma el catálogo.
- `datos/` catálogo, tablas copiadas y medición publicada.
- `web/src/pantalla/` la página.

## Reglas
- El núcleo no usa red, reloj ni azar propios.
- Si cambias el núcleo, cambia los dos motores y corre `atajo casos` y `atajo medir`; copia las tablas al README.
- El catálogo no se edita a mano: cambia `datos/crudo/` y corre `atajo armar`.
- Ninguna cifra sin prueba o fuente.
- Sin comentarios en el código, salvo documentación de funciones públicas.
