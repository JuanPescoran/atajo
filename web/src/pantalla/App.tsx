import { useEffect, useRef, useState } from 'react'
import datos from '../../../datos/catalogo.json'
import { construirGrafo, type Sugerencia } from '../nucleo/motor'
import { sinAnio, type Juego } from '../nucleo/texto'
import { calcular, columna, estaciones, MAXIMO, MINIMO, NOMBRE_TIPO, porciento } from './camino'
import { Entrada } from './Entrada'
import { Cielo, Luz, type Arco } from './Lienzo'
import { Medicion } from './Medicion'

const juegos: readonly Juego[] = datos.juegos
const grafo = construirGrafo(juegos)
const porId = new Map(juegos.map((j) => [j.id, j]))

interface Ranura {
  llave: number
  texto: string
  id: string | null
}

const ranura = (llave: number, id: string | null = null): Ranura => ({
  llave,
  id,
  texto: id ? porId.get(id)!.juego : '',
})
const EJEMPLO = ['doom', 'super-mario-world', 'chrono-trigger']
const vacias = () => Array.from({ length: MINIMO }, (_, i) => ranura(i))

function useAncho(consulta: string) {
  const [cumple, setCumple] = useState(() => matchMedia(consulta).matches)
  useEffect(() => {
    const medio = matchMedia(consulta)
    const cambiar = () => setCumple(medio.matches)
    medio.addEventListener('change', cambiar)
    return () => medio.removeEventListener('change', cambiar)
  }, [consulta])
  return cumple
}

function arcosDe(
  lista: Sugerencia[],
  elegido: Sugerencia,
  visibles: Set<string>,
  colores: Map<string, number>,
) {
  const arcos = new Map<string, Arco>()
  for (const sugerencia of [elegido, ...lista.filter((s) => s !== elegido)]) {
    const tenue = sugerencia !== elegido
    for (const estacion of estaciones(sugerencia.camino)) {
      if (!visibles.has(estacion.clave)) continue
      for (const { id, porcentaje } of estacion.con) {
        const color = colores.get(id)!
        const grosor = tenue ? 1 : 1.2 + Math.min(porcentaje / 9, 3)
        const comun = { color, grosor, carril: color, tenue }
        const entrada = `${id}>${estacion.clave}`
        if (!arcos.has(entrada)) arcos.set(entrada, { ...comun, de: `j:${id}`, a: `e:${estacion.clave}`, paso: 1 })
        arcos.set(`${estacion.clave}>${sugerencia.id}>${color}`, {
          ...comun,
          de: `e:${estacion.clave}`,
          a: `d:${sugerencia.id}`,
          paso: 2,
        })
      }
    }
  }
  return [...arcos.values()].sort((a, b) => Number(b.tenue) - Number(a.tenue))
}

export function App() {
  const [ranuras, setRanuras] = useState(() => EJEMPLO.map((id, i) => ranura(i, id)))
  const [tocado, setTocado] = useState<string | null>(null)
  const [abierto, setAbierto] = useState(false)
  const escena = useRef<HTMLDivElement>(null)
  const columnas = useAncho('(min-width: 900px)')

  const usados = new Set<string>()
  const repetidas = new Set<number>()
  const colores = new Map<string, number>()
  ranuras.forEach((r, i) => {
    if (!r.id) return
    if (usados.has(r.id)) repetidas.add(r.llave)
    else colores.set(r.id, i)
    usados.add(r.id)
  })
  const ids = [...colores.keys()]
  const { lista, falta, error } = calcular(grafo, ids)
  const posicion = Math.max(0, lista.findIndex((s) => s.id === tocado))
  const elegido = lista[posicion]

  const tope = columnas ? 8 : 4
  const partes = elegido && columna(lista, elegido, tope)
  const todas = elegido ? estaciones(elegido.camino) : []
  const visibles = abierto ? todas : (partes?.visibles ?? [])
  const resto = abierto ? [] : (partes?.resto ?? [])
  const tenues = columnas && !abierto ? (partes?.tenues ?? []) : []
  const arcos = elegido
    ? arcosDe(columnas ? lista : [elegido], elegido, new Set([...visibles, ...tenues].map((e) => e.clave)), colores)
    : []

  const cambiar = (llave: number, nueva: Partial<Ranura>) => {
    setRanuras(ranuras.map((r) => (r.llave === llave ? { ...r, ...nueva } : r)))
    setTocado(null)
    setAbierto(false)
  }
  const mover = (paso: number) => {
    setTocado(lista[(posicion + paso + lista.length) % lista.length]!.id)
    setAbierto(false)
  }
  const vacio = ranuras.every((r) => !r.texto)

  return (
    <>
      <header className="barra">
        <span className="marca">
          <svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true">
            <path d="M3 3h10v10H3zM19 19h10v10H19z" />
            <path d="M6 26 26 6" fill="none" stroke="currentColor" strokeWidth="4" />
            <circle cx="6" cy="26" r="4.5" />
            <circle cx="26" cy="6" r="4.5" />
          </svg>
          Atajo
        </span>
        <a href="#medicion">¿Le gana a lo popular?</a>
      </header>

      <main>
        <section className="juego" aria-labelledby="titulo">
          <Cielo grafo={grafo} elegidos={ids.map((id) => ({ id, color: colores.get(id)! }))} />
          <h1 id="titulo">De tus juegos a uno nuevo</h1>
          <div className="escena" ref={escena} data-forma={columnas ? 'columnas' : 'tramos'}>
            <Luz escena={escena} arcos={arcos} />

            <div className="tuyos" role="group" aria-label="Juegos que te gustaron">
              {ranuras.map((r, i) => (
                <Entrada
                  key={r.llave}
                  numero={i + 1}
                  color={i}
                  juegos={juegos}
                  elegido={r.id ? porId.get(r.id)! : null}
                  texto={r.texto}
                  repetido={repetidas.has(r.llave)}
                  alEscribir={(texto) => cambiar(r.llave, { texto, id: null })}
                  alElegir={(j) => cambiar(r.llave, { texto: j.juego, id: j.id })}
                  alQuitar={
                    ranuras.length > MINIMO ? () => setRanuras(ranuras.filter((o) => o.llave !== r.llave)) : undefined
                  }
                />
              ))}
              <div className="acciones">
                {ranuras.length < MAXIMO && (
                  <button type="button" onClick={() => setRanuras([...ranuras, ranura(Math.max(...ranuras.map((r) => r.llave)) + 1)])}>
                    + Otro juego
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setRanuras(vacio ? EJEMPLO.map((id, i) => ranura(i, id)) : vacias())
                    setTocado(null)
                  }}
                >
                  {vacio ? 'Probar un ejemplo' : 'Vaciar'}
                </button>
              </div>
            </div>

            {(error || falta) && (
              <p className={lista.length ? 'aviso' : 'aviso grande'} role={error ? 'alert' : 'status'}>
                {error || falta}
              </p>
            )}

            {elegido && (
              <>
                <div className="comparten">
                  <h2>Lo que comparten</h2>
                  <ul>
                    {visibles.map((e) => (
                      <li key={e.clave} data-nodo={`e:${e.clave}`} className="estacion">
                        <span>
                          <small>{NOMBRE_TIPO[e.tipo]}</small> {e.tipo === 'decada' ? `de ${e.valor}` : e.valor}
                        </span>
                        <b>
                          {porciento(e.total)}
                          <i aria-hidden="true">
                            {e.con.map((c) => (
                              <i key={c.id} className={`punto luz${colores.get(c.id)}`} />
                            ))}
                          </i>
                          <span className="oculto">, con {e.con.map((c) => porId.get(c.id)!.juego).join(' y ')}</span>
                        </b>
                      </li>
                    ))}
                    {tenues.map((e) => (
                      <li key={e.clave} data-nodo={`e:${e.clave}`} className="estacion tenue">
                        <span>
                          <small>{NOMBRE_TIPO[e.tipo]}</small> {e.tipo === 'decada' ? `de ${e.valor}` : e.valor}
                          <span className="oculto">, de otros sugeridos</span>
                        </span>
                      </li>
                    ))}
                  </ul>
                  {todas.length > tope + 1 && (
                    <button type="button" className="mas" onClick={() => setAbierto(!abierto)}>
                      {resto.length
                        ? `Ver ${resto.length} atributos más (${porciento(resto.reduce((t, e) => t + e.total, 0))})`
                        : 'Ver menos'}
                    </button>
                  )}
                </div>

                <div className="destinos">
                  <h2>Sugeridos</h2>
                  <ol aria-live="polite">
                    {lista.map((s, i) => {
                      const juego = porId.get(s.id)!
                      const oculto = !columnas && s !== elegido
                      return (
                        <li key={s.id} hidden={oculto}>
                          <button
                            type="button"
                            className="destino"
                            data-nodo={`d:${s.id}`}
                            aria-pressed={columnas ? s === elegido : undefined}
                            onClick={() => {
                              setTocado(s.id)
                              setAbierto(false)
                            }}
                          >
                            <span className="orden">{i + 1}</span>
                            <strong>{s.juego}</strong>
                            <small>
                              {[sinAnio(juego.juego) === juego.juego && juego.anio, juego.genero].filter(Boolean).join(', ')}
                            </small>
                            <span className="mezcla" aria-hidden="true">
                              {ids.map((id) => (
                                <span
                                  key={id}
                                  className={`luz${colores.get(id)}`}
                                  style={{ flexGrow: s.camino.reduce((t, p) => (p.con === id ? t + p.porcentaje : t), 0) }}
                                />
                              ))}
                            </span>
                          </button>
                        </li>
                      )
                    })}
                  </ol>
                  {columnas ? (
                    <p className="pista">Toca otro para encender su camino.</p>
                  ) : (
                    <div className="paso">
                      <button type="button" onClick={() => mover(-1)} aria-label="Sugerido anterior">
                        ‹
                      </button>
                      <span>
                        {posicion + 1} de {lista.length}
                      </span>
                      <button type="button" onClick={() => mover(1)} aria-label="Sugerido siguiente">
                        ›
                      </button>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>

          {elegido && (
            <div className="razones">
              <h2>
                Cómo se llega a {elegido.juego}
              </h2>
              <ul>
                {ids.map((id) => {
                  const suyos = elegido.camino.filter((p) => p.con === id)
                  if (!suyos.length) return null
                  return (
                    <li key={id} className={`luz${colores.get(id)}`}>
                      <b>{porciento(suyos.reduce((t, p) => t + p.porcentaje, 0))}</b> desde {porId.get(id)!.juego}
                      <span>
                        {suyos.map((p) => `${NOMBRE_TIPO[p.tipo]} ${p.tipo === 'decada' ? 'de ' : ''}${p.valor} ${porciento(p.porcentaje)}`).join(' · ')}
                      </span>
                    </li>
                  )
                })}
              </ul>
              {ids
                .filter((id) => !elegido.camino.some((p) => p.con === id))
                .map((id) => (
                  <p key={id}>Con {porId.get(id)!.juego} no comparte nada.</p>
                ))}
              <p>
                El porcentaje es la parte de cada atributo compartido en el puntaje; lo que pocos juegos tienen pesa
                más.
              </p>
            </div>
          )}
        </section>

        <Medicion />
      </main>
    </>
  )
}
