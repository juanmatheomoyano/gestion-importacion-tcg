import { useEffect, useState } from 'react'
import { api, hoy, pesos } from '../api.js'

const VACIA = { fecha: hoy(), tipo: 'oficial', compra: '', venta: '' }

export default function Cotizaciones() {
  const [lista, setLista] = useState([])
  const [form, setForm] = useState(VACIA)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')

  const cargar = () => api.cotizaciones().then(setLista).catch((e) => setError(e.message))
  useEffect(() => { cargar() }, [])

  const traer = async () => {
    setError(''); setAviso('')
    try {
      const nuevas = await api.actualizarCotizaciones()
      setAviso(`Se actualizaron ${nuevas.length} cotizaciones.`)
      cargar()
    } catch (err) {
      setError(`${err.message}. Podés cargarla a mano abajo.`)
    }
  }

  const guardar = async (e) => {
    e.preventDefault()
    setError(''); setAviso('')
    try {
      await api.crearCotizacion({ ...form, compra: form.compra || null })
      setForm(VACIA)
      cargar()
    } catch (err) { setError(err.message) }
  }

  return (
    <section>
      {error && <p className="error">{error}</p>}
      {aviso && <p className="aviso">{aviso}</p>}
      <div className="columnas">
        <div className="tarjeta">
          <h2>Cotización del día</h2>
          <p>Trae los valores del dólar oficial, blue, tarjeta y otros desde una fuente pública. Sirve de referencia para el tipo de cambio de cada lote.</p>
          <button onClick={traer}>Actualizar ahora</button>
        </div>
        <form onSubmit={guardar} className="tarjeta">
          <h2>Cargar a mano</h2>
          <div className="grilla">
            <label>Fecha<input type="date" required value={form.fecha} onChange={(e) => setForm({ ...form, fecha: e.target.value })} /></label>
            <label>Tipo
              <select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
                {['oficial', 'blue', 'tarjeta', 'mayorista', 'bolsa', 'cripto'].map((t) => <option key={t}>{t}</option>)}
              </select>
            </label>
            <label>Compra<input type="number" step="0.01" min="0" value={form.compra} onChange={(e) => setForm({ ...form, compra: e.target.value })} /></label>
            <label>Venta<input type="number" step="0.01" min="0.01" required value={form.venta} onChange={(e) => setForm({ ...form, venta: e.target.value })} /></label>
          </div>
          <button type="submit">Guardar</button>
        </form>
      </div>

      <h2>Historial</h2>
      <table>
        <thead><tr><th>Fecha</th><th>Tipo</th><th>Compra</th><th>Venta</th><th>Fuente</th></tr></thead>
        <tbody>
          {lista.map((c) => (
            <tr key={c.id}><td>{c.fecha}</td><td>{c.tipo}</td><td>{c.compra ? pesos(c.compra) : '-'}</td><td>{pesos(c.venta)}</td><td>{c.fuente}</td></tr>
          ))}
          {lista.length === 0 && <tr><td colSpan="5" className="vacio">Todavía no hay cotizaciones.</td></tr>}
        </tbody>
      </table>
    </section>
  )
}
