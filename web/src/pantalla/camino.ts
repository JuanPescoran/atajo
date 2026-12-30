import { aviso, recomendar, type Grafo, type Paso, type Sugerencia, type Tipo } from '../nucleo/motor'
import { buscar, ErrorAtajo, normalizar, type Juego } from '../nucleo/texto'

export interface Estacion {
  clave: string
  tipo: Tipo
  valor: string
  total: number
  con: { id: string; aporte: number }[]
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
  for (const { tipo, valor, con, aporte } of camino) {
    const clave = `${tipo}:${valor}`
    let estacion = juntas.get(clave)
    if (!estacion) juntas.set(clave, (estacion = { clave, tipo, valor, total: 0, con: [] }))
    estacion.total += aporte
    estacion.con.push({ id: con, aporte })
  }
  return [...juntas.values()].sort((a, b) => b.total - a.total || a.clave.localeCompare(b.clave, 'es'))
}

export const porciento = (x: number) => `${x.toFixed(1).replace('.', ',')} %`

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
