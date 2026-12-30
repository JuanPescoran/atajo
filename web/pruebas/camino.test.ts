import { describe, expect, it } from 'vitest'
import datos from './catalogo_prueba.json'
import { abrir, type Compacto } from '../src/nucleo/catalogo'
import { construirGrafo } from '../src/nucleo/motor'
import { calcular, columna, enCalma, estaciones, leer, miles, notaDeCasilla, opciones, porciento, veredicto } from '../src/pantalla/camino'

const juegos = abrir(datos as unknown as Compacto)
const grafo = construirGrafo(juegos)
const ids = ['1001', '1002', '1003']
const decimas = (valores: number[]) => valores.reduce((t, v) => t + Math.round(v * 10), 0)

describe('camino de la pantalla', () => {
  it.each([0, 0.3, 0.55, 1])('junta por atributo sin perder aporte y suma 100.0 con λ %s', (lambda) => {
    const { lista } = calcular(grafo, ids, lambda)
    expect(lista).toHaveLength(5)
    for (const sugerencia of lista) {
      const juntas = estaciones(sugerencia.camino)
      expect(new Set(juntas.map((e) => e.clave)).size).toBe(juntas.length)
      expect(juntas.flatMap((e) => e.con)).toHaveLength(sugerencia.camino.length)
      expect(decimas(juntas.map((e) => e.total))).toBe(1000)
    }
  })
  it('pone primero que sea conocido y después lo que más pesa', () => {
    for (const { camino } of calcular(grafo, ids, 0.3).lista) {
      const [primera, ...resto] = estaciones(camino)
      if (camino.some((p) => p.tipo === 'popularidad')) expect(primera!.tipo).toBe('popularidad')
      expect(resto.map((e) => e.total)).toEqual(resto.map((e) => e.total).toSorted((a, b) => b - a))
    }
    expect(calcular(grafo, ids, 0).lista.flatMap((s) => s.camino).some((p) => p.tipo === 'popularidad')).toBe(false)
  })
  it('con menos de tres juegos dice cuántos faltan', () => {
    expect(calcular(grafo, [], 0.5).falta).toBe('Faltan 3 juegos para encender el camino.')
    expect(calcular(grafo, ids.slice(1), 0.5).falta).toBe('Falta 1 juego para encender el camino.')
  })
  it('un juego repetido es un error dicho, no un número', () => {
    const r = calcular(grafo, ['1001', '1001', '1002'], 0.5)
    expect(r.error).toContain('repetido')
    expect(r.lista).toEqual([])
  })
  it('ofrece juegos al escribir, también con un error de tecla', () => {
    expect(opciones(juegos, 'puen')[0]!.juego).toMatch(/^Puente/)
    expect(opciones(juegos, 'puente rjoo')[0]!.juego).toBe('Puente Rojo')
    expect(opciones(juegos, 'qqqqqq')).toEqual([])
    expect(opciones(juegos, '  ')).toEqual([])
  })
  it('escribe números como en el Perú', () => {
    expect(porciento(39.04)).toBe('39.0 %')
    expect([7, 999, 1000, 1234567].map(miles)).toEqual(['7', '999', '1,000', '1,234,567'])
    expect(leer({ tipo: 'popularidad', valor: '45230' })).toEqual({ clase: 'es conocido', valor: '45,230 reseñas' })
  })
  it('enciende los atributos del sugerido y deja los ajenos aparte', () => {
    const { lista } = calcular(grafo, ids, 0.3)
    const propias = estaciones(lista[0]!.camino).map((e) => e.clave)
    const { visibles, resto, tenues } = columna(lista, lista[0]!, 8)
    expect([...visibles, ...resto].map((e) => e.clave)).toEqual(propias)
    expect(tenues.filter((e) => propias.includes(e.clave))).toEqual([])
    expect(visibles.length + tenues.length).toBeLessThanOrEqual(9)
  })
  it('solo declara un ganador si el intervalo no cruza el cero', () => {
    expect(veredicto({ bajo: 0.01, alto: 0.03 })).toBe('le gana a')
    expect(veredicto({ bajo: -0.03, alto: -0.01 })).toBe('pierde contra')
    expect(veredicto({ bajo: 0, alto: 0.03 })).toBe('empata con')
  })
  it('apaga el cielo detrás de lo que se lee', () => {
    const cajas = [{ left: 10, right: 50, top: 10, bottom: 30 }]
    expect(enCalma(30, 20, cajas, 0)).toBe(true)
    expect(enCalma(55, 20, cajas, 8)).toBe(true)
    expect(enCalma(90, 20, cajas, 8)).toBe(false)
  })
  it('dice qué hacer con un texto que aún no es un juego', () => {
    expect(notaDeCasilla(juegos, 'qqqqqq', true)).toContain(`No está entre los ${juegos.length}`)
    expect(notaDeCasilla(juegos, 'faro', true)).toBe('')
    expect(notaDeCasilla(juegos, 'faro perdido', false)).toContain('elige en la lista')
    expect(notaDeCasilla(juegos, 'puente roj', false)).toBe('Elige uno de la lista.')
  })
})
