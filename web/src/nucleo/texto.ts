export class ErrorAtajo extends Error {}

export interface Juego {
  id: string
  juego: string
  anio: number | null
  estudio: readonly string[]
  editor: readonly string[]
  genero: readonly string[]
  etiqueta: readonly string[]
  resenas: number
}

const ROMANOS = new Map(
  ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x', 'xi', 'xii', 'xiii', 'xiv', 'xv'].map(
    (romano, i) => [romano, String(i + 1)],
  ),
)

/** Minúsculas, sin tildes ni signos y con los números romanos como cifras. */
export function normalizar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/\p{Mn}/gu, '')
    .toLowerCase()
    .replace(/[.'’]/g, '')
    .split(/[^\p{L}\p{N}]+/u)
    .filter(Boolean)
    .map((palabra) => ROMANOS.get(palabra) ?? palabra)
    .join(' ')
}

/** El título sin el año o el AppID entre paréntesis que distingue a dos juegos homónimos. */
export function sinAnio(titulo: string): string {
  return titulo.replace(/ \((?:(?:19|20)\d\d|AppID \d+)\)$/, '')
}

/** Dice si dos textos difieren en a lo más una tecla: cambiada, de más, de menos o dos invertidas. */
export function aUnError(a: string, b: string): boolean {
  if (a === b) return true
  if (Math.abs(a.length - b.length) > 1) return false
  let i = 0
  while (i < Math.min(a.length, b.length) && a[i] === b[i]) i++
  if (a.length === b.length) {
    const invertidas = a.slice(i + 2) === b.slice(i + 2) && a[i] === b[i + 1] && a[i + 1] === b[i]
    return a.slice(i + 1) === b.slice(i + 1) || invertidas
  }
  const [largo, corto] = a.length > b.length ? [a, b] : [b, a]
  return largo.slice(i + 1) === corto.slice(i)
}

const numeros = (texto: string) =>
  texto
    .split(' ')
    .filter((p) => /^\p{Nd}+$/u.test(p))
    .sort()
    .join(' ')

/** Devuelve los juegos que calzan con la consulta: ninguno, uno o varios entre los que preguntar. */
export function buscar(juegos: readonly Juego[], consulta: string): Juego[] {
  const q = normalizar(consulta)
  if (!q) throw new ErrorAtajo('Escribe el nombre de un juego; llegó un texto vacío.')
  const nombres = juegos.map(
    (juego) => [[normalizar(juego.juego), normalizar(sinAnio(juego.juego))], juego] as const,
  )
  const filtrar = (calza: (formas: readonly string[]) => boolean) => nombres.filter(([f]) => calza(f)).map(([, j]) => j)
  const exactos = filtrar((formas) => formas.includes(q))
  if (exactos.length) return exactos
  if (q.length >= 4) {
    const parecidos = filtrar((formas) => formas.some((n) => numeros(n) === numeros(q) && aUnError(q, n)))
    if (parecidos.length) return parecidos
  }
  return q.length >= 3 ? filtrar((formas) => ` ${formas[0]} `.includes(` ${q} `)) : []
}
