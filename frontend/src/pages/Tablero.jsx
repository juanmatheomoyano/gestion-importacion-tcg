import { useEffect, useState } from 'react'
import { api, dolares, pesos, porcentaje } from '../api.js'
import GraficoBarras from '../componentes/GraficoBarras.jsx'

const NOMBRE_MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
const etiquetaMes = (mes) => {
  const [anio, m] = mes.split('-')
  return `${NOMBRE_MES[Number(m) - 1]} ${anio.slice(2)}`
}

export default function Tablero({ irA }) {
  const [resumen, setResumen] = useState(null)
  const [meses, setMeses] = useState([])
  const [reponer, setReponer] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api.resumen(), api.ventasPorMes(), api.stockValorizado({ solo_reponer: true })])
      .then(([r, m, s]) => { setResumen(r); setMeses(m.slice(-6)); setReponer(s) })
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!resumen) return <p>Cargando...</p>

  const cotizacion = resumen.ultima_cotizacion
  return (
    <section>
      <h2>Este mes ({etiquetaMes(resumen.mes)})</h2>
      <div className="indicadores">
        <div><small>Ventas del mes</small><strong>{pesos(resumen.ventas_mes_ars)}</strong><small>{resumen.unidades_mes} unidades</small></div>
        <div><small>Ganancia del mes</small><strong>{pesos(resumen.ganancia_mes_ars)}</strong><small>después de costo y comisiones</small></div>
        <div><small>Stock valorizado</small><strong>{pesos(resumen.stock_valorizado_ars)}</strong><small>{resumen.unidades_en_stock} unidades a costo</small></div>
        <div><small>Recargo de importación</small><strong>{porcentaje(resumen.recargo_importacion)}</strong><small>envío, impuestos y gastos sobre la compra</small></div>
        <div><small>En camino</small><strong>{dolares(resumen.usd_en_camino)}</strong><small>{resumen.lotes_en_camino} lote(s) sin recibir</small></div>
        <div>
          <small>Dólar {cotizacion?.tipo || ''}</small>
          <strong>{cotizacion ? pesos(cotizacion.venta) : 'Sin cargar'}</strong>
          <small>{cotizacion ? `al ${cotizacion.fecha}` : <button onClick={() => irA('cotizaciones')}>Cargar</button>}</small>
        </div>
      </div>

      <div className="tarjeta">
        <h2>Ventas y ganancia de los últimos meses</h2>
        <GraficoBarras
          datos={meses.map((m) => ({ ...m, etiqueta: etiquetaMes(m.mes) }))}
          series={[
            { clave: 'ventas_ars', nombre: 'Ventas', color: '#111111' },
            { clave: 'ganancia_ars', nombre: 'Ganancia', color: '#c9a227' },
          ]}
          formato={pesos}
        />
      </div>

      <div className="tarjeta">
        <h2>Para reponer {resumen.productos_a_reponer > 0 && <span className="insignia">{resumen.productos_a_reponer}</span>}</h2>
        {reponer.length === 0 ? (
          <p className="vacio">Ningún producto está por debajo de su stock mínimo.</p>
        ) : (
          <table>
            <thead><tr><th>Producto</th><th>Disponible</th><th>Mínimo</th></tr></thead>
            <tbody>
              {reponer.map((r) => (
                <tr key={r.producto_id}><td>{r.producto}</td><td><strong>{r.disponible}</strong></td><td>{r.stock_minimo}</td></tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  )
}
