import { aviso, recomendar, type Grafo, type Paso, type Sugerencia, type Tipo } from '../nucleo/motor'
import { buscar, ErrorAtajo, normalizar, type Juego } from '../nucleo/texto'

export interface Estacion {
  clave: string
  tipo: Tipo
  valor: string
  total: number
  con: { id: string; porcentaje: number }[]
}

export const NOMBRE_TIPO: Record<Tipo, string> = {
  saga: 'saga',
  genero: 'género',
  empresa: 'estudio o editor',
  plataforma: 'plataforma',
  decada: 'década',
}

/** Junta los pasos de un camino por atributo compartido, de mayor a menor aporte. */
export function estaciones(camino: readonly Paso[]): Estacion[] {
  const juntas = new Map<string, Estacion>()
  for (const { tipo, valor, con, porcentaje } of camino) {
    const clave = `${tipo}:${valor}`
    let estacion = juntas.get(clave)
    if (!estacion) juntas.set(clave, (estacion = { clave, tipo, valor, total: 0, con: [] }))
    estacion.total += porcentaje
    estacion.con.push({ id: con, porcentaje })
  }
  return [...juntas.values()].sort((a, b) => b.total - a.total || a.clave.localeCompare(b.clave, 'es'))
}

export const porciento = (x: number) => `${x.toFixed(1)} %`

/** Juegos que se ofrecen mientras se escribe: primero los que empiezan así, luego los que lo contienen o difieren en una tecla. */
export function opciones(juegos: readonly Juego[], texto: string, maximo = 6): Juego[] {
  const q = normalizar(texto)
  if (!q) return []
  const nombres = juegos.map((j) => [normalizar(j.juego), j] as const)
  const empiezan = nombres.filter(([n]) => n.startsWith(q))
  const contienen = nombres.filter(([n]) => !n.startsWith(q) && ` ${n}`.includes(` ${q}`))
  const hallados = [...empiezan, ...contienen].map(([, j]) => j)
  return (hallados.length ? hallados : buscar(juegos, texto)).slice(0, maximo)
}

export const MINIMO = 3
export const MAXIMO = 5

export interface Resultado {
  lista: Sugerencia[]
  falta: string
  error: string
}

/** Sugiere cinco juegos cuando ya hay al menos tres elegidos; si no, dice cuántos faltan. */
export function calcular(grafo: Grafo, ids: readonly string[]): Resultado {
  if (ids.length < MINIMO) {
    const n = MINIMO - ids.length
    return { lista: [], error: '', falta: `${n === 1 ? 'Falta 1 juego' : `Faltan ${n} juegos`} para encender el camino.` }
  }
  try {
    const lista = recomendar(grafo, ids, { cuantos: 5 })
    return { lista, falta: aviso(grafo, ids, lista, 5), error: '' }
  } catch (error) {
    if (!(error instanceof ErrorAtajo)) throw error
    return { lista: [], falta: '', error: error.message }
  }
}

/** Los atributos que se muestran: los del sugerido encendido y, si caben, los de los demás en segundo plano. */
export function columna(lista: readonly Sugerencia[], elegido: Sugerencia, tope: number) {
  const todas = estaciones(elegido.camino)
  const visibles = todas.slice(0, todas.length > tope + 1 ? tope : tope + 1)
  const propias = new Set(todas.map((e) => e.clave))
  const ajenas = estaciones(lista.flatMap((s) => s.camino)).filter((e) => !propias.has(e.clave))
  return { visibles, resto: todas.slice(visibles.length), tenues: ajenas.slice(0, Math.max(0, tope - visibles.length)) }
}

/** Una frase sobre en cuántas semillas gana Atajo a un método, según Recall@10 y NDCG@10. */
export function frase({ recall, ndcg }: { recall: number; ndcg: number }, total: number): string {
  if (recall === total && ndcg === total) return `gana en ${total} de ${total}`
  if (recall === 0 && ndcg === 0) return `pierde en ${total} de ${total}`
  return recall === ndcg ? `gana en ${recall} de ${total}` : `gana en ${recall} de ${total} (Recall) y en ${ndcg} (NDCG)`
}

export interface Caja {
  left: number
  right: number
  top: number
  bottom: number
}

/** Dice si un punto del cielo cae detrás de algo que se lee. */
export const enCalma = (x: number, y: number, cajas: readonly Caja[], margen: number) =>
  cajas.some((c) => x > c.left - margen && x < c.right + margen && y > c.top - margen && y < c.bottom + margen)

/** Lo que dice una casilla cuando hay texto escrito y todavía no es un juego elegido. */
export function notaDeCasilla(juegos: readonly Juego[], texto: string, escribiendo: boolean): string {
  if (!texto.trim()) return ''
  if (!opciones(juegos, texto).length) {
    return `No está entre los ${juegos.length} del catálogo. Prueba su nombre en inglés.`
  }
  if (escribiendo) return ''
  return buscar(juegos, texto).length > 1 ? 'Hay más de uno con ese nombre: elige en la lista.' : 'Elige uno de la lista.'
}
