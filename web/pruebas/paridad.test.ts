import { describe, expect, it } from 'vitest'
import datos from '../../datos/catalogo.json'
import { construirGrafo, pagerank, recomendar } from '../src/nucleo/motor'
import { buscar, normalizar } from '../src/nucleo/texto'
import casos from './casos_paridad.json'

const juegos = datos.juegos
const grafo = construirGrafo(juegos)
const cerca = (a: number, b: number) => expect(Math.abs(a - b)).toBeLessThanOrEqual(1e-9)

describe('TypeScript repite a Python', () => {
  it('dos nodos unidos', () => {
    const p = pagerank([[[1, 1]], [[0, 1]]], [1, 0])
    casos.dosNodos.forEach((esperado, i) => cerca(p[i]!, esperado))
    expect(p[0]).toBeCloseTo(0.540541, 6)
    expect(p[1]).toBeCloseTo(0.459459, 6)
  })

  it('normaliza y busca igual', () => {
    for (const { texto, esperado } of casos.normalizar) expect(normalizar(texto)).toBe(esperado)
    for (const { consulta, ids } of casos.buscar) expect(buscar(juegos, consulta).map((j) => j.id)).toEqual(ids)
  })

  it.each(casos.recomendar)('recomienda igual: $elegidos $ajustes', ({ elegidos, ajustes, lista }) => {
    const nuestra = recomendar(grafo, elegidos, ajustes)
    expect(nuestra.map((s) => s.id)).toEqual(lista.map((s) => s.id))
    nuestra.forEach((sugerencia, i) => {
      const esperada = lista[i]!
      cerca(sugerencia.puntaje, esperada.puntaje)
      expect(sugerencia.camino.map((p) => [p.tipo, p.valor, p.con])).toEqual(
        esperada.camino.map((p) => [p.tipo, p.valor, p.con]),
      )
      sugerencia.camino.forEach((paso, j) => cerca(paso.aporte, esperada.camino[j]!.aporte))
    })
  })
})
