import { describe, expect, it } from 'vitest'
import { aviso, construirGrafo, recomendar } from '../src/nucleo/motor'
import { buscar, normalizar } from '../src/nucleo/texto'
import casos from './casos_paridad.json'

const grafo = construirGrafo(casos.juegos)
const cerca = (a: number, b: number) => expect(Math.abs(a - b)).toBeLessThanOrEqual(1e-9)

describe('TypeScript repite a Python', () => {
  it('normaliza y busca igual', () => {
    for (const { texto, esperado } of casos.normalizar) expect(normalizar(texto)).toBe(esperado)
    for (const { consulta, ids } of casos.buscar) expect(buscar(casos.juegos, consulta).map((j) => j.id)).toEqual(ids)
  })

  it.each(casos.recomendar)('recomienda igual: $elegidos λ $lambda, $cuantos', ({ elegidos, cuantos, lista, ...caso }) => {
    const nuestra = recomendar(grafo, elegidos, caso.lambda, cuantos)
    expect(aviso(nuestra, cuantos)).toBe(caso.aviso)
    expect(nuestra.map((s) => s.id)).toEqual(lista.map((s) => s.id))
    nuestra.forEach((sugerencia, i) => {
      const esperada = lista[i]!
      cerca(sugerencia.puntaje, esperada.puntaje)
      expect(sugerencia.camino.map((p) => [p.tipo, p.valor, p.con, p.porcentaje])).toEqual(
        esperada.camino.map((p) => [p.tipo, p.valor, p.con, p.porcentaje]),
      )
      sugerencia.camino.forEach((paso, j) => cerca(paso.aporte, esperada.camino[j]!.aporte))
    })
  })
})
