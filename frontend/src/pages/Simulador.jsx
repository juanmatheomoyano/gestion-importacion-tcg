import { useEffect, useState } from 'react'
import { api, CANALES, pesos, porcentaje } from '../api.js'
import Desglose from '../componentes/Desglose.jsx'

const ITEM_VACIO = { descripcion: '', cantidad: 1, precio_unitario_usd: '' }
const PEDIDO_INICIAL = {
  costo_envio_usd: '0',
  impuestos_pct: '0',
  impuestos_ars: '0',
  otros_gastos_ars: '0',
  tipo_cambio: '',
  tipo_cotizacion: 'tarjeta',
  margen: '0.40',
  canal: '',
}
const TIPOS = { tarjeta: 'Tarjeta', oficial: 'Oficial', blue: 'Blue', cripto: 'Cripto', mayorista: 'Mayorista' }

// Pasa los valores del formulario (texto) al formato de la API.
export function armarPedido(pedido, items) {
  const datos = {
    items: items.map((it) => ({
      descripcion: it.descripcion.trim(),
      cantidad: Number(it.cantidad),
      precio_unitario_usd: it.precio_unitario_usd || '0',
    })),
    costo_envio_usd: pedido.costo_envio_usd || '0',
    impuestos_pct: pedido.impuestos_pct || '0',
    impuestos_ars: pedido.impuestos_ars || '0',
    otros_gastos_ars: pedido.otros_gastos_ars || '0',
    tipo_cotizacion: pedido.tipo_cotizacion,
    margen: pedido.margen || '0',
  }
  if (pedido.tipo_cambio) datos.tipo_cambio = pedido.tipo_cambio
  if (pedido.canal) datos.canal = pedido.canal
  return datos
}

export default function Simulador() {
  const [pedido, setPedido] = useState(PEDIDO_INICIAL)
  const [items, setItems] = useState([{ ...ITEM_VACIO }])
  const [resultado, setResultado] = useState(null)
  const [canales, setCanales] = useState([])
  const [error, setError] = useState('')

  useEffect(() => { api.canales().then(setCanales).catch(() => {}) }, [])

  const campo = (nombre) => ({
    value: pedido[nombre],
    onChange: (e) => setPedido({ ...pedido, [nombre]: e.target.value }),
  })
  const cambiarItem = (i, nombre, valor) =>
    setItems(items.map((it, j) => (j === i ? { ...it, [nombre]: valor } : it)))

  const simular = async (e) => {
    e.preventDefault()
    setError('')
    try {
      setResultado(await api.simular(armarPedido(pedido, items)))
    } catch (err) {
      setResultado(null)
      setError(err.message)
    }
  }

  const canalElegido = canales.find((c) => c.canal === pedido.canal)

  return (
    <section>
      <form onSubmit={simular} className="tarjeta">
        <h2>Simulador de compra</h2>
        <p className="ayuda">
          Calcula cuánto cuesta un pedido puesto en Argentina y a cuánto conviene venderlo, antes de comprarlo.
          No guarda nada: para registrar la compra, cargá el lote.
        </p>
        <h3>Qué vas a comprar</h3>
        {items.map((it, i) => (
          <div className="fila-item" key={i}>
            <input required placeholder="Producto (por ejemplo, caja de 30 sobres)" aria-label={`Producto ${i + 1}`}
              value={it.descripcion} onChange={(e) => cambiarItem(i, 'descripcion', e.target.value)} />
            <input type="number" min="1" required aria-label={`Cantidad ${i + 1}`} placeholder="Cantidad"
              value={it.cantidad} onChange={(e) => cambiarItem(i, 'cantidad', e.target.value)} />
            <input type="number" step="0.01" min="0" required aria-label={`Precio USD ${i + 1}`} placeholder="Precio unitario USD"
              value={it.precio_unitario_usd} onChange={(e) => cambiarItem(i, 'precio_unitario_usd', e.target.value)} />
            {items.length > 1 && <button type="button" onClick={() => setItems(items.filter((_, j) => j !== i))}>Quitar</button>}
          </div>
        ))}
        <button type="button" onClick={() => setItems([...items, { ...ITEM_VACIO }])}>Agregar producto</button>

        <h3>Gastos de traerlo</h3>
        <div className="grilla">
          <label>Envío total (USD)<input type="number" step="0.01" min="0" {...campo('costo_envio_usd')} /></label>
          <label>Impuestos como % de compra + envío (0.5 = 50 %)<input type="number" step="0.01" min="0" max="5" {...campo('impuestos_pct')} /></label>
          <label>Impuestos conocidos (ARS)<input type="number" step="0.01" min="0" {...campo('impuestos_ars')} /></label>
          <label>Otros gastos (ARS)<input type="number" step="0.01" min="0" {...campo('otros_gastos_ars')} /></label>
          <label>Tipo de cambio (vacío = última cotización)<input type="number" step="0.01" min="0" {...campo('tipo_cambio')} /></label>
          <label>Cotización a usar
            <select {...campo('tipo_cotizacion')} disabled={Boolean(pedido.tipo_cambio)}>
              {Object.entries(TIPOS).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
            </select>
          </label>
        </div>

        <h3>Cómo lo vas a vender</h3>
        <div className="grilla">
          <label>Margen buscado (0.40 = 40 %)<input type="number" step="0.01" min="0" {...campo('margen')} /></label>
          <label>Canal
            <select {...campo('canal')}>
              <option value="">Sin comisión</option>
              {Object.entries(CANALES).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
            </select>
            {canalElegido && (
              <small>Comisión {porcentaje(canalElegido.comision)} más {pesos(canalElegido.costo_fijo_ars)} por venta</small>
            )}
          </label>
        </div>
        <button type="submit">Calcular</button>
      </form>

      {error && <p className="error">{error}</p>}

      {resultado && (
        <div className="tarjeta" data-testid="resultado-simulacion">
          <h2>Resultado</h2>
          <p>
            Tipo de cambio: <strong>{pesos(resultado.tipo_cambio)}</strong> ({resultado.origen_tipo_cambio}).
            Impuestos estimados: <strong>{pesos(resultado.impuestos_ars)}</strong>.
          </p>
          <Desglose desglose={resultado.desglose} />
          <table>
            <thead>
              <tr><th>Producto</th><th>Cant.</th><th>Costo puesto por unidad</th><th>Precio mínimo sin perder</th><th>Precio sugerido</th><th>Ganancia por unidad</th></tr>
            </thead>
            <tbody>
              {resultado.items.map((it, i) => (
                <tr key={i}>
                  <td>{it.descripcion}</td><td>{it.cantidad}</td><td>{pesos(it.costo_unitario_ars)}</td>
                  <td>{pesos(it.precio_equilibrio_ars)}</td><td><strong>{pesos(it.precio_sugerido_ars)}</strong></td>
                  <td>{pesos(it.ganancia_unitaria_ars)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
