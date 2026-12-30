import type { Juego } from './texto'

type Fila = readonly [
  id: string,
  juego: string,
  anio: number | null,
  estudio: readonly string[],
  editor: readonly string[],
  genero: readonly number[],
  etiqueta: readonly number[],
  resenas: number,
]
export interface Compacto {
  genero: readonly string[]
  etiqueta: readonly string[]
  juegos: readonly Fila[]
}

/** Abre el catálogo compacto que escribe «atajo traer»: géneros y etiquetas vienen como posiciones de una lista. */
export function abrir(datos: Compacto): Juego[] {
  return datos.juegos.map(([id, juego, anio, estudio, editor, genero, etiqueta, resenas]) => ({
    id,
    juego,
    anio,
    estudio,
    editor,
    genero: genero.map((i) => datos.genero[i]!),
    etiqueta: etiqueta.map((i) => datos.etiqueta[i]!),
    resenas,
  }))
}
