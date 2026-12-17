import { useEffect, useState } from 'react'
import { api, CANALES } from '../api.js'

const USUARIO_VACIO = { email: '', nombre: '', clave: '', rol: 'vendedor' }

function Canales({ esAdmin, setError }) {
  const [canales, setCanales] = useState([])
  const [guardado, setGuardado] = useState('')

  const cargar = () =>
    api.canales()
      .then((lista) => setCanales(lista.map((c) => ({ ...c, porcentaje: (Number(c.comision) * 100).toString() }))))
      .catch((e) => setError(e.message))
  useEffect(() => { cargar() }, [])

  const cambiar = (canal, campo, valor) =>
    setCanales(canales.map((c) => (c.canal === canal ? { ...c, [campo]: valor } : c)))

  const guardar = async (c) => {
    setError(''); setGuardado('')
    try {
      await api.guardarCanal(c.canal, {
        comision: (Number(c.porcentaje) / 100).toFixed(4),
        costo_fijo_ars: c.costo_fijo_ars || '0',
      })
      setGuardado(c.canal)
      cargar()
    } catch (err) { setError(err.message) }
  }

  return (
    <div className="tarjeta">
      <h2>Comisiones por canal de venta</h2>
      <p>Se usan para calcular el precio sugerido y la ganancia neta de cada venta.</p>
      <table>
        <thead><tr><th>Canal</th><th>Comisión (%)</th><th>Cargo fijo por venta (ARS)</th><th /></tr></thead>
        <tbody>
          {canales.map((c) => (
            <tr key={c.canal}>
              <td>{CANALES[c.canal]}</td>
              <td><input type="number" step="0.1" min="0" max="99" disabled={!esAdmin} value={c.porcentaje} onChange={(e) => cambiar(c.canal, 'porcentaje', e.target.value)} /></td>
              <td><input type="number" step="1" min="0" disabled={!esAdmin} value={c.costo_fijo_ars} onChange={(e) => cambiar(c.canal, 'costo_fijo_ars', e.target.value)} /></td>
              <td>{esAdmin && <button onClick={() => guardar(c)}>{guardado === c.canal ? 'Guardado' : 'Guardar'}</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Usuarios({ yo, setError }) {
  const [usuarios, setUsuarios] = useState([])
  const [form, setForm] = useState(USUARIO_VACIO)

  const cargar = () => api.usuarios().then(setUsuarios).catch((e) => setError(e.message))
  useEffect(() => { cargar() }, [])

  const crear = async (e) => {
    e.preventDefault()
    setError('')
    try { await api.crearUsuario(form); setForm(USUARIO_VACIO); cargar() } catch (err) { setError(err.message) }
  }
  const alternar = async (u) => {
    setError('')
    try { await api.modificarUsuario(u.id, { activo: !u.activo }); cargar() } catch (err) { setError(err.message) }
  }

  return (
    <div className="tarjeta">
      <h2>Usuarios</h2>
      <table>
        <thead><tr><th>Nombre</th><th>Email</th><th>Rol</th><th>Estado</th><th /></tr></thead>
        <tbody>
          {usuarios.map((u) => (
            <tr key={u.id}>
              <td>{u.nombre}</td><td>{u.email}</td><td>{u.rol}</td><td>{u.activo ? 'Activo' : 'Desactivado'}</td>
              <td>{u.id !== yo.id && <button onClick={() => alternar(u)}>{u.activo ? 'Desactivar' : 'Activar'}</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <form onSubmit={crear}>
        <h3>Nuevo usuario</h3>
        <div className="grilla">
          <label>Nombre<input required value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} /></label>
          <label>Email<input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          <label>Clave inicial<input type="password" minLength={8} required value={form.clave} onChange={(e) => setForm({ ...form, clave: e.target.value })} /></label>
          <label>Rol
            <select value={form.rol} onChange={(e) => setForm({ ...form, rol: e.target.value })}>
              <option value="vendedor">Vendedor</option>
              <option value="admin">Administrador</option>
            </select>
          </label>
        </div>
        <button type="submit">Crear</button>
      </form>
    </div>
  )
}

function CambiarClave({ setError }) {
  const [datos, setDatos] = useState({ actual: '', nueva: '', repetir: '' })
  const [listo, setListo] = useState(false)

  const cambiar = async (e) => {
    e.preventDefault()
    setError(''); setListo(false)
    if (datos.nueva !== datos.repetir) { setError('Las claves nuevas no coinciden'); return }
    try {
      await api.cambiarClave(datos.actual, datos.nueva)
      setDatos({ actual: '', nueva: '', repetir: '' })
      setListo(true)
    } catch (err) { setError(err.message) }
  }

  return (
    <form onSubmit={cambiar} className="tarjeta">
      <h2>Mi clave</h2>
      {listo && <p className="aviso">Clave cambiada.</p>}
      <div className="grilla">
        <label>Clave actual<input type="password" required value={datos.actual} onChange={(e) => setDatos({ ...datos, actual: e.target.value })} /></label>
        <label>Clave nueva<input type="password" minLength={8} required value={datos.nueva} onChange={(e) => setDatos({ ...datos, nueva: e.target.value })} /></label>
        <label>Repetir clave nueva<input type="password" minLength={8} required value={datos.repetir} onChange={(e) => setDatos({ ...datos, repetir: e.target.value })} /></label>
      </div>
      <button type="submit">Cambiar clave</button>
    </form>
  )
}

export default function Configuracion({ usuario }) {
  const [error, setError] = useState('')
  const esAdmin = usuario.rol === 'admin'
  return (
    <section>
      {error && <p className="error">{error}</p>}
      <Canales esAdmin={esAdmin} setError={setError} />
      {esAdmin && <Usuarios yo={usuario} setError={setError} />}
      <CambiarClave setError={setError} />
    </section>
  )
}
