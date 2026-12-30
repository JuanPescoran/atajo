import * as fc from 'fast-check'
import { describe, expect, it } from 'vitest'
import datos from '../../datos/catalogo.json'
import { construirGrafo, pagerank, razon, recomendar, type Arista } from '../src/nucleo/motor'
import { buscar } from '../src/nucleo/texto'

const juegos = datos.juegos
const grafo = construirGrafo(juegos)
const elegidos = fc.uniqueArray(fc.constantFrom(...juegos.map((j) => j.id)), { minLength: 3, maxLength: 5 })
const solo = { ...juegos[0]!, id: 'zz', juego: 'zz', anio: 2100, genero: 'zz', saga: 'zz', estudio: [], editor: [], plataforma: [] }
const conAislado = construirGrafo([...juegos, solo])

describe('propiedades', () => {
  it('la masa suma 1 en cualquier grafo', () => {
    const pares = fc.array(fc.tuple(fc.nat(7), fc.nat(7), fc.double({ min: 0.1, max: 10, noNaN: true })))
    fc.assert(
      fc.property(pares, fc.nat(7), (aristas, origen) => {
        const vecinos: Arista[][] = Array.from({ length: 8 }, () => [])
        for (const [a, b, w] of aristas) {
          vecinos[a]!.push([b, w])
          vecinos[b]!.push([a, w])
        }
        const semilla = vecinos.map((_, i) => (i === origen ? 1 : 0))
        const suma = pagerank(vecinos, semilla).reduce((t, x) => t + x, 0)
        expect(Math.abs(suma - 1)).toBeLessThan(1e-9)
      }),
    )
  })

  it('repite, no devuelve lo dado, no junta sagas y un juego ajeno no cambia nada', () => {
    fc.assert(
      fc.property(elegidos, (ids) => {
        const lista = recomendar(grafo, ids)
        expect(recomendar(grafo, ids)).toEqual(lista)
        expect(recomendar(conAislado, ids)).toEqual(lista)
        const sagas = lista.map((s) => juegos[grafo.posicion.get(s.id)!]!.saga)
        sagas.forEach((saga, i) => saga && expect(saga).not.toBe(sagas[i + 1]))
        for (const s of lista) {
          expect(ids).not.toContain(s.id)
          expect(s.camino.reduce((t, p) => t + p.aporte, 0)).toBeCloseTo(100, 6)
        }
      }),
      { numRuns: 25 },
    )
  })

  it.each([
    [() => recomendar(grafo, []), 'al menos'],
    [() => recomendar(grafo, ['no']), "'no'"],
    [() => recomendar(grafo, ['doom', 'doom']), 'repetido'],
    [() => recomendar(grafo, ['doom'], { alfa: 1 }), 'alfa'],
    [() => recomendar(grafo, ['doom'], { beta: NaN }), 'beta'],
    [() => recomendar(grafo, ['doom'], { cuantos: 0 }), 'cuantos'],
    [() => pagerank([[[1, 1]], [[0, 1]]], [1, 0], 0.85, 3), 'convergió'],
    [() => buscar(juegos, '  '), 'nombre'],
  ])('dice qué está mal (%#)', (hacer, mensaje) => expect(hacer).toThrow(mensaje))

  it('escribe la razón en español', () => {
    const paso = { tipo: 'saga' as const, valor: 'Doom', aporte: 46.54, con: ['doom'] }
    expect(razon(paso, new Map([['doom', 'Doom']]))).toBe('saga Doom: 46,5 % (lo compartes con Doom)')
  })
})
