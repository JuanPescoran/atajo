import { useState } from 'react'
import datos from '../../../datos/catalogo.json'
import { aviso, construirGrafo, razon, recomendar } from '../nucleo/motor'
import { buscar, ErrorAtajo } from '../nucleo/texto'

const juegos = datos.juegos
const grafo = construirGrafo(juegos)
const nombres = new Map(juegos.map((j) => [j.id, j.juego]))

function sugerir(textos: string[]) {
  try {
    const ids = textos.map((texto) => {
      const hallados = buscar(juegos, texto)
      if (hallados.length === 1) return hallados[0]!.id
      if (!hallados.length) throw new ErrorAtajo(`No encontré «${texto}»; prueba con otro nombre.`)
      const titulos = hallados.slice(0, 8).map((j) => j.juego)
      throw new ErrorAtajo(`«${texto}» puede ser: ${titulos.join('; ')}. Escribe el título completo.`)
    })
    const lista = recomendar(grafo, ids, { cuantos: 5 })
    return { lista, falta: aviso(grafo, ids, lista, 5), error: '' }
  } catch (error) {
    if (!(error instanceof ErrorAtajo)) throw error
    return { lista: [], falta: '', error: error.message }
  }
}

export function App() {
  const [textos, setTextos] = useState(['Doom', 'Tetris', 'The Legend of Zelda'])
  const { lista, falta, error } = sugerir(textos)

  return (
    <main>
      <h1>Atajo</h1>
      {textos.map((texto, i) => (
        <p key={i}>
          <label>
            Juego {i + 1}{' '}
            <input value={texto} onChange={(e) => setTextos(textos.with(i, e.target.value))} />
          </label>
        </p>
      ))}
      {error && <p role="alert">{error}</p>}
      {falta && <p role="status">{falta}</p>}
      <ol>
        {lista.map((sugerencia) => (
          <li key={sugerencia.id}>
            {sugerencia.juego}
            <ul>
              {sugerencia.camino.map((paso) => (
                <li key={`${paso.tipo}:${paso.valor}:${paso.con}`}>{razon(paso, nombres)}</li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </main>
  )
}
