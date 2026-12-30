import { ErrorAtajo, type Juego } from './texto'

export type Tipo = 'etiqueta' | 'empresa' | 'popularidad'
export interface Atributo {
  tipo: Tipo
  valor: string
}
export interface Grafo {
  juegos: readonly Juego[]
  claves: Atributo[]
  vectores: Map<number, number>[]
  con: number[][]
  popularidad: number[]
  posicion: Map<string, number>
}
/** `con` es el juego tuyo con el que se comparte; va vacío cuando la razón es que el juego es conocido. */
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

const clave = (a: Atributo) => `${a.tipo}:${a.valor}`
const sumar = (valores: readonly number[]) => valores.reduce((total, v) => total + v, 0)

/** Orden por punto de código, como en Python. */
export function comparar(a: string, b: string): number {
  const corto = Math.min(a.length, b.length)
  for (let i = 0; i < corto; i++) {
    if (a.charCodeAt(i) !== b.charCodeAt(i)) return a.codePointAt(i)! - b.codePointAt(i)!
  }
  return a.length - b.length
}

/** Atributos de un juego, sin repetir. El género cuenta como una etiqueta más. */
export function atributos(juego: Juego): Atributo[] {
  const pares: Atributo[] = [
    ...[...juego.genero, ...juego.etiqueta].map((valor) => ({ tipo: 'etiqueta' as const, valor })),
    ...[...juego.estudio, ...juego.editor].map((valor) => ({ tipo: 'empresa' as const, valor })),
  ]
  return [...new Map(pares.filter((p) => p.valor).map((p) => [clave(p), p])).values()]
}

/** Grafo juego–atributo. Solo entran los atributos de dos juegos o más; cada uno pesa ln(1 + N/n_a). */
export function construirGrafo(juegos: readonly Juego[]): Grafo {
  const propios = juegos.map((j) => atributos(j).map((atributo) => ({ atributo, clave: clave(atributo) })))
  const cuentas = new Map<string, { atributo: Atributo; n: number }>()
  for (const { atributo, clave } of propios.flat()) {
    const cuenta = cuentas.get(clave)
    if (cuenta) cuenta.n++
    else cuentas.set(clave, { atributo, n: 1 })
  }
  const usados = [...cuentas].filter(([, c]) => c.n >= 2).sort(([a], [b]) => comparar(a, b))
  const lugar = new Map(usados.map(([k], i) => [k, i]))
  const suyos = propios.map((pares) => pares.flatMap((p) => lugar.get(p.clave) ?? []).sort((a, b) => a - b))
  const conectados = suyos.filter((s) => s.length).length
  const pesos = usados.map(([, c]) => Math.log(1 + conectados / c.n))
  const con: number[][] = usados.map(() => [])
  const vectores = suyos.map((lista, i) => {
    const norma = Math.sqrt(sumar(lista.map((a) => pesos[a]! * pesos[a]!)))
    for (const a of lista) con[a]!.push(i)
    return new Map(lista.map((a) => [a, pesos[a]! / norma]))
  })
  return {
    juegos,
    claves: usados.map(([, c]) => c.atributo),
    vectores,
    con,
    popularidad: juegos.map((j) => Math.log(1 + j.resenas)),
    posicion: new Map(juegos.map((j, i) => [j.id, i])),
  }
}

/** Comprueba que sea una lista de ids del catálogo, sin repetidos. */
export function validarElegidos(grafo: Grafo, elegidos: readonly string[]): void {
  if (!elegidos.length) throw new ErrorAtajo('Elige al menos un juego.')
  for (const id of elegidos) {
    if (!grafo.posicion.has(id)) {
      throw new ErrorAtajo(`No hay ningún juego «${id}» en el catálogo; búscalo por nombre.`)
    }
  }
  if (new Set(elegidos).size !== elegidos.length) {
    throw new ErrorAtajo('Hay un juego repetido; escribe cada uno una sola vez.')
  }
}

type Termino = readonly [con: string, atributo: number, valor: number]

function terminosDelCoseno(grafo: Grafo, elegidos: readonly string[]): Map<number, Termino[]> {
  validarElegidos(grafo, elegidos)
  const dados = new Set(elegidos.map((id) => grafo.posicion.get(id)!))
  const terminos = new Map<number, Termino[]>()
  for (const id of elegidos) {
    for (const [a, x] of grafo.vectores[grafo.posicion.get(id)!]!) {
      for (const j of grafo.con[a]!) {
        if (dados.has(j)) continue
        const termino: Termino = [id, a, x * grafo.vectores[j]!.get(a)!]
        const filas = terminos.get(j)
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

interface Candidato {
  juego: Juego
  terminos: Termino[]
  total: number
  parecido: number
  popular: number
  puntaje: number
}

function caminar(grafo: Grafo, c: Candidato, elegidos: readonly string[]): Paso[] {
  const pasos =
    c.parecido > 0
      ? c.terminos.map(([con, a, valor]) => ({
          ...grafo.claves[a]!,
          con,
          aporte: (((100 * c.parecido) / c.puntaje) * valor) / c.total,
        }))
      : []
  if (c.popular > 0 || !pasos.length) {
    pasos.push({
      tipo: 'popularidad',
      valor: String(c.juego.resenas),
      con: '',
      aporte: c.puntaje ? (100 * c.popular) / c.puntaje : 100,
    })
  }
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

/** puntaje = (1−λ)·parecido + λ·popularidad, solo entre los juegos que comparten algo con los elegidos. */
export function recomendar(grafo: Grafo, elegidos: readonly string[], lambda: number, cuantos = 10): Sugerencia[] {
  if (!(lambda >= 0 && lambda <= 1)) {
    throw new ErrorAtajo(`«lambda» debe ser un número de 0 a 1; llegó ${lambda}.`)
  }
  if (!Number.isInteger(cuantos) || cuantos < 1) {
    throw new ErrorAtajo(`La cantidad de sugerencias debe ser un entero de 1 en adelante; llegó ${cuantos}.`)
  }
  const crudos = [...terminosDelCoseno(grafo, elegidos)].map(([i, terminos]) => ({
    juego: grafo.juegos[i]!,
    terminos,
    total: sumar(terminos.map((t) => t[2])),
    fama: grafo.popularidad[i]!,
  }))
  if (!crudos.length) throw new ErrorAtajo('Ningún otro juego comparte algo con los tuyos; elige otros.')
  let mayor = 0
  let bajo = Infinity
  let alto = -Infinity
  for (const { total, fama } of crudos) {
    mayor = Math.max(mayor, total)
    bajo = Math.min(bajo, fama)
    alto = Math.max(alto, fama)
  }
  const candidatos: Candidato[] = crudos.map(({ fama, ...c }) => {
    const parecido = (1 - lambda) * (c.total / mayor)
    const popular = lambda * (alto > bajo ? (fama - bajo) / (alto - bajo) : 1)
    return { ...c, parecido, popular, puntaje: parecido + popular }
  })
  const redondo = (x: number) => Math.floor(x * 1e12 + 0.5)
  return candidatos
    .sort((a, b) => redondo(b.puntaje) - redondo(a.puntaje) || comparar(a.juego.id, b.juego.id))
    .slice(0, cuantos)
    .map((c) => ({ id: c.juego.id, juego: c.juego.juego, puntaje: c.puntaje, camino: caminar(grafo, c, elegidos) }))
}

/** Explica por qué salieron menos juegos de los pedidos; vacío si salieron todos. */
export function aviso(lista: readonly Sugerencia[], cuantos: number): string {
  return lista.length >= cuantos ? '' : `Salen ${lista.length} de ${cuantos}: ningún otro comparte algo con los tuyos.`
}
