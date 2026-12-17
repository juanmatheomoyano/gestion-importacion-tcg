import { useState } from 'react'
import { api, sesion } from '../api.js'

export default function Login({ alIngresar }) {
  const [email, setEmail] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const ingresar = async (e) => {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      const datos = await api.login(email, clave)
      sesion.guardar(datos)
      alIngresar(datos.usuario)
    } catch (err) {
      setError(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="login">
      <form onSubmit={ingresar} className="tarjeta">
        <h1>Gestión de importación TCG</h1>
        <p>Iniciá sesión para continuar.</p>
        {error && <p className="error">{error}</p>}
        <label>Email<input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>Clave<input type="password" autoComplete="current-password" required value={clave} onChange={(e) => setClave(e.target.value)} /></label>
        <button type="submit" disabled={enviando}>{enviando ? 'Ingresando...' : 'Ingresar'}</button>
      </form>
    </div>
  )
}
