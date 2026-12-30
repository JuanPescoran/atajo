import medicion from '../../../datos/medicion.json'
import catalogo from '../../../datos/catalogo.json'
import { frase } from './camino'

const METODOS = ['atajo', 'popularidad', 'pagerank', 'azar'] as const
const NOMBRES = { atajo: 'Atajo', popularidad: 'Lo popular', pagerank: 'PageRank', azar: 'Al azar' }
const ESCENARIOS = [
  ['con_sesgo', 'Gente de gustos populares'],
  ['sin_sesgo', 'Gente sin ese sesgo'],
  ['con_sesgo_sin_contexto', 'Gustos populares, sin plataforma ni década'],
  ['sin_sesgo_sin_contexto', 'Sin ese sesgo, sin plataforma ni década'],
] as const

const cifra = (c: { media: number; bajo: number; alto: number }) => (
  <>
    <b>{c.media.toFixed(3)}</b>{' '}
    <small>
      ({c.bajo.toFixed(3)} a {c.alto.toFixed(3)})
    </small>
  </>
)

export function Medicion() {
  const p = medicion.parametros
  return (
    <section id="medicion" className="medicion" aria-labelledby="pregunta">
      <h2 id="pregunta">¿Le gana a recomendar lo popular?</h2>
      <ul className="respuesta">
        {ESCENARIOS.map(([clave, titulo]) => (
          <li key={clave}>
            <b>{titulo}:</b> contra lo popular, Atajo{' '}
            {frase(medicion.escenarios[clave].victorias.atajo.popularidad, p.semillas.length)}.
          </li>
        ))}
      </ul>
      <div className="tablas">
        {ESCENARIOS.map(([clave, titulo]) => {
          const metodos = medicion.escenarios[clave].metodos
          return (
            <table key={clave}>
              <caption>
                <strong>{titulo}</strong>
              </caption>
              <thead>
                <tr>
                  <th scope="col">Método</th>
                  <th scope="col">Recall@10</th>
                  <th scope="col">NDCG@10</th>
                </tr>
              </thead>
              <tbody>
                {METODOS.map((m) => (
                  <tr key={m} className={m}>
                    <th scope="row">{NOMBRES[m]}</th>
                    <td>
                      {cifra(metodos[m].recall)}
                      <span className="barra-cifra" aria-hidden="true">
                        <span style={{ width: `${metodos[m].recall.media * 200}%` }} />
                      </span>
                    </td>
                    <td>{cifra(metodos[m].ndcg)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        })}
      </div>
      <p>
        Se repite con {p.semillas.length} semillas ({p.semillas[0]} a {p.semillas.at(-1)}). En cada una, un programa
        inventa {p.usuarios} usuarios con {p.por_usuario} juegos, esconde {p.ocultos} y mira si vuelven entre los {p.k}{' '}
        primeros. Cada cifra es la media y, entre paréntesis, la peor y la mejor semilla. Las frases de arriba cuentan en
        cuántas semillas gana con Recall@10 y NDCG@10.
      </p>
      <ul className="limites">
        <li>Mide si recupera lo sembrado, no si a una persona le va a gustar.</li>
        <li>Se pasó de PageRank a este método mirando los usuarios de la semilla {p.semillas[0]}.</li>
        <li>Atajo no usa ninguna señal de popularidad.</li>
        <li>
          El catálogo tiene {catalogo.juegos.length} juegos sacados de Wikipedia en inglés (CC BY-SA 4.0:{' '}
          <a href="https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best">los considerados mejores</a> y{' '}
          <a href="https://en.wikipedia.org/wiki/List_of_best-selling_video_games">los más vendidos</a>). Un revisor cotejó 30 filas al azar y
          las 30 coincidían en los datos tomados de las páginas; el resto no se cotejó.
        </li>
      </ul>
    </section>
  )
}
