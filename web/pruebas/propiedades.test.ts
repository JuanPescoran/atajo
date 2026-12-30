import * as fc from 'fast-check'
import { describe, expect, it } from 'vitest'
import casos from './casos_paridad.json'
import datos from './catalogo_muestra.json'
import { abrir, type Compacto } from '../src/nucleo/catalogo'
import { aviso, comparar, construirGrafo, recomendar } from '../src/nucleo/motor'
import { buscar, type Juego } from '../src/nucleo/texto'

const juegos: Juego[] = casos.juegos
const grafo = construirGrafo(juegos)
const elegidos = fc.uniqueArray(fc.constantFrom(...juegos.map((j) => j.id)), { minLength: 1, maxLength: 5 })
const lambdas = fc.integer({ min: 0, max: 20 }).map((n) => n / 20)
const fila = (id: string, cambio: Partial<Juego> = {}): Juego => ({
  id, juego: id, anio: null, estudio: [], editor: [], genero: [], etiqueta: [], resenas: 0, ...cambio,
})
const decimas = (valores: number[]) => valores.reduce((t, v) => t + Math.round(v * 10), 0)

it('abre el catálogo compacto igual que Python', () => {
  expect(abrir(datos as unknown as Compacto)).toEqual(juegos)
})

describe('propiedades', () => {
  it('repite, no devuelve lo dado, ordena por puntaje y las razones suman 100.0', () => {
    fc.assert(
      fc.property(elegidos, lambdas, (ids, lambda) => {
        let lista
        try {
          lista = recomendar(grafo, ids, lambda, 20)
        } catch (error) {
          expect((error as Error).message).toContain('comparte algo')
          return
        }
        expect(recomendar(grafo, ids, lambda, 20)).toEqual(lista)
        expect(lista.every((s, i) => !i || s.puntaje <= lista[i - 1]!.puntaje + 1e-12)).toBe(true)
        for (const s of lista) {
          expect(ids).not.toContain(s.id)
          expect(decimas(s.camino.map((p) => p.porcentaje))).toBe(1000)
          for (const paso of s.camino) expect(paso.tipo === 'popularidad' ? [''] : ids).toContain(paso.con)
        }
      }),
      { numRuns: 200 },
    )
  })

  it.each([
    [() => recomendar(grafo, [], 0.5), 'al menos'],
    [() => recomendar(grafo, ['no'], 0.5), '«no»'],
    [() => recomendar(grafo, ['1001', '1001'], 0.5), 'repetido'],
    [() => recomendar(grafo, ['1001'], 0.5, 0), 'cantidad de sugerencias'],
    [() => recomendar(grafo, ['1001'], 1.1), '0 a 1'],
    [() => recomendar(grafo, ['1001'], NaN), '0 a 1'],
    [() => buscar(juegos, '  '), 'nombre'],
  ])('dice qué está mal (%#)', (hacer, mensaje) => expect(hacer).toThrow(mensaje))

  it('no rellena con famosos que no comparten nada, y lo dice', () => {
    const corto = construirGrafo([
      fila('a', { genero: ['g'] }),
      fila('b', { genero: ['g'] }),
      fila('famoso', { genero: ['otro'], resenas: 1e9 }),
      fila('z', { genero: ['otro'] }),
    ])
    const lista = recomendar(corto, ['a'], 1)
    expect(lista.map((s) => s.id)).toEqual(['b'])
    expect(aviso(lista, 10)).toContain('Salen 1 de 10')
  })
})

describe('homónimos', () => {
  const lista = ['Faro (2005)', 'Faro (2018)', 'Faro II', 'Isla (AppID 77)'].map((juego) => fila(juego))

  it.each([
    ['faro', ['Faro (2005)', 'Faro (2018)']],
    ['Faro (2005)', ['Faro (2005)']],
    ['faro 2018', ['Faro (2018)']],
    ['fraro', ['Faro (2005)', 'Faro (2018)']],
    ['isla', ['Isla (AppID 77)']],
    ['dom', []],
  ])('busca «%s»', (consulta, esperado) => {
    expect(buscar(lista, consulta).map((j) => j.juego)).toEqual(esperado)
  })
})

describe('orden', () => {
  it('los empates los decide el id y no el orden de las filas', () => {
    const lista = recomendar(construirGrafo(['c', 'b', 'a'].map((id) => fila(id, { genero: ['g'] }))), ['c'], 0.5)
    expect(lista.map((s) => s.id)).toEqual(['a', 'b'])
  })
  it('compara por punto de código, como Python', () => {
    fc.assert(
      fc.property(fc.string({ unit: 'binary' }), fc.string({ unit: 'binary' }), (a, b) => {
        const puntos = (t: string) => Array.from(t, (c) => c.codePointAt(0)!)
        const [x, y] = [puntos(a), puntos(b)]
        const i = x.findIndex((p, n) => p !== y[n])
        const esperado = i < 0 ? x.length - y.length : i < y.length ? x[i]! - y[i]! : 1
        expect(Math.sign(comparar(a, b))).toBe(Math.sign(esperado))
      }),
    )
  })
})
