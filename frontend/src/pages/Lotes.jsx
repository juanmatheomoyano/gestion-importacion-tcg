import { useEffect, useState } from 'react'
import { api, CANALES, dolares, hoy, pesos } from '../api.js'

const LOTE_VACIO = {
  proveedor: '', fecha_compra: hoy(), tipo_cambio: '', costo_envio_usd: '0',
  impuestos_ars: '0', otros_gastos_ars: '0',
}
const ITEM_VACIO = { producto_id: '', cantidad: 1, precio_unitario_usd: '' }
const ESTADOS = { pedido: 'Pedido', en_transito: 'En tránsito', recibido: 'Recibido' }

export default function Lotes({ usuario }) {
  const [productos, setProductos] = useState([])
  const [lotes, setLotes] = useState([])
  const [lote, setLote] = useState(LOTE_VACIO)
  const [items, setItems] = useState([{ ...ITEM_VACIO }])
  const [seleccionado, setSeleccionado] = useState(null)
  const [margen, setMargen] = useState('0.40')
  const [comision, setComision] = useState('0')
  const [canal, setCanal] = useState('')
  const [costos, setCostos] = useState(null)
  const [cotizacion, setCotizacion] = useState(null)
  const [error, setError] = useState('')
  const esAdmin = usuario?.rol === 'admin'

  const cargar = () => {
    api.productos().then(setProductos).catch((e) => setError(e.message))
    api.lotes().then(setLotes).catch((e) => setError(e.message))
  }
  useEffect(() => {
    cargar()
    // La última cotización cargada sirve de referencia para el tipo de cambio del lote.
    api.cotizaciones().then((lista) => setCotizacion(lista[0] || null)).catch(() => {})
  }, [])

  useEffect(() => {
    if (!seleccionado) return
    // Con un canal elegido se usa la comisión configurada; si no, la que se escribe a mano.
    const comisionManual = canal ? null : comision || 0
    api.costos(seleccionado, margen || 0, comisionManual, canal || null)
      .then(setCostos)
      .catch((e) => setError(e.message))
  }, [seleccionado, margen, comision, canal])

  const cambiarItem = (i, campo, valor) =>
    setItems(items.map((it, j) => (j === i ? { ...it, [campo]: valor } : it)))

  const crear = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const nuevo = await api.crearLote({
        ...lote,
        items: items.map((it) => ({ ...it, producto_id: Number(it.producto_id), cantidad: Number(it.cantidad) })),
      })
      setLote(LOTE_VACIO)
      setItems([{ ...ITEM_VACIO }])
      cargar()
      setSeleccionado(nuevo.id)
    } catch (err) { setError(err.message) }
  }

  const cambiarEstado = async (id, estado) => {
    setError('')
    if (estado === 'recibido' && !window.confirm('Al marcarlo como recibido, el stock pasa a estar disponible y el lote ya no se puede modificar. ¿Seguir?')) return
    try { await api.cambiarEstado(id, estado); cargar() } catch (err) { setError(err.message) }
  }

  const borrar = async (id) => {
    setError('')
    if (!window.confirm(`¿Borrar el lote ${id}? Esta acción no se puede deshacer.`)) return
    try {
      await api.borrarLote(id)
      if (seleccionado === id) { setSeleccionado(null); setCostos(null) }
      cargar()
    } catch (err) { setError(err.message) }
  }

  const usarCotizacion = () => setLote({ ...lote, tipo_cambio: String(Number(cotizacion.venta)) })

  return (
    <section>
      {error && <p className="error">{error}</p>}
      <form onSubmit={crear} className="tarjeta">
        <h2>Nuevo lote de importación</h2>
        <div className="grilla">
          <label>Proveedor<input required value={lote.proveedor} onChange={(e) => setLote({ ...lote, proveedor: e.target.value })} /></label>
          <label>Fecha de compra<input type="date" required value={lote.fecha_compra} onChange={(e) => setLote({ ...lote, fecha_compra: e.target.value })} /></label>
          <label>Tipo de cambio (ARS por USD)<input type="number" step="0.01" min="0.01" required value={lote.tipo_cambio} onChange={(e) => setLote({ ...lote, tipo_cambio: e.target.value })} />
            {cotizacion && (
              <small>
                Último dólar {cotizacion.tipo}: {pesos(cotizacion.venta)} ({cotizacion.fecha}){' '}
                <button type="button" onClick={usarCotizacion}>Usar</button>
              </small>
            )}
          </label>
          <label>Envío (USD)<input type="number" step="0.01" min="0" value={lote.costo_envio_usd} onChange={(e) => setLote({ ...lote, costo_envio_usd: e.target.value })} /></label>
          <label>Impuestos (ARS)<input type="number" step="0.01" min="0" value={lote.impuestos_ars} onChange={(e) => setLote({ ...lote, impuestos_ars: e.target.value })} /></label>
          <label>Otros gastos (ARS)<input type="number" step="0.01" min="0" value={lote.otros_gastos_ars} onChange={(e) => setLote({ ...lote, otros_gastos_ars: e.target.value })} /></label>
        </div>
        <h3>Productos del lote</h3>
        {items.map((it, i) => (
          <div className="fila-item" key={i}>
            <select required value={it.producto_id} onChange={(e) => cambiarItem(i, 'producto_id', e.target.value)}>
              <option value="">Elegir producto</option>
              {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
            </select>
            <input type="number" min="1" required value={it.cantidad} onChange={(e) => cambiarItem(i, 'cantidad', e.target.value)} placeholder="Cantidad" />
            <input type="number" step="0.01" min="0" required value={it.precio_unitario_usd} onChange={(e) => cambiarItem(i, 'precio_unitario_usd', e.target.value)} placeholder="Precio unitario USD" />
            {items.length > 1 && <button type="button" onClick={() => setItems(items.filter((_, j) => j !== i))}>Quitar</button>}
          </div>
        ))}
        <button type="button" onClick={() => setItems([...items, { ...ITEM_VACIO }])}>Agregar producto</button>
        <button type="submit">Guardar lote</button>
      </form>

      <h2>Lotes</h2>
      <table>
        <thead><tr><th>ID</th><th>Proveedor</th><th>Fecha</th><th>Tipo de cambio</th><th>Estado</th><th></th></tr></thead>
        <tbody>
          {lotes.map((l) => (
            <tr key={l.id} className={l.id === seleccionado ? 'seleccionado' : ''}>
              <td>{l.id}</td><td>{l.proveedor}</td><td>{l.fecha_compra}</td><td>{pesos(l.tipo_cambio)}</td>
              <td>
                <select value={l.estado} disabled={l.estado === 'recibido'} onChange={(e) => cambiarEstado(l.id, e.target.value)}>
                  {Object.entries(ESTADOS).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
                </select>
              </td>
              <td className="acciones">
                <button onClick={() => setSeleccionado(l.id)}>Ver costos</button>
                {esAdmin && l.estado !== 'recibido' && <button onClick={() => borrar(l.id)}>Borrar</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {costos && (
        <div className="tarjeta">
          <h2>Costo real del lote {costos.lote_id}</h2>
          <div className="grilla">
            <label>Margen buscado (0.40 = 40 %)<input type="number" step="0.01" min="0" value={margen} onChange={(e) => setMargen(e.target.value)} /></label>
            <label>Canal de venta
              <select value={canal} onChange={(e) => setCanal(e.target.value)}>
                <option value="">Comisión a mano</option>
                {Object.entries(CANALES).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
              </select>
            </label>
            {canal
              ? <label>Comisión configurada<input disabled value={`${(Number(costos.comision_canal) * 100).toFixed(1)} %`} /></label>
              : <label>Comisión del canal (0.12 = 12 %)<input type="number" step="0.01" min="0" max="0.99" value={comision} onChange={(e) => setComision(e.target.value)} /></label>}
          </div>
          <table>
            <thead><tr><th>Producto</th><th>Cant.</th><th>Compra USD</th><th>Envío USD</th><th>Gastos ARS</th><th>Costo unitario</th><th>Precio sugerido</th></tr></thead>
            <tbody>
              {costos.items.map((c) => (
                <tr key={c.producto_id}>
                  <td>{c.producto}</td><td>{c.cantidad}</td><td>{dolares(c.valor_compra_usd)}</td>
                  <td>{dolares(c.envio_prorrateado_usd)}</td><td>{pesos(c.gastos_prorrateados_ars)}</td>
                  <td>{pesos(c.costo_unitario_ars)}</td><td><strong>{pesos(c.precio_sugerido_ars)}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>Costo total del lote: <strong>{pesos(costos.costo_total_ars)}</strong></p>
        </div>
      )}
    </section>
  )
}
