import { ErrorAtajo, type Juego } from './texto'

export const ALFA = 0.85
export const BETA = 0.5
const TOLERANCIA = 1e-12
const MAX_VUELTAS = 1000

export type Tipo = 'saga' | 'genero' | 'empresa' | 'plataforma' | 'decada'
export interface Atributo {
  tipo: Tipo
  valor: string
}
export type Arista = readonly [destino: number, peso: number]
export interface Grafo {
  juegos: readonly Juego[]
  claves: Atributo[]
  vecinos: Arista[][]
  grado: number[]
  posicion: Map<string, number>
}
export interface Paso extends Atributo {
  aporte: number
  con: string[]
}
export interface Sugerencia {
  id: string
  juego: string
  puntaje: number
  camino: Paso[]
}
export interface Ajustes {
  cuantos?: number
  alfa?: number
  beta?: number
}

const clave = (a: Atributo) => `${a.tipo}:${a.valor}`
const comparar = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0)
const sumar = (valores: readonly number[]) => valores.reduce((total, v) => total + v, 0)

/** Atributos de un juego, sin repetir. */
export function atributos(juego: Juego): Atributo[] {
  const pares: Atributo[] = [
    { tipo: 'saga', valor: juego.saga },
    { tipo: 'genero', valor: juego.genero },
    ...[...juego.estudio, ...juego.editor].map((valor) => ({ tipo: 'empresa' as const, valor })),
    ...juego.plataforma.map((valor) => ({ tipo: 'plataforma' as const, valor })),
  ]
  if (juego.anio !== null) pares.push({ tipo: 'decada', valor: String(Math.floor(juego.anio / 10) * 10) })
  return [...new Map(pares.filter((p) => p.valor).map((p) => [clave(p), p])).values()]
}

/** Grafo juego–atributo. Solo entran los atributos de dos juegos o más; cada arista pesa ln(1 + N/n_a). */
export function construirGrafo(juegos: readonly Juego[]): Grafo {
  const propios = juegos.map(atributos)
  const cuentas = new Map<string, { atributo: Atributo; n: number }>()
  for (const atributo of propios.flat()) {
    const cuenta = cuentas.get(clave(atributo))
    if (cuenta) cuenta.n++
    else cuentas.set(clave(atributo), { atributo, n: 1 })
  }
  const usados = [...cuentas].filter(([, c]) => c.n >= 2).sort(([a], [b]) => comparar(a, b))
  const lugar = new Map(usados.map(([k, c], i) => [k, { indice: juegos.length + i, n: c.n }]))
  const conectados = propios.filter((pares) => pares.some((p) => lugar.has(clave(p)))).length
  const vecinos: [number, number][][] = Array.from({ length: juegos.length + usados.length }, () => [])
  propios.forEach((pares, i) => {
    const suyos = pares.flatMap((p) => lugar.get(clave(p)) ?? []).sort((a, b) => a.indice - b.indice)
    for (const { indice, n } of suyos) {
      const peso = Math.log(1 + conectados / n)
      vecinos[i]!.push([indice, peso])
      vecinos[indice]!.push([i, peso])
    }
  })
  return {
    juegos,
    claves: usados.map(([, c]) => c.atributo),
    vecinos,
    grado: vecinos.map((v) => sumar(v.map(([, w]) => w))),
    posicion: new Map(juegos.map((j, i) => [j.id, i])),
  }
}

/** PageRank personalizado por iteración; lo que llega a un nodo sin salida vuelve a la semilla. */
export function pagerank(
  vecinos: readonly (readonly Arista[])[],
  semilla: readonly number[],
  alfa = ALFA,
  maxVueltas = MAX_VUELTAS,
): number[] {
  if (!(alfa >= 0 && alfa < 1)) {
    throw new ErrorAtajo(`«alfa» debe ser un número desde 0 y menor que 1; llegó ${alfa}.`)
  }
  if (semilla.length !== vecinos.length || !semilla.every((s) => s >= 0) || !(Math.abs(sumar(semilla) - 1) <= 1e-9)) {
    throw new ErrorAtajo('La semilla debe tener un valor no negativo por nodo y sumar 1.')
  }
  const grado = vecinos.map((v) => sumar(v.map(([, w]) => w)))
  let p = [...semilla]
  for (let vuelta = 0; vuelta < maxVueltas; vuelta++) {
    const nuevo = new Array<number>(p.length).fill(0)
    let perdida = 0
    vecinos.forEach((salidas, i) => {
      if (!grado[i]) {
        perdida += p[i]!
        return
      }
      const parte = p[i]! / grado[i]!
      for (const [j, peso] of salidas) nuevo[j]! += parte * peso
    })
    let cambio = 0
    for (let i = 0; i < p.length; i++) {
      nuevo[i] = (1 - alfa) * semilla[i]! + alfa * (nuevo[i]! + perdida * semilla[i]!)
      cambio += Math.abs(nuevo[i]! - p[i]!)
    }
    p = nuevo
    if (cambio < TOLERANCIA) return p
  }
  throw new ErrorAtajo(`El cálculo no convergió en ${maxVueltas} vueltas; usa un «alfa» más bajo.`)
}

function sembrar(grafo: Grafo, elegidos: readonly string[]): number[] {
  if (!elegidos.length) throw new ErrorAtajo('Elige al menos un juego.')
  if (new Set(elegidos).size !== elegidos.length) {
    throw new ErrorAtajo('Hay un juego repetido; escribe cada uno una sola vez.')
  }
  const semilla = new Array<number>(grafo.vecinos.length).fill(0)
  for (const id of elegidos) {
    const i = grafo.posicion.get(id)
    if (i === undefined) {
      throw new ErrorAtajo(`No hay ningún juego con id '${id}' en el catálogo; búscalo por nombre.`)
    }
    semilla[i] = 1 / elegidos.length
  }
  return semilla
}

function caminar(grafo: Grafo, p: readonly number[], i: number, elegidos: readonly string[]): Paso[] {
  const flujos = grafo.vecinos[i]!.map(([a, peso]) => [a, (p[a]! / grafo.grado[a]!) * peso] as const)
  const total = sumar(flujos.map(([, f]) => f))
  const propios = elegidos.map(
    (id) => [id, new Set(grafo.vecinos[grafo.posicion.get(id)!]!.map(([a]) => a))] as const,
  )
  const pasos = flujos.map(([a, flujo]) => ({
    ...grafo.claves[a - grafo.juegos.length]!,
    aporte: (100 * flujo) / total,
    con: propios.filter(([, suyos]) => suyos.has(a)).map(([id]) => id),
  }))
  const redondo = (x: number) => Math.floor(x * 1e9 + 0.5)
  return pasos.sort((a, b) => redondo(b.aporte) - redondo(a.aporte) || comparar(clave(a), clave(b)))
}

/** Sugiere juegos a partir de los ids elegidos, cada uno con el camino por el que le llegó la masa. */
export function recomendar(
  grafo: Grafo,
  elegidos: readonly string[],
  { cuantos = 10, alfa = ALFA, beta = BETA }: Ajustes = {},
): Sugerencia[] {
  const p = pagerank(grafo.vecinos, sembrar(grafo, elegidos), alfa)
  if (!(beta >= 0 && beta < Infinity)) {
    throw new ErrorAtajo(`«beta» debe ser un número de 0 en adelante; llegó ${beta}.`)
  }
  if (!Number.isInteger(cuantos) || cuantos < 1) {
    throw new ErrorAtajo(`«cuantos» debe ser un entero de 1 en adelante; llegó ${cuantos}.`)
  }
  const dados = new Set(elegidos)
  const quedan = grafo.juegos
    .map((juego, i) => ({ juego, i, puntaje: p[i]! / grafo.grado[i]! ** beta }))
    .filter(({ juego, i }) => p[i]! > 0 && grafo.grado[i]! > 0 && !dados.has(juego.id))
  const redondo = (x: number) => Math.floor(x * 1e12 + 0.5)
  quedan.sort((a, b) => redondo(b.puntaje) - redondo(a.puntaje) || comparar(a.juego.id, b.juego.id))
  const lista: Sugerencia[] = []
  let saga = ''
  while (quedan.length && lista.length < cuantos) {
    const k = quedan.findIndex((c) => !saga || c.juego.saga !== saga)
    if (k < 0) break
    const { juego, i, puntaje } = quedan.splice(k, 1)[0]!
    saga = juego.saga
    lista.push({ id: juego.id, juego: juego.juego, puntaje, camino: caminar(grafo, p, i, elegidos) })
  }
  if (!lista.length && elegidos.every((id) => !grafo.vecinos[grafo.posicion.get(id)!]!.length)) {
    throw new ErrorAtajo('Ninguno de tus juegos comparte datos con otro; elige otros.')
  }
  return lista
}

const ETIQUETAS: Record<Tipo, string> = {
  saga: 'saga',
  genero: 'género',
  empresa: 'estudio o editor',
  plataforma: 'plataforma',
  decada: 'década de',
}

/** Una línea en español para un paso del camino. */
export function razon(paso: Paso, nombres: ReadonlyMap<string, string>): string {
  const quien = paso.con.map((id) => nombres.get(id) ?? id).join(' y ')
  const origen = quien ? `lo compartes con ${quien}` : 'llega por un camino más largo'
  return `${ETIQUETAS[paso.tipo]} ${paso.valor}: ${paso.aporte.toFixed(1).replace('.', ',')} % (${origen})`
}
