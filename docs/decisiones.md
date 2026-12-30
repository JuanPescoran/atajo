# Decisiones

| Qué | Por qué | Qué se descartó |
|---|---|---|
| Solo entran al grafo los atributos de dos juegos o más | Uno exclusivo no une nada y, por raro, se llevaba el mayor peso | Dejarlos como callejones |
| `N` cuenta solo los juegos con alguna unión | Así un juego sin nada en común no cambia pesos, orden ni puntajes | Contar todas las filas |
| `grado` es la suma de pesos de las uniones | Es el grado del grafo ponderado sobre el que se camina | Contar uniones |
| β = 0,5 | Frena a los juegos muy conectados; en validación las diferencias entre 0 y 0,5 son mínimas | β = 0, apenas mejor en NDCG |
| El camino reparte la masa que entra al sugerido por cada atributo | Sale exacto del punto fijo y suma 100 % | Caminos de dos saltos, que dejan masa sin explicar |
| Si no queda un juego de otra saga, la lista termina antes | La regla de no repetir saga seguida se cumple siempre | Rellenar rompiendo la regla |
| Empates: puntaje redondeado a 12 decimales y luego identificador | Python y TypeScript ordenan igual | Comparar flotantes tal cual |
| Un número distinto no es un error de tecla | «Fallout 3» no debe volverse «Fallout 4» | Distancia de edición sola |
| Se miden dos escenarios, con y sin sesgo a lo popular | Muestra cuánto depende el resultado de la popularidad sembrada | Publicar uno solo |
| El catálogo se arma con código desde `datos/crudo/` | Cualquiera ve qué se copió y qué se derivó | Editar el JSON a mano |
| Saga deducida del título cuando la fuente no la trae, marcada en `origen_saga` | Sin sagas no hay camino por saga ni diversidad | Dejarlas vacías |
| Sin dependencias de Python para usar | La biblioteca estándar alcanza | numpy, networkx, scikit-learn |
| pytest fijado con huellas en `requisitos-pruebas.txt` | Instalación con candado sin otra herramienta | uv, Poetry |
| `web/` con React, Vite, Vitest, fast-check y TypeScript | Lo pide el diseño del proyecto | Paquetes de grafos o de estado |
| El catálogo de Wikidata se guarda con `upload-pages-artifact` | Es la acción fijada disponible que sube un artefacto | Escribir en el repositorio |
