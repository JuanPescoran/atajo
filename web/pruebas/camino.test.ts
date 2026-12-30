import { describe, expect, it } from 'vitest'
import datos from '../../datos/catalogo.json'
import { construirGrafo } from '../src/nucleo/motor'
import { calcular, columna, enCalma, estaciones, frase, notaDeCasilla, opciones, porciento } from '../src/pantalla/camino'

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
  it('escribe los porcentajes con punto decimal', () => expect(porciento(39.04)).toBe('39.0 %'))
  it('muestra los porcentajes del núcleo, que suman 100.0 ya redondeados', () => {
    for (const s of calcular(grafo, ids).lista) {
      const decimas = s.camino.reduce((t, p) => t + Math.round(p.porcentaje * 10), 0)
      expect(decimas).toBe(1000)
      expect(estaciones(s.camino).reduce((t, e) => t + Math.round(e.total * 10), 0)).toBe(1000)
    }
  })
  it('enciende los atributos del sugerido y deja los ajenos aparte', () => {
    const { lista } = calcular(grafo, ['doom', 'super-mario-world', 'chrono-trigger'])
    const propias = estaciones(lista[0]!.camino).map((e) => e.clave)
    const { visibles, tenues } = columna(lista, lista[0]!, 8)
    expect(visibles.map((e) => e.clave)).toEqual(propias)
    expect(tenues.length).toBeGreaterThan(0)
    expect(tenues.filter((e) => propias.includes(e.clave))).toEqual([])
    expect(visibles.length + tenues.length).toBeLessThanOrEqual(8)
  })
  it('cuenta la medición en una frase', () => {
    expect(frase({ recall: 20, ndcg: 20 }, 20)).toBe('gana en 20 de 20')
    expect(frase({ recall: 0, ndcg: 0 }, 20)).toBe('pierde en 20 de 20')
    expect(frase({ recall: 15, ndcg: 16 }, 20)).toBe('gana en 15 de 20 (Recall) y en 16 (NDCG)')
  })
  it('apaga el cielo detrás de lo que se lee', () => {
    const cajas = [{ left: 10, right: 50, top: 10, bottom: 30 }]
    expect(enCalma(30, 20, cajas, 0)).toBe(true)
    expect(enCalma(55, 20, cajas, 8)).toBe(true)
    expect(enCalma(90, 20, cajas, 8)).toBe(false)
  })
  it('dice qué hacer con un texto que aún no es un juego', () => {
    expect(notaDeCasilla(datos.juegos, 'qqqqqq', true)).toContain('No está entre los 223')
    expect(notaDeCasilla(datos.juegos, 'mario', true)).toBe('')
    expect(notaDeCasilla(datos.juegos, 'mario', false)).toContain('elige en la lista')
    expect(notaDeCasilla(datos.juegos, 'doo', false)).toBe('Elige uno de la lista.')
  })
})
