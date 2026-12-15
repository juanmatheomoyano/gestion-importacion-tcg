import { useEffect, useState } from 'react'
import { api, pesos } from '../api.js'

const hoy = () => new Date().toISOString().slice(0, 10)
const VENTA_VACIA = { producto_id: '', fecha: hoy(), cantidad: 1, precio_unitario_ars: '', canal: 'web' }

export default function StockVentas() {
  const [stock, setStock] = useState([])
  const [ventas, setVentas] = useState([])
  const [rent, setRent] = useState(null)
  const [venta, setVenta] = useState(VENTA_VACIA)
  const [error, setError] = useState('')

  const cargar = () => {
    api.stock().then(setStock).catch((e) => setError(e.message))
    api.ventas().then(setVentas).catch((e) => setError(e.message))
    api.rentabilidad().then(setRent).catch((e) => setError(e.message))
  }
  useEffect(() => { cargar() }, [])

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
          <div><small>Ventas</small><strong>{pesos(rent.ventas_ars)}</strong></div>
          <div><small>Costo de lo vendido</small><strong>{pesos(rent.costo_vendido_ars)}</strong></div>
          <div><small>Ganancia</small><strong>{pesos(rent.ganancia_ars)}</strong></div>
          <div><small>Margen sobre ventas</small><strong>{(Number(rent.margen_sobre_ventas) * 100).toFixed(1)} %</strong></div>
        </div>
      )}

      <h2>Stock (solo lotes recibidos)</h2>
      <table>
        <thead><tr><th>Producto</th><th>Ingresado</th><th>Vendido</th><th>Disponible</th><th>Costo promedio</th></tr></thead>
        <tbody>
          {stock.map((s) => (
            <tr key={s.producto_id}>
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
              <option value="web">Web</option>
              <option value="marketplace">Marketplace</option>
              <option value="presencial">Presencial</option>
            </select>
          </label>
        </div>
        <button type="submit">Registrar</button>
      </form>

      <h2>Ventas</h2>
      <table>
        <thead><tr><th>Fecha</th><th>Producto</th><th>Cantidad</th><th>Precio unitario</th><th>Canal</th></tr></thead>
        <tbody>
          {ventas.map((v) => (
            <tr key={v.id}><td>{v.fecha}</td><td>{nombre(v.producto_id)}</td><td>{v.cantidad}</td><td>{pesos(v.precio_unitario_ars)}</td><td>{v.canal}</td></tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
