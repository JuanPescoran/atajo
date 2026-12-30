# Decisiones

| Qué | Por qué | Qué se descartó |
|---|---|---|
| Solo entran al grafo los atributos de dos juegos o más | Uno exclusivo no une nada y, por raro, se llevaba el mayor peso | Dejarlos como callejones |
| `N` cuenta solo los juegos con alguna unión | Así un juego sin nada en común no cambia pesos, orden ni puntajes | Contar todas las filas |
| Empates: puntaje redondeado a 12 decimales y luego identificador | Python y TypeScript ordenan igual | Comparar flotantes tal cual |
| Un número distinto no es un error de tecla | «Fallout 3» no debe volverse «Fallout 4» | Distancia de edición sola |
| El catálogo se arma con código desde `datos/crudo/` | Cualquiera ve qué se copió y qué se derivó | Editar el JSON a mano |
| Saga deducida del título cuando la fuente no la trae, marcada en `origen_saga` | Sin sagas no hay camino por saga ni diversidad | Dejarlas vacías |
| Sin dependencias de Python para usar | La biblioteca estándar alcanza | numpy, networkx, scikit-learn |
| pytest fijado con huellas en `requisitos-pruebas.txt` | Instalación con candado sin otra herramienta | uv, Poetry |
| rdflib solo para pruebas: ejecuta la consulta de `traer` sobre un grafo pequeño | Una respuesta grabada no detecta un error de la consulta | Revisar la consulta a ojo |
| `web/` con React, Vite, Vitest, fast-check y TypeScript | Lo pide el diseño del proyecto | Paquetes de grafos o de estado |
| El catálogo de Wikidata se guarda con `upload-pages-artifact` | Es la acción fijada disponible que sube un artefacto | Escribir en el repositorio |
| El recomendador es el coseno entre atributos con peso de rareza | En la medición le ganó a PageRank sin sesgo y es más simple; se decidió viendo los usuarios de prueba | PageRank personalizado, que queda como método comparado |
| Las razones son los términos del puntaje: atributo, juego tuyo y aporte | Suman 100 % y no hay nada fuera del cálculo | Resumir por atributo |
| Se sugieren solo juegos que comparten algo; si faltan, se avisa | Mejor menos que un relleno | Completar con otros |
| La lista termina antes que repetir saga seguida | La regla se cumple siempre | Romper la regla para llegar al número |
| La pantalla dibuja el camino con SVG sobre los nodos reales y el cielo con canvas | Los juegos siguen siendo botones y campos con teclado y lector | Una biblioteca de grafos; dibujar todo en canvas |
| En celular, un camino por vez de arriba abajo | El grafo no se achica y cabe en 360×640 | Reducir el grafo de computadora |
| La página pide al menos tres juegos y muestra cinco sugeridos | Es para lo que se pensó y cabe en una pantalla | Sugerir con uno solo |
| Arranca con un ejemplo que se puede vaciar | La primera pantalla enseña el camino sin escribir | Arrancar en blanco |
| Letra Sora con `@fontsource-variable/sora` (OFL 1.1) | Va dentro del repositorio, sin internet | Cargarla desde un CDN; la letra del sistema |
| CSP solo en la versión compilada | El servidor de desarrollo de Vite inyecta código en línea | Permitir `unsafe-inline` |
| El recorrido con Playwright queda fuera de CI | Necesita instalar un navegador | Instalarlo en cada ejecución |
| La medición usa 20 semillas; el intervalo va de la peor a la mejor | Una sola semilla cambiaba las conclusiones | Remuestrear usuarios de una semilla |
| Solo se afirma que un método gana si queda arriba en las 20 | No hay que interpretar medias cercanas | Comparar solo medias |
| Cuatro escenarios: con y sin sesgo popular, con y sin gustos de plataforma y década | Muestra cuánto resultado fabrican los usuarios sintéticos | Publicar solo el original |
| No se adoptó quitar plataforma y década ni elevar el peso al cuadrado | En validación ninguna subió en las 20 semillas | Ajustar sobre las semillas de prueba |
| La medición suma el resultado de cada juego por separado | Da el mismo orden y tarda minutos, no horas; una prueba lo compara con el producto | Recalcular PageRank por usuario |
| Porcentajes a un decimal por restos mayores | Suman 100 y se redondean igual en los dos motores | El formato de cada lenguaje |
| Los homónimos llevan el año en el nombre | Así los distinguen catálogo, búsqueda y pantalla sin campo nuevo | Un campo aparte que cada pantalla deba recordar |
| BioShock, Burnout, Donkey Kong y Pac-Man se marcan a mano como saga | Sus títulos la muestran y la regla general no la ve | Una regla de prefijos que une de más |
| En computadora abre con el camino del primero y los demás muy tenues | Los cinco a la vez eran una maraña | Encender los cinco |
| El cielo no dibuja puntos detrás de lo que se lee | Las luces cruzaban los textos | Poner cajas bajo el texto |
| La medición se resume en una frase por escenario y debajo van las tablas | Se entiende sin leer cifras y no se esconde nada | Solo tablas |
| Números con punto decimal y coma de miles | Así se escriben en el Perú | Coma decimal |
