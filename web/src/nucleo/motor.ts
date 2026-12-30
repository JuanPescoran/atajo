import { ErrorAtajo, type Juego } from './texto'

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
  posicion: Map<string, number>
}
export interface Paso extends Atributo {
  con: string
  aporte: number
  porcentaje: number
}
export interface Sugerencia {
  id: string
  juego: string
  puntaje: number
  camino: Paso[]
}
export interface Ajustes {
  cuantos?: number
}

const clave = (a: Atributo) => `${a.tipo}:${a.valor}`
function comparar(a: string, b: string): number {
  const x = Array.from(a)
  const y = Array.from(b)
  const i = x.findIndex((letra, n) => letra !== y[n])
  if (i < 0) return x.length - y.length
  return i < y.length ? x[i]!.codePointAt(0)! - y[i]!.codePointAt(0)! : 1
}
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
    posicion: new Map(juegos.map((j, i) => [j.id, i])),
  }
}

/** Comprueba que sea una lista de ids del catálogo, sin repetidos. */
export function validarElegidos(grafo: Grafo, elegidos: readonly string[]): void {
  if (!elegidos.length) throw new ErrorAtajo('Elige al menos un juego.')
  for (const id of elegidos) {
    if (!grafo.posicion.has(id)) {
      throw new ErrorAtajo(`No hay ningún juego con id '${id}' en el catálogo; búscalo por nombre.`)
    }
  }
  if (new Set(elegidos).size !== elegidos.length) {
    throw new ErrorAtajo('Hay un juego repetido; escribe cada uno una sola vez.')
  }
}

function vector(grafo: Grafo, i: number): Map<number, number> {
  const norma = Math.sqrt(sumar(grafo.vecinos[i]!.map(([, w]) => w * w)))
  return new Map(grafo.vecinos[i]!.map(([a, w]) => [a, w / norma]))
}

type Termino = readonly [con: string, atributo: number, valor: number]

function puntuar(grafo: Grafo, elegidos: readonly string[]): Map<number, Termino[]> {
  validarElegidos(grafo, elegidos)
  const dados = new Set(elegidos.map((id) => grafo.posicion.get(id)!))
  const vectores = new Map<number, Map<number, number>>()
  const terminos = new Map<number, Termino[]>()
  for (const id of elegidos) {
    for (const [a, x] of vector(grafo, grafo.posicion.get(id)!)) {
      for (const [j] of grafo.vecinos[a]!) {
        if (dados.has(j)) continue
        let suyo = vectores.get(j)
        if (!suyo) vectores.set(j, (suyo = vector(grafo, j)))
        const filas = terminos.get(j)
        const termino: Termino = [id, a, x * suyo.get(a)!]
        if (filas) filas.push(termino)
        else terminos.set(j, [termino])
      }
    }
  }
  return terminos
}

/**
 * Redondea a un decimal sin dejar de sumar 100 (restos mayores). Misma regla que en Python:
 * q = piso(aporte·1e9 + 0,5); las décimas que faltan para 1000 van a los restos más grandes y, a igual resto, al que está antes.
 */
export function repartir(aportes: readonly number[]): number[] {
  const enteros = aportes.map((a) => Math.floor(a * 1e9 + 0.5))
  const decimas = enteros.map((q) => Math.floor(q / 1e8))
  const porResto = enteros.map((_, i) => i).sort((a, b) => (enteros[b]! % 1e8) - (enteros[a]! % 1e8) || a - b)
  for (const i of porResto.slice(0, 1000 - sumar(decimas))) decimas[i]!++
  return decimas.map((d) => d / 10)
}

function caminar(grafo: Grafo, terminos: Termino[], puntaje: number, elegidos: readonly string[]): Paso[] {
  const pasos = terminos.map(([con, a, valor]) => ({
    ...grafo.claves[a - grafo.juegos.length]!,
    con,
    aporte: (100 * valor) / puntaje,
  }))
  const redondo = (x: number) => Math.floor(x * 1e9 + 0.5)
  pasos.sort(
    (a, b) =>
      redondo(b.aporte) - redondo(a.aporte) ||
      comparar(clave(a), clave(b)) ||
      elegidos.indexOf(a.con) - elegidos.indexOf(b.con),
  )
  const porcentajes = repartir(pasos.map((p) => p.aporte))
  return pasos.map((paso, i) => ({ ...paso, porcentaje: porcentajes[i]! }))
}

/** Sugiere los juegos más parecidos (coseno sobre atributos) que comparten algo con los elegidos. */
export function recomendar(
  grafo: Grafo,
  elegidos: readonly string[],
  { cuantos = 10 }: Ajustes = {},
): Sugerencia[] {
  const terminos = puntuar(grafo, elegidos)
  if (!Number.isInteger(cuantos) || cuantos < 1) {
    throw new ErrorAtajo(`«cuantos» debe ser un entero de 1 en adelante; llegó ${cuantos}.`)
  }
  const quedan = [...terminos].map(([i, filas]) => ({
    i,
    juego: grafo.juegos[i]!,
    filas,
    puntaje: sumar(filas.map((f) => f[2])),
  }))
  const redondo = (x: number) => Math.floor(x * 1e12 + 0.5)
  quedan.sort((a, b) => redondo(b.puntaje) - redondo(a.puntaje) || comparar(a.juego.id, b.juego.id))
  const lista: Sugerencia[] = []
  let saga = ''
  while (quedan.length && lista.length < cuantos) {
    const k = quedan.findIndex((c) => !saga || c.juego.saga !== saga)
    if (k < 0) break
    const { juego, filas, puntaje } = quedan.splice(k, 1)[0]!
    saga = juego.saga
    lista.push({ id: juego.id, juego: juego.juego, puntaje, camino: caminar(grafo, filas, puntaje, elegidos) })
  }
  if (!lista.length) throw new ErrorAtajo('Ningún otro juego comparte algo con los tuyos; elige otros.')
  return lista
}

/** Explica por qué salieron menos juegos de los pedidos; vacío si salieron todos. */
export function aviso(
  grafo: Grafo,
  elegidos: readonly string[],
  lista: readonly Sugerencia[],
  cuantos = 10,
): string {
  if (lista.length >= cuantos) return ''
  const porque =
    puntuar(grafo, elegidos).size > lista.length
      ? 'los demás que comparten algo son de la misma saga que el último'
      : 'ningún otro comparte algo con los tuyos'
  return `Salen ${lista.length} de ${cuantos}: ${porque}.`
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
  const quien = nombres.get(paso.con) ?? paso.con
  return `${ETIQUETAS[paso.tipo]} ${paso.valor}: ${paso.porcentaje.toFixed(1).replace('.', ',')} % (lo compartes con ${quien})`
}
