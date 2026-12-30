import medicion from '../../../datos/medicion.json'
import catalogo from '../../../datos/catalogo.json'

const METODOS = ['atajo', 'popularidad', 'pagerank', 'azar'] as const
const NOMBRES = { atajo: 'Atajo', popularidad: 'Lo popular', pagerank: 'PageRank', azar: 'Al azar' }
const ESCENARIOS = [
  ['con_sesgo', 'Gente de gustos populares', 'Aquí Atajo pierde contra recomendar lo popular.'],
  ['sin_sesgo', 'Gente sin ese sesgo', 'Aquí Atajo le gana a lo popular.'],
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
      <p className="respuesta">Depende de a quién: con gustos populares pierde por mucho; sin ellos, gana.</p>
      <div className="tablas">
        {ESCENARIOS.map(([clave, titulo, lectura]) => {
          const metodos = medicion.escenarios[clave].metodos
          return (
            <table key={clave}>
              <caption>
                <strong>{titulo}</strong> {lectura}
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
        Son {p.usuarios} usuarios inventados por un programa (semilla {p.semilla}), cada uno con {p.por_usuario} juegos:
        se esconden {p.ocultos} y se mira si vuelven entre los {p.k} primeros. Entre paréntesis, el intervalo del 95 %.
      </p>
      <ul className="limites">
        <li>Mide si recupera lo sembrado, no si a una persona le va a gustar.</li>
        <li>Se pasó de PageRank a este método mirando estos mismos usuarios: esa ventaja puede estar inflada.</li>
        <li>Atajo no usa ninguna señal de popularidad.</li>
        <li>
          El catálogo tiene {catalogo.juegos.length} juegos sacados de Wikipedia en inglés (CC BY-SA 4.0:{' '}
          <a href="https://en.wikipedia.org/wiki/List_of_video_games_considered_the_best">los considerados mejores</a> y{' '}
          <a href="https://en.wikipedia.org/wiki/List_of_best-selling_video_games">los más vendidos</a>). Sus filas no se
          cotejaron a mano.
        </li>
      </ul>
    </section>
  )
}
