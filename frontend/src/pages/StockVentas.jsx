import { useEffect, useState } from 'react'
import { api, CANALES, hoy, pesos, pesosCompacto, porcentaje } from '../api.js'
import Indicador from '../componentes/Indicador.jsx'

const VENTA_VACIA = { producto_id: '', fecha: hoy(), cantidad: 1, precio_unitario_ars: '', canal: 'web' }

export default function StockVentas({ usuario }) {
  const [stock, setStock] = useState([])
  const [ventas, setVentas] = useState([])
  const [rent, setRent] = useState(null)
  const [venta, setVenta] = useState(VENTA_VACIA)
  const [error, setError] = useState('')
  const [verAnuladas, setVerAnuladas] = useState(false)
  const esAdmin = usuario?.rol === 'admin'

  const cargar = () => {
    api.stock().then(setStock).catch((e) => setError(e.message))
    api.ventas({ incluir_anuladas: verAnuladas }).then(setVentas).catch((e) => setError(e.message))
    api.rentabilidad().then(setRent).catch((e) => setError(e.message))
  }
  useEffect(() => { cargar() }, [verAnuladas])

  const anular = async (v) => {
    setError('')
    if (!window.confirm(`¿Anular la venta ${v.id}? El stock vuelve a estar disponible.`)) return
    try { await api.anularVenta(v.id); cargar() } catch (err) { setError(err.message) }
  }

  const registrar = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.registrarVenta({ ...venta, producto_id: Number(venta.producto_id), cantidad: Number(venta.cantidad) })
      setVenta(VENTA_VACIA)
      cargar()
    } catch (err) { setError(err.message) }
  }

  const nombre = (id) => stock.find((s) => s.producto_id === id)?.producto || id

  return (
    <section>
      {error && <p className="error">{error}</p>}
      {rent && (
        <div className="indicadores">
          <Indicador titulo="Ventas totales" valor={pesosCompacto(rent.ventas_ars)} detalle={pesos(rent.ventas_ars)} />
          <Indicador titulo="Costo de lo vendido" valor={pesosCompacto(rent.costo_vendido_ars)} detalle={`comisiones: ${pesosCompacto(rent.comisiones_ars)}`} />
          <Indicador titulo="Ganancia neta" valor={pesosCompacto(rent.ganancia_ars)} detalle={pesos(rent.ganancia_ars)} />
          <Indicador titulo="Margen sobre ventas" valor={porcentaje(rent.margen_sobre_ventas)} detalle="después de costo y comisiones" />
        </div>
      )}

      <h2>Stock (solo lotes recibidos)</h2>
      <table>
        <thead><tr><th>Producto</th><th>Ingresado</th><th>Vendido</th><th>Disponible</th><th>Costo promedio</th></tr></thead>
        <tbody>
          {stock.map((s) => (
            <tr key={s.producto_id} className={s.stock_minimo > 0 && s.disponible <= s.stock_minimo ? 'alerta' : ''}>
              <td>{s.producto}</td><td>{s.ingresado}</td><td>{s.vendido}</td><td><strong>{s.disponible}</strong></td><td>{pesos(s.costo_promedio_ars)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <form onSubmit={registrar} className="tarjeta">
        <h2>Registrar venta</h2>
        <div className="grilla">
          <label>Producto
            <select required value={venta.producto_id} onChange={(e) => setVenta({ ...venta, producto_id: e.target.value })}>
              <option value="">Elegir</option>
              {stock.filter((s) => s.disponible > 0).map((s) => (
                <option key={s.producto_id} value={s.producto_id}>{s.producto} ({s.disponible} disp.)</option>
              ))}
            </select>
          </label>
          <label>Fecha<input type="date" required value={venta.fecha} onChange={(e) => setVenta({ ...venta, fecha: e.target.value })} /></label>
          <label>Cantidad<input type="number" min="1" required value={venta.cantidad} onChange={(e) => setVenta({ ...venta, cantidad: e.target.value })} /></label>
          <label>Precio unitario (ARS)<input type="number" step="0.01" min="0" required value={venta.precio_unitario_ars} onChange={(e) => setVenta({ ...venta, precio_unitario_ars: e.target.value })} /></label>
          <label>Canal
            <select value={venta.canal} onChange={(e) => setVenta({ ...venta, canal: e.target.value })}>
              {Object.entries(CANALES).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
            </select>
          </label>
        </div>
        <button type="submit">Registrar</button>
      </form>

      <h2>Ventas</h2>
      <label className="en-linea"><input type="checkbox" checked={verAnuladas} onChange={(e) => setVerAnuladas(e.target.checked)} /> Mostrar anuladas</label>
      <table>
        <thead><tr><th>Fecha</th><th>Producto</th><th>Cant.</th><th>Precio unitario</th><th>Total</th><th>Comisión</th><th>Canal</th><th /></tr></thead>
        <tbody>
          {ventas.map((v) => (
            <tr key={v.id} className={v.anulada ? 'anulada' : ''}>
              <td>{v.fecha}</td><td>{nombre(v.producto_id)}</td><td>{v.cantidad}</td><td>{pesos(v.precio_unitario_ars)}</td>
              <td>{pesos(v.total_ars)}</td><td>{pesos(v.comision_ars)}</td><td>{CANALES[v.canal]}</td>
              <td className="acciones">{v.anulada ? 'Anulada' : esAdmin && <button onClick={() => anular(v)}>Anular</button>}</td>
            </tr>
          ))}
          {ventas.length === 0 && <tr><td colSpan="8" className="vacio">Todavía no hay ventas.</td></tr>}
        </tbody>
      </table>
    </section>
  )
}
