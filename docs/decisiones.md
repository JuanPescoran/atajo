# Decisiones

| Qué | Por qué | Qué se descartó |
|---|---|---|
| El puntaje mezcla parecido y popularidad | Solo con parecido perdía contra recomendar lo popular | Dejar el coseno solo; PageRank, que tampoco ganaba |
| La popularidad sale como una razón más, con su porcentaje | Una explicación que esconde la mitad del cálculo no sirve | Sumarla sin decirlo |
| El λ inicial es el más variado que no pierde contra los más reseñados | Escoger el que más acierta empuja a repetir los mismos diez juegos | El de mayor NDCG; elegirlo a ojo |
| La persona mueve λ | Descubrir y acertar son metas distintas y solo ella sabe cuál quiere | Un valor fijo |
| Un juego que no comparte nada no entra, por famoso que sea | No habría ninguna razón que mostrar | Rellenar con lo popular |
| El género cuenta como una etiqueta más | Steam repite «Acción» en los dos y salía doble; al medirlo, el resultado no cambió | Dos clases de atributo |
| Medir con jugadores reales y validación cruzada por persona | Los usuarios inventados tenían los mismos gustos que usa el cálculo | Los cuatro escenarios sintéticos de la primera versión |
| Se publican los métodos que le ganan | Quien lee decide mejor si sabe qué se pierde por no pedir historial | Comparar solo con el azar |
| Un método gana solo si el intervalo no cruza el cero | Dos medias cercanas no prueban nada | Comparar medias |
| El catálogo no va en el repositorio: se arma al publicar, con la versión y el SHA-256 fijados | Cualquiera puede repetirlo y ningún flujo necesita permiso para escribir | Subir el JSON; un flujo que lo suba solo |
| Si Hugging Face no responde, la publicación falla | La página anterior sigue en línea | Publicar con el catálogo de muestra |
| Sin el catálogo, la página compila con una muestra de 46 juegos y lo avisa | Se puede probar el proyecto sin bajar 549 MB | Fallar al compilar |
| Las partidas se bajan para medir y no se suben | No tienen una licencia clara | Copiarlas al repositorio |
| Se quedan fuera contenido para adultos y programas | No son lo que busca quien usa la página; un juego conocido con una escena subida de tono sí entra | Filtrar por cualquier etiqueta |
| Solo entran los atributos de dos juegos o más | Uno exclusivo no une nada | Dejarlos |
| Empates: puntaje redondeado a 12 decimales y luego identificador | Python y TypeScript ordenan igual | Comparar flotantes tal cual |
| Porcentajes a un decimal por restos mayores | Suman 100 y se redondean igual en los dos motores | El formato de cada lenguaje |
| Un número distinto no es un error de tecla | «Fallout 3» no debe volverse «Fallout 4» | Distancia de edición sola |
| Los homónimos llevan el año en el nombre | Así los distinguen catálogo, búsqueda y pantalla sin campo nuevo | Un campo aparte |
| Sin dependencias de Python para usar | La biblioteca estándar alcanza | numpy, pandas, scikit-learn |
| pytest fijado con huellas en `requisitos-pruebas.txt` | Instalación con candado sin otra herramienta | uv, Poetry |
| `web/` con React, Vite, Vitest, fast-check y TypeScript | Lo pide el diseño del proyecto; `@types/node` es solo para la configuración de Vite | Paquetes de grafos o de estado |
| El camino es SVG sobre los nodos reales y el cielo, canvas | Los juegos siguen siendo botones y campos con teclado y lector | Dibujar todo en canvas |
| En celular, un camino por vez de arriba abajo | El grafo no se achica y cabe en 360×640 | Reducir el grafo de computadora |
| Arranca con un ejemplo que se puede vaciar | La primera pantalla enseña el camino sin escribir | Arrancar en blanco |
| En computadora abre con el camino del primero y los demás muy tenues | Los cinco a la vez eran una maraña | Encender los cinco |
| El cielo no dibuja puntos detrás de lo que se lee | Las luces cruzaban los textos | Poner cajas bajo el texto |
| Letra Sora con `@fontsource-variable/sora` (OFL 1.1) | Va dentro del repositorio, sin internet | Un CDN; la letra del sistema |
| CSP solo en la versión compilada | El servidor de desarrollo de Vite inyecta código en línea | Permitir `unsafe-inline` |
| El recorrido con Playwright queda fuera de CI | Necesita instalar un navegador | Instalarlo en cada ejecución |
| Números con punto decimal y coma de miles | Así se escriben en el Perú | Coma decimal |

## Por qué se cerró

La regla se escribió antes de medir: acertar 1.5 veces lo que ya se puede hacer gratis, o fallar un tercio menos, y que no exista ya. La siguiente idea, encontrar un juego para todo un grupo, se midió antes de construirla con 80 grupos de jugadores reales de Steam. Encontró uno que ya le gustaba a la mitad en 47; pedírselo a Claude, en 52; la lista de los más conocidos, en 42.

4 juegos por persona, grupos de 4 y de 7 con gustos cercanos, 5 sugeridos entre 925 juegos para jugar en grupo. El 94 % de lo sugerido estaba entre los 50 más conocidos. Límite: mide lo que ya jugaban, con datos de hace unos diez años. Una sola corrida.
