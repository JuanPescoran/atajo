import { describe, expect, it } from 'vitest'
import datos from '../../datos/catalogo.json'
import { construirGrafo } from '../src/nucleo/motor'
import { calcular, estaciones, opciones, porciento } from '../src/pantalla/camino'

const grafo = construirGrafo(datos.juegos)
const ids = ['doom', 'tetris', 'the-legend-of-zelda']

describe('camino de la pantalla', () => {
  it('junta por atributo sin perder aporte: suma 100 %', () => {
    for (const sugerencia of calcular(grafo, ids).lista) {
      const juntas = estaciones(sugerencia.camino)
      expect(new Set(juntas.map((e) => e.clave)).size).toBe(juntas.length)
      expect(juntas.reduce((t, e) => t + e.total, 0)).toBeCloseTo(100, 6)
      expect(juntas.flatMap((e) => e.con)).toHaveLength(sugerencia.camino.length)
      expect(juntas.map((e) => e.total)).toEqual(juntas.map((e) => e.total).toSorted((a, b) => b - a))
    }
  })
  it('con menos de tres juegos dice cuántos faltan', () => {
    expect(calcular(grafo, []).falta).toBe('Faltan 3 juegos para encender el camino.')
    expect(calcular(grafo, ids.slice(1)).falta).toBe('Falta 1 juego para encender el camino.')
  })
  it('un juego repetido es un error dicho, no un número', () => {
    const r = calcular(grafo, ['doom', 'doom', 'tetris'])
    expect(r.error).toContain('repetido')
    expect(r.lista).toEqual([])
  })
  it('ofrece juegos al escribir, también con un error de tecla', () => {
    expect(opciones(datos.juegos, 'doo')[0]!.id).toBe('doom')
    expect(opciones(datos.juegos, 'tetrsi')[0]!.id).toBe('tetris')
    expect(opciones(datos.juegos, 'qqqqqq')).toEqual([])
    expect(opciones(datos.juegos, '  ')).toEqual([])
  })
  it('escribe los porcentajes con coma', () => expect(porciento(39.04)).toBe('39,0 %'))
})
