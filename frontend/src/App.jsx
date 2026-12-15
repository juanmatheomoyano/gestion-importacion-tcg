import { useState } from 'react'
import Productos from './pages/Productos.jsx'
import Lotes from './pages/Lotes.jsx'
import StockVentas from './pages/StockVentas.jsx'

const SECCIONES = {
  productos: { titulo: 'Productos', componente: Productos },
  lotes: { titulo: 'Lotes y costos', componente: Lotes },
  stock: { titulo: 'Stock, ventas y rentabilidad', componente: StockVentas },
}

export default function App() {
  const [seccion, setSeccion] = useState('productos')
  const Actual = SECCIONES[seccion].componente
  return (
    <div className="app">
      <header>
        <h1>Gestión de importación TCG</h1>
        <nav>
          {Object.entries(SECCIONES).map(([clave, s]) => (
            <button
              key={clave}
              className={clave === seccion ? 'activo' : ''}
              onClick={() => setSeccion(clave)}
            >
              {s.titulo}
            </button>
          ))}
        </nav>
      </header>
      <main>
        <Actual />
      </main>
    </div>
  )
}
