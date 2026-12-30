import { useEffect, useRef, useState, type RefObject } from 'react'
import type { Grafo } from '../nucleo/motor'
import { enCalma } from './camino'

export interface Arco {
  de: string
  a: string
  color: number
  grosor: number
  paso: 1 | 2
  carril: number
  tenue?: boolean
}

interface Trazo extends Arco {
  d: string
  clave: string
}

function atajo(x1: number, y1: number, x2: number, y2: number) {
  const dy = y2 - y1
  const corte = Math.min(Math.abs(dy), Math.max(0, x2 - x1 - 24))
  const medio = (x1 + x2 - corte) / 2
  return `M${x1} ${y1}H${medio}L${medio + corte} ${y2}H${x2}`
}

function porElBorde(x1: number, y1: number, x2: number, y2: number, x: number) {
  const s = y2 > y1 ? 1 : -1
  return `M${x1} ${y1}H${x + 8}L${x} ${y1 + 8 * s}V${y2 - 8 * s}L${x + 8} ${y2}H${x2}`
}

/** Dibuja la luz entre los nodos marcados con data-nodo, midiendo dónde quedó cada uno. */
export function Luz({ escena, arcos }: { escena: RefObject<HTMLDivElement | null>; arcos: Arco[] }) {
  const [trazos, setTrazos] = useState<Trazo[]>([])
  const firma = JSON.stringify(arcos)

  useEffect(() => {
    const caja = escena.current!
    const medir = () => {
      const base = caja.getBoundingClientRect()
      const nodos = new Map(
        [...caja.querySelectorAll<HTMLElement>('[data-nodo]')].map((n) => [n.dataset.nodo!, n.getBoundingClientRect()]),
      )
      const enColumnas = caja.dataset.forma === 'columnas'
      setTrazos(
        (JSON.parse(firma) as Arco[]).flatMap((arco) => {
          const de = nodos.get(arco.de)
          const a = nodos.get(arco.a)
          if (!de || !a) return []
          const corre = (arco.carril - 2) * 3
          const y1 = de.top - base.top + de.height / 2 + corre
          const y2 = a.top - base.top + a.height / 2 + corre
          const x2 = a.left - base.left
          const d = enColumnas
            ? atajo(de.right - base.left, y1, x2, y2)
            : porElBorde(de.left - base.left, y1, x2, y2, 4 + arco.carril * 5)
          return [{ ...arco, d, clave: `${arco.de}>${arco.a}>${arco.color}` }]
        }),
      )
    }
    medir()
    const vigia = new ResizeObserver(medir)
    vigia.observe(caja)
    void document.fonts.ready.then(medir)
    return () => vigia.disconnect()
  }, [escena, firma])

  return (
    <svg className="luz" aria-hidden="true">
      {trazos.map((t) => (
        <g key={t.clave} className={`luz${t.color} paso${t.paso}${t.tenue ? ' tenue' : ''}`}>
          <path className="halo" d={t.d} pathLength={1} strokeWidth={t.grosor * 4} />
          <path className="hilo" d={t.d} pathLength={1} strokeWidth={t.grosor} />
          <path className="pulso" d={t.d} pathLength={1} strokeWidth={t.grosor + 1} />
        </g>
      ))}
    </svg>
  )
}

function azar(texto: string) {
  let h = 2166136261
  for (const c of texto) h = Math.imul(h ^ c.codePointAt(0)!, 16777619)
  return (h >>> 0) / 4294967296
}

const LEIDO = '.marca, .barra a, h1, h2, .control > span, .acciones button, .aviso, .paso, .pista, .razones li, .razones p'

/** El cielo: un punto por juego, los que caben; se enciende con el color del juego tuyo al que más se parece. */
export function Cielo({ grafo, elegidos }: { grafo: Grafo; elegidos: { id: string; color: number }[] }) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const firma = JSON.stringify(elegidos)

  useEffect(() => {
    const c = lienzo.current!
    const pintar = () => {
      const escala = Math.min(window.devicePixelRatio || 1, 2)
      const { clientWidth: ancho, clientHeight: alto } = c
      c.width = ancho * escala
      c.height = alto * escala
      const g = c.getContext('2d')!
      g.scale(escala, escala)
      const base = c.getBoundingClientRect()
      const cajas = [...document.querySelectorAll(LEIDO)].map((n) => {
        const r = n.getBoundingClientRect()
        return { left: r.left - base.left, right: r.right - base.left, top: r.top - base.top, bottom: r.bottom - base.top }
      })
      const estilo = getComputedStyle(c)
      const dados = (JSON.parse(firma) as { id: string; color: number }[]).map((e) => ({
        color: estilo.getPropertyValue(`--c${e.color}`),
        indice: grafo.posicion.get(e.id)!,
        suyo: grafo.vectores[grafo.posicion.get(e.id)!]!,
      }))
      const caben = Math.floor((ancho * alto) / 420)
      grafo.juegos.forEach((juego, i) => {
        if (i >= caben && !dados.some((d) => d.indice === i)) return
        let color = '#8d93b8'
        let fuerza = 0
        for (const dado of dados) {
          let valor = dado.indice === i ? 9 : 0
          for (const [a, x] of grafo.vectores[i]!) valor += x * (dado.suyo.get(a) ?? 0)
          if (valor > Math.max(fuerza, 0.12)) [color, fuerza] = [dado.color, valor]
        }
        const x = azar(juego.id) * ancho
        const y = azar(`${juego.id}·`) * alto
        const radio = fuerza > 9 ? 4 : 1 + Math.min(fuerza * 4, 2)
        if (enCalma(x, y, cajas, radio * 3 + 4)) return
        g.fillStyle = color
        if (fuerza > 0.3) {
          g.globalAlpha = 0.16
          g.beginPath()
          g.arc(x, y, radio * 3, 0, 7)
          g.fill()
        }
        g.globalAlpha = fuerza ? 0.85 : 0.3
        g.beginPath()
        g.arc(x, y, radio * 0.7, 0, 7)
        g.fill()
      })
    }
    pintar()
    void document.fonts.ready.then(pintar)
    const vigia = new ResizeObserver(pintar)
    vigia.observe(c)
    return () => vigia.disconnect()
  })

  return <canvas ref={lienzo} className="cielo" aria-hidden="true" />
}
