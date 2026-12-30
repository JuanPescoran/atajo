import medicion from '../../../datos/medicion.json'
import { miles, veredicto } from './camino'

const NOMBRES = {
  azar: 'Al azar',
  popular_resenas: 'Los más reseñados',
  popular_jugadores: 'Los más jugados por esa gente',
  parecido: 'Solo parecido',
  colaborativo: '«Quien jugó esto también jugó…»',
  mezcla: 'Atajo',
  mezcla_jugadores: 'Atajo, si supiera qué juega esa gente',
}
type Metodo = keyof typeof NOMBRES
const ORDEN: Metodo[] = ['mezcla', 'popular_resenas', 'parecido', 'azar', 'popular_jugadores', 'colaborativo', 'mezcla_jugadores']
const CON_HISTORIAL = new Set<Metodo>(['popular_jugadores', 'colaborativo', 'mezcla_jugadores'])

interface Rango {
  media: number
  bajo: number
  alto: number
}
const contra = (metodo: Metodo) => medicion.diferencias_ndcg.find((d) => d.de === 'mezcla' && d.contra === metodo)!
const signo = (x: number) => (x > 0 ? '+' : '') + x.toFixed(3)

const cifra = (c: Rango) => (
  <>
    <b>{c.media.toFixed(3)}</b>{' '}
    <small>
      ({c.bajo.toFixed(3)} a {c.alto.toFixed(3)})
    </small>
  </>
)

const frase = (metodo: Metodo) => {
  const d = contra(metodo)
  return `${veredicto(d)} esa lista: ${signo(d.media)} de NDCG (${signo(d.bajo)} a ${signo(d.alto)})`
}

export function Medicion({ juegos }: { juegos: number }) {
  const p = medicion.parametros
  const { mezcla, popular_resenas: resenados } = medicion.metodos
  return (
    <section id="medicion" className="medicion" aria-labelledby="pregunta">
      <h2 id="pregunta">¿Le gana a recomendar lo popular?</h2>
      <ul className="respuesta">
        <li>
          <b>Contra los más reseñados:</b> {frase('popular_resenas')}, y reparte sus sugerencias entre{' '}
          {miles(mezcla.distintos)} juegos en vez de {resenados.distintos}.
        </li>
        <li>
          <b>Contra los más jugados por esa misma gente:</b> {frase('popular_jugadores')}. Atajo no tiene ese dato: nadie le
          cuenta qué juegan los demás.
        </li>
      </ul>
      <table>
        <thead>
          <tr>
            <th scope="col">Método</th>
            <th scope="col">NDCG@10</th>
            <th scope="col">Recall@10</th>
            <th scope="col">Juegos distintos</th>
          </tr>
        </thead>
        <tbody>
          {ORDEN.map((m) => {
            const fila = medicion.metodos[m]
            return (
              <tr key={m} className={m}>
                <th scope="row">
                  {NOMBRES[m]}
                  {CON_HISTORIAL.has(m) && <small>necesita el historial de otros</small>}
                </th>
                <td>
                  {cifra(fila.ndcg)}
                  <span className="barra-cifra" aria-hidden="true">
                    <span style={{ width: `${fila.ndcg.media * 250}%` }} />
                  </span>
                </td>
                <td>{cifra(fila.recall)}</td>
                <td>{miles(fila.distintos)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p>
        Se midió con {miles(medicion.personas.medidas)} personas reales de Steam que jugaron al menos {p.minimo} juegos una hora
        o más. A cada una se le toman {p.dados} juegos al azar y se mira si los demás aparecen entre los {p.k} sugeridos.
        NDCG premia que aparezcan arriba; Recall cuenta cuántos aparecen. Entre paréntesis, el intervalo del 95 %.
      </p>
      <ul className="limites">
        <li>Mide si recupera lo que ya jugaban, no si una sugerencia nueva les va a gustar.</li>
        <li>Las partidas son de hace más de diez años; las reseñas, de hoy. No hay consolas ni otras tiendas.</li>
        <li>
          El punto marcado en el control no se eligió a ojo: es el más variado que no pierde contra los más reseñados, con una
          regla escrita antes de medir.
        </li>
        <li>
          El catálogo trae los {miles(juegos)} juegos con más reseñas de{' '}
          <a href="https://huggingface.co/datasets/FronkonGames/steam-games-dataset">Steam Games Dataset</a> (licencia MIT), sin
          los de contenido para adultos ni los programas.
        </li>
      </ul>
    </section>
  )
}
