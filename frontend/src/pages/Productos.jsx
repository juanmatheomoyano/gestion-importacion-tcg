import { useEffect, useState } from 'react'
import { api } from '../api.js'

const VACIO = { nombre: '', tipo: 'sellado', idioma: 'JP', expansion: '' }

export default function Productos() {
  const [productos, setProductos] = useState([])
  const [form, setForm] = useState(VACIO)
  const [busqueda, setBusqueda] = useState('')
  const [resultados, setResultados] = useState([])
  const [error, setError] = useState('')

  const cargar = () => api.productos().then(setProductos).catch((e) => setError(e.message))
  useEffect(() => { cargar() }, [])

  const crear = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.crearProducto({ ...form, expansion: form.expansion || null })
      setForm(VACIO)
      cargar()
    } catch (err) { setError(err.message) }
  }

  const buscar = async (e) => {
    e.preventDefault()
    setError('')
    try { setResultados(await api.buscarCatalogo(busqueda)) } catch (err) { setError(err.message) }
  }

  const alta = async (id) => {
    try { await api.altaDesdeCatalogo(id); cargar() } catch (err) { setError(err.message) }
  }

  return (
    <section>
      {error && <p className="error">{error}</p>}
      <div className="columnas">
        <form onSubmit={crear} className="tarjeta">
          <h2>Nuevo producto</h2>
          <label>Nombre<input required value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} /></label>
          <label>Tipo
            <select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
              <option value="sellado">Sellado</option>
              <option value="carta">Carta suelta</option>
            </select>
          </label>
          <label>Idioma<input value={form.idioma} onChange={(e) => setForm({ ...form, idioma: e.target.value })} /></label>
          <label>Expansión<input value={form.expansion} onChange={(e) => setForm({ ...form, expansion: e.target.value })} /></label>
          <button type="submit">Guardar</button>
        </form>

        <form onSubmit={buscar} className="tarjeta">
          <h2>Buscar en el catálogo</h2>
          <label>Nombre de la carta<input value={busqueda} minLength={2} required onChange={(e) => setBusqueda(e.target.value)} /></label>
          <button type="submit">Buscar</button>
          <ul className="catalogo">
            {resultados.map((c) => (
              <li key={c.id_catalogo}>
                {c.imagen_url && <img src={c.imagen_url} alt={c.nombre} />}
                <span>{c.nombre}<small>{c.expansion} #{c.numero}</small></span>
                <button type="button" onClick={() => alta(c.id_catalogo)}>Agregar</button>
              </li>
            ))}
          </ul>
        </form>
      </div>

      <h2>Productos cargados</h2>
      <table>
        <thead><tr><th>ID</th><th>Nombre</th><th>Tipo</th><th>Idioma</th><th>Expansión</th></tr></thead>
        <tbody>
          {productos.map((p) => (
            <tr key={p.id}><td>{p.id}</td><td>{p.nombre}</td><td>{p.tipo}</td><td>{p.idioma}</td><td>{p.expansion || '-'}</td></tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
