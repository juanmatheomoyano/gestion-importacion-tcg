import { useEffect, useState } from 'react'
import { api, cuandoVenzaLaSesion, ES_DEMO, sesion } from './api.js'
import { FECHA_DEMO, USUARIO_DEMO } from './demo/api.js'
import Icono from './componentes/Iconos.jsx'
import Login from './pages/Login.jsx'
import Tablero from './pages/Tablero.jsx'
import Productos from './pages/Productos.jsx'
import Lotes from './pages/Lotes.jsx'
import Simulador from './pages/Simulador.jsx'
import StockVentas from './pages/StockVentas.jsx'
import Reportes from './pages/Reportes.jsx'
import Cotizaciones from './pages/Cotizaciones.jsx'
import Configuracion from './pages/Configuracion.jsx'

const GRUPOS = [
  {
    nombre: 'Análisis',
    secciones: {
      tablero: { titulo: 'Tablero', componente: Tablero },
      reportes: { titulo: 'Reportes', componente: Reportes, ayuda: 'Ventas, rentabilidad, costos y stock en un período' },
      simulador: { titulo: 'Simulador', componente: Simulador, ayuda: 'Costo puesto y precio de una compra antes de hacerla' },
    },
  },
  {
    nombre: 'Operación',
    secciones: {
      stock: { titulo: 'Stock y ventas', componente: StockVentas, ayuda: 'Disponible por producto y registro de ventas' },
      lotes: { titulo: 'Lotes y costos', componente: Lotes, ayuda: 'Compras importadas y su costo real' },
      productos: { titulo: 'Productos', componente: Productos, ayuda: 'Catálogo de cartas y producto sellado' },
      cotizaciones: { titulo: 'Dólar', componente: Cotizaciones, ayuda: 'Cotizaciones cargadas a mano o desde la API pública' },
    },
  },
  {
    nombre: 'Cuenta',
    secciones: {
      configuracion: { titulo: 'Configuración', componente: Configuracion, ayuda: 'Comisiones por canal, usuarios y clave' },
    },
  },
]
const SECCIONES = Object.assign({}, ...GRUPOS.map((g) => g.secciones))
const ICONO = { tablero: 'tablero', reportes: 'reportes', simulador: 'simulador', stock: 'stock', lotes: 'lotes', productos: 'productos', cotizaciones: 'cotizaciones', configuracion: 'configuracion' }

export default function App() {
  const [usuario, setUsuario] = useState(() => (ES_DEMO ? USUARIO_DEMO : sesion.leer()?.usuario || null))
  const [seccion, setSeccion] = useState('tablero')

  useEffect(() => {
    cuandoVenzaLaSesion(() => setUsuario(null))
    // Si había una sesión guardada, se confirma que el token siga vigente.
    if (!ES_DEMO && sesion.leer()) api.yo().then(setUsuario).catch(() => setUsuario(null))
  }, [])

  const salir = () => { sesion.cerrar(); setUsuario(null) }

  if (!usuario) return <Login alIngresar={(u) => { setUsuario(u); setSeccion('tablero') }} />

  const actual = SECCIONES[seccion]
  const Actual = actual.componente
  return (
    <div className="app">
      <aside className="lateral">
        <div className="marca">
          <span className="marca-logo" aria-hidden="true">TCG</span>
          <div>
            <strong>Gestión TCG</strong>
            <small>Importación y reventa</small>
          </div>
        </div>
        <nav aria-label="Secciones">
          {GRUPOS.map((g) => (
            <div key={g.nombre} className="grupo-nav">
              <span className="grupo-titulo">{g.nombre}</span>
              {Object.entries(g.secciones).map(([clave, s]) => (
                <button key={clave} className={clave === seccion ? 'activo' : ''} aria-current={clave === seccion ? 'page' : undefined} onClick={() => setSeccion(clave)}>
                  <Icono nombre={ICONO[clave]} />
                  {s.titulo}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="usuario">
          <span className="avatar" aria-hidden="true">{usuario.nombre.slice(0, 1).toUpperCase()}</span>
          <div>
            <span>{usuario.nombre}</span>
            <small>{usuario.rol === 'admin' ? 'Administrador' : 'Vendedor'}</small>
          </div>
          <button onClick={salir} title="Salir" aria-label="Salir"><Icono nombre="salir" /></button>
        </div>
      </aside>
      <main>
        {ES_DEMO && (
          <p className="aviso-demo">
            Demostración con datos de ejemplo generados al {FECHA_DEMO}. No guarda cambios ni se conecta a ningún servidor.
          </p>
        )}
        {seccion !== 'tablero' && (
          <div className="titulo-pagina">
            <div>
              <h1>{actual.titulo}</h1>
              {actual.ayuda && <p>{actual.ayuda}</p>}
            </div>
          </div>
        )}
        <Actual usuario={usuario} irA={setSeccion} key={seccion} />
      </main>
    </div>
  )
}
