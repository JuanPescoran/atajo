import '@fontsource-variable/sora/wght.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './estilo.css'

const raiz = createRoot(document.getElementById('raiz')!)

function mostrar(mensaje: string, esError = false) {
  raiz.render(
    <p className="aparte" role={esError ? 'alert' : 'status'}>
      {mensaje}
    </p>,
  )
}

mostrar('Encendiendo el cielo de juegos…')
import('./App')
  .then(({ App }) =>
    raiz.render(
      <StrictMode>
        <App />
      </StrictMode>,
    ),
  )
  .catch(() => mostrar('No se pudo cargar el catálogo. Recarga la página para intentar otra vez.', true))
