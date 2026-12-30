import { useId, useState } from 'react'
import { ErrorAtajo, sinAnio, type Juego } from '../nucleo/texto'
import { notaDeCasilla, opciones } from './camino'

interface Props {
  numero: number
  color: number
  juegos: readonly Juego[]
  elegido: Juego | null
  texto: string
  repetido: boolean
  alEscribir: (texto: string) => void
  alElegir: (juego: Juego) => void
  alQuitar?: () => void
}

export function Entrada(p: Props) {
  const [abierta, setAbierta] = useState(false)
  const [activa, setActiva] = useState(0)
  const id = useId()
  let lista: Juego[] = []
  let problema = p.repetido ? 'Ya está arriba; elige otro.' : ''
  if (!p.elegido && p.texto.trim()) {
    try {
      lista = opciones(p.juegos, p.texto)
      problema = notaDeCasilla(p.juegos, p.texto, abierta)
    } catch (error) {
      if (!(error instanceof ErrorAtajo)) throw error
      problema = error.message
    }
  }
  const ver = abierta && lista.length > 0
  const elegir = (juego: Juego) => {
    p.alElegir(juego)
    setAbierta(false)
  }

  return (
    <div className={`entrada luz${p.color}${p.elegido ? ' prendida' : ''}`} data-nodo={`j:${p.elegido?.id ?? p.numero}`}>
      <span className="foco" aria-hidden="true" />
      <input
        id={id}
        role="combobox"
        aria-label={`Juego ${p.numero} que te gustó`}
        aria-expanded={ver}
        aria-controls={`${id}-lista`}
        aria-activedescendant={ver ? `${id}-${activa}` : undefined}
        aria-describedby={problema ? `${id}-nota` : undefined}
        aria-invalid={problema ? true : undefined}
        autoComplete="off"
        spellCheck={false}
        placeholder="Un juego que te gustó"
        value={p.texto}
        onChange={(e) => {
          p.alEscribir(e.target.value)
          setActiva(0)
          setAbierta(true)
        }}
        onFocus={(e) => e.target.select()}
        onBlur={() => setAbierta(false)}
        onKeyDown={(e) => {
          if (e.key === 'Escape') setAbierta(false)
          if (!lista.length) return
          if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault()
            setAbierta(true)
            setActiva((activa + (e.key === 'ArrowDown' ? 1 : lista.length - 1)) % lista.length)
          }
          if (e.key === 'Enter') elegir(lista[activa] ?? lista[0]!)
        }}
      />
      {p.alQuitar && (
        <button type="button" className="quitar" aria-label={`Quitar el juego ${p.numero}`} onClick={p.alQuitar}>
          ×
        </button>
      )}
      <ul id={`${id}-lista`} role="listbox" aria-label="Juegos del catálogo" hidden={!ver}>
        {lista.map((juego, i) => (
          <li
            key={juego.id}
            id={`${id}-${i}`}
            role="option"
            aria-selected={i === activa}
            onPointerDown={(e) => e.preventDefault()}
            onClick={() => elegir(juego)}
          >
            {juego.juego} {sinAnio(juego.juego) === juego.juego && <small>{juego.anio}</small>}
          </li>
        ))}
      </ul>
      {problema && (
        <p id={`${id}-nota`} className="nota" role="status">
          {problema}
        </p>
      )}
    </div>
  )
}
