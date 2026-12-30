interface Props {
  valor: number
  medido: number
  alMover: (valor: number) => void
}

/** Reparte el puntaje entre parecerse a lo tuyo y ser conocido. El punto marca el valor que salió de medir. */
export function Control({ valor, medido, alMover }: Props) {
  return (
    <div className="control">
      <span aria-hidden="true">más escondidos</span>
      <span aria-hidden="true">más conocidos</span>
      <div className="riel" style={{ '--medido': medido, '--valor': valor } as React.CSSProperties}>
        <input
          type="range"
          min={0}
          max={100}
          step={5}
          value={Math.round(valor * 100)}
          aria-label="Cuánto pesa que el juego sea conocido"
          aria-valuetext={`${Math.round(valor * 100)} de 100${valor === medido ? ', el valor medido' : ''}`}
          onChange={(e) => alMover(Number(e.target.value) / 100)}
        />
      </div>
    </div>
  )
}
