import * as fc from 'fast-check'
import { describe, expect, it } from 'vitest'
import datos from '../../datos/catalogo.json'
import { aviso, construirGrafo, razon, recomendar } from '../src/nucleo/motor'
import { buscar } from '../src/nucleo/texto'

const juegos = datos.juegos
const grafo = construirGrafo(juegos)
const elegidos = fc.uniqueArray(fc.constantFrom(...juegos.map((j) => j.id)), { minLength: 3, maxLength: 5 })
const solo = { ...juegos[0]!, id: 'zz', juego: 'zz', anio: 2100, genero: 'zz', saga: 'zz', estudio: [], editor: [], plataforma: [] }
const conAislado = construirGrafo([...juegos, solo])

describe('propiedades', () => {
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
          for (const paso of s.camino) expect(ids).toContain(paso.con)
        }
      }),
      { numRuns: 25 },
    )
  })

  it.each([
    [() => recomendar(grafo, []), 'al menos'],
    [() => recomendar(grafo, ['no']), "'no'"],
    [() => recomendar(grafo, ['doom', 'doom']), 'repetido'],
    [() => recomendar(grafo, ['doom'], { cuantos: 0 }), 'cuantos'],
    [() => buscar(juegos, '  '), 'nombre'],
  ])('dice qué está mal (%#)', (hacer, mensaje) => expect(hacer).toThrow(mensaje))

  it('no rellena y lo dice', () => {
    const lista = recomendar(grafo, ['adventure'], { cuantos: 200 })
    expect(lista.length).toBeLessThan(200)
    expect(aviso(grafo, ['adventure'], lista, 200)).toContain(`Salen ${lista.length} de 200`)
  })

  it('escribe la razón en español', () => {
    const paso = { tipo: 'saga' as const, valor: 'Doom', aporte: 46.54, con: 'doom' }
    expect(razon(paso, new Map([['doom', 'Doom']]))).toBe('saga Doom: 46,5 % (lo compartes con Doom)')
  })
})

describe('homónimos', () => {
  const lista = ['God of War (2005)', 'God of War (2018)', 'God of War II'].map((juego) => ({ ...solo, juego }))

  it.each([
    ['god of war', ['God of War (2005)', 'God of War (2018)']],
    ['God of War (2005)', ['God of War (2005)']],
    ['god of war 2018', ['God of War (2018)']],
    ['god of wat', ['God of War (2005)', 'God of War (2018)']],
    ['dom', []],
  ])('busca «%s»', (consulta, esperado) => {
    expect(buscar(lista, consulta).map((j) => j.juego)).toEqual(esperado)
  })
})
