import { useEffect, useState } from 'react'
import { api, cuandoVenzaLaSesion, sesion } from './api.js'
import Login from './pages/Login.jsx'
import Tablero from './pages/Tablero.jsx'
import Productos from './pages/Productos.jsx'
import Lotes from './pages/Lotes.jsx'
import Simulador from './pages/Simulador.jsx'
import StockVentas from './pages/StockVentas.jsx'
import Reportes from './pages/Reportes.jsx'
import Cotizaciones from './pages/Cotizaciones.jsx'
import Configuracion from './pages/Configuracion.jsx'

const SECCIONES = {
  tablero: { titulo: 'Tablero', componente: Tablero },
  productos: { titulo: 'Productos', componente: Productos },
  simulador: { titulo: 'Simulador', componente: Simulador },
  lotes: { titulo: 'Lotes y costos', componente: Lotes },
  stock: { titulo: 'Stock y ventas', componente: StockVentas },
  reportes: { titulo: 'Reportes', componente: Reportes },
  cotizaciones: { titulo: 'Dólar', componente: Cotizaciones },
  configuracion: { titulo: 'Configuración', componente: Configuracion },
}

export default function App() {
  const [usuario, setUsuario] = useState(() => sesion.leer()?.usuario || null)
  const [seccion, setSeccion] = useState('tablero')

  useEffect(() => {
    cuandoVenzaLaSesion(() => setUsuario(null))
    // Si había una sesión guardada, se confirma que el token siga vigente.
    if (sesion.leer()) api.yo().then(setUsuario).catch(() => setUsuario(null))
  }, [])

  const salir = () => { sesion.cerrar(); setUsuario(null) }

  if (!usuario) return <Login alIngresar={(u) => { setUsuario(u); setSeccion('tablero') }} />

  const Actual = SECCIONES[seccion].componente
  return (
    <div className="app">
      <header>
        <h1>Gestión de importación TCG</h1>
        <nav>
          {Object.entries(SECCIONES).map(([clave, s]) => (
            <button key={clave} className={clave === seccion ? 'activo' : ''} onClick={() => setSeccion(clave)}>
              {s.titulo}
            </button>
          ))}
        </nav>
        <div className="usuario">
          <span>{usuario.nombre} ({usuario.rol})</span>
          <button onClick={salir}>Salir</button>
        </div>
      </header>
      <main>
        <Actual usuario={usuario} irA={setSeccion} key={seccion} />
      </main>
    </div>
  )
}
