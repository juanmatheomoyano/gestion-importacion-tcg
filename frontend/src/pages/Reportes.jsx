import { useEffect, useState } from 'react'
import { api, CANALES, ESTADOS_LOTE, pesos, porcentaje } from '../api.js'

export default function Reportes() {
  const [filtro, setFiltro] = useState({ desde: '', hasta: '' })
  const [meses, setMeses] = useState([])
  const [productos, setProductos] = useState([])
  const [stock, setStock] = useState([])
  const [canales, setCanales] = useState([])
  const [lotes, setLotes] = useState([])
  const [error, setError] = useState('')

  const cargar = (f = filtro) => {
    setError('')
    Promise.all([
      api.ventasPorMes(f), api.rentabilidadPorProducto(f), api.stockValorizado(),
      api.rentabilidadPorCanal(f), api.costosPorLote(),
    ])
      .then(([m, p, s, c, l]) => { setMeses(m); setProductos(p); setStock(s); setCanales(c); setLotes(l) })
      .catch((e) => setError(e.message))
  }
  useEffect(() => { cargar() }, [])

  const aplicar = (e) => { e.preventDefault(); cargar() }
  const exportar = () => api.descargarVentasCsv(filtro).catch((e) => setError(e.message))
  const totalStock = stock.reduce((t, s) => t + Number(s.valor_ars), 0)

  return (
    <section>
      {error && <p className="error">{error}</p>}
      <form onSubmit={aplicar} className="tarjeta filtros">
        <label>Desde<input type="date" value={filtro.desde} onChange={(e) => setFiltro({ ...filtro, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={filtro.hasta} onChange={(e) => setFiltro({ ...filtro, hasta: e.target.value })} /></label>
        <button type="submit">Aplicar</button>
        <button type="button" onClick={exportar}>Exportar ventas a CSV</button>
      </form>

      <h2>Ventas por mes</h2>
      <table>
        <thead><tr><th>Mes</th><th>Unidades</th><th>Ventas</th><th>Comisiones</th><th>Costo</th><th>Ganancia</th></tr></thead>
        <tbody>
          {meses.map((m) => (
            <tr key={m.mes}>
              <td>{m.mes}</td><td>{m.unidades}</td><td>{pesos(m.ventas_ars)}</td><td>{pesos(m.comisiones_ars)}</td>
              <td>{pesos(m.costo_ars)}</td><td><strong>{pesos(m.ganancia_ars)}</strong></td>
            </tr>
          ))}
          {meses.length === 0 && <tr><td colSpan="6" className="vacio">Sin ventas en el período.</td></tr>}
        </tbody>
      </table>

      <h2>Rentabilidad por producto</h2>
      <table>
        <thead><tr><th>Producto</th><th>Unidades</th><th>Ventas</th><th>Ganancia</th><th>Margen</th></tr></thead>
        <tbody>
          {productos.map((p) => (
            <tr key={p.producto_id}>
              <td>{p.producto}</td><td>{p.unidades}</td><td>{pesos(p.ventas_ars)}</td>
              <td className={Number(p.ganancia_ars) < 0 ? 'negativo' : ''}><strong>{pesos(p.ganancia_ars)}</strong></td>
              <td>{porcentaje(p.margen_sobre_ventas)}</td>
            </tr>
          ))}
          {productos.length === 0 && <tr><td colSpan="5" className="vacio">Sin ventas en el período.</td></tr>}
        </tbody>
      </table>

      <h2>Rentabilidad por canal</h2>
      <table>
        <thead><tr><th>Canal</th><th>Ventas</th><th>Ingresos</th><th>Comisiones</th><th>Ganancia</th><th>Margen</th></tr></thead>
        <tbody>
          {canales.map((c) => (
            <tr key={c.canal}>
              <td>{CANALES[c.canal]}</td><td>{c.ventas}</td><td>{pesos(c.ventas_ars)}</td><td>{pesos(c.comisiones_ars)}</td>
              <td className={Number(c.ganancia_ars) < 0 ? 'negativo' : ''}><strong>{pesos(c.ganancia_ars)}</strong></td>
              <td>{porcentaje(c.margen_sobre_ventas)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Costo puesto por lote</h2>
      <table>
        <thead><tr><th>Lote</th><th>Proveedor</th><th>Estado</th><th>Unidades</th><th>Compra</th><th>Envío</th><th>Impuestos</th><th>Total</th><th>Recargo</th></tr></thead>
        <tbody>
          {lotes.map((l) => (
            <tr key={l.lote_id}>
              <td>{l.lote_id}</td><td>{l.proveedor}</td><td>{ESTADOS_LOTE[l.estado]}</td><td>{l.desglose.unidades}</td>
              <td>{pesos(l.desglose.compra_ars)}</td><td>{pesos(l.desglose.envio_ars)}</td><td>{pesos(l.desglose.impuestos_ars)}</td>
              <td><strong>{pesos(l.desglose.total_ars)}</strong></td><td>{porcentaje(l.desglose.recargo_importacion)}</td>
            </tr>
          ))}
          {lotes.length === 0 && <tr><td colSpan="9" className="vacio">Todavía no hay lotes.</td></tr>}
        </tbody>
      </table>

      <h2>Stock valorizado a costo: {pesos(totalStock)}</h2>
      <table>
        <thead><tr><th>Producto</th><th>Disponible</th><th>Costo promedio</th><th>Valor</th><th>Mínimo</th></tr></thead>
        <tbody>
          {stock.map((s) => (
            <tr key={s.producto_id} className={s.reponer ? 'alerta' : ''}>
              <td>{s.producto}</td><td>{s.disponible}</td><td>{pesos(s.costo_promedio_ars)}</td>
              <td>{pesos(s.valor_ars)}</td><td>{s.stock_minimo || '-'}{s.reponer && ' (reponer)'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
