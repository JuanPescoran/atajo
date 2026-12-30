# Atajo

Recomendador de juegos que muestra el camino de cada sugerencia.

Autonomía: 1

## Comandos
- Instalar: `python -m pip install -e .` y `python -m pip install --require-hashes -r requisitos-pruebas.txt`
- Probar Python: `python -m pytest`
- Web, dentro de `web/`: `npm ci`, `npm run tipos`, `npm run pruebas`, `npm run compilar`
- Recorrido de la página (Playwright, fuera de CI), en `web/` tras compilar: `python pruebas/recorrido.py`

## Mapa
- `src/atajo/nucleo.py` la mezcla y sus razones; `web/src/nucleo/` es su copia en TypeScript.
- `src/atajo/steam.py` arma el catálogo; `jugadores.py` baja las partidas; `medir.py` las compara.
- `datos/medicion.json` es lo publicado: de ahí salen el λ inicial, la tabla del README y la de la página.
- `web/src/pantalla/` la página: `camino.ts` la lógica, `Control.tsx` el λ, `Lienzo.tsx` la luz y el cielo.

## Reglas
- El núcleo no usa red, reloj ni azar propios.
- Si cambias el núcleo, cambia los dos motores, corre `atajo casos` y publica la medición que dé el flujo `datos`.
- `datos/catalogo.json` y `.cache/` no se suben. Las pruebas usan los archivos inventados de `pruebas/datos/`; la página sin catálogo, los 46 juegos de `datos/muestra.csv`.
- Ningún flujo de GitHub recibe permiso para escribir en el repositorio.
- La versión compilada lleva Content-Security-Policy: nada en línea ni de internet.
- Ninguna cifra sin prueba o fuente.
- Sin comentarios en el código, salvo documentación de funciones públicas.
