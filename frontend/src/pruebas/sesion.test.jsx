import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import App from '../App.jsx'
import { sesion } from '../api.js'
import { RESUMEN, USUARIO, falla, servidorFalso } from './servidorFalso.js'

const TABLERO = {
  'GET /reportes/resumen': RESUMEN,
  'GET /reportes/ventas-por-mes': [
    { mes: '2027-01', unidades: 1, ventas_ars: '150000.00', comisiones_ars: '0.00', costo_ars: '93000.00', ganancia_ars: '57000.00' },
  ],
  'GET /reportes/stock-valorizado': [],
}

beforeEach(() => localStorage.clear())
afterEach(cleanup)

describe('inicio de sesión', () => {
  it('sin sesión muestra el login y al ingresar abre el tablero', async () => {
    const { pedidos } = servidorFalso({
      'POST /auth/login': (cuerpo) =>
        cuerpo.clave === 'clave-correcta'
          ? { access_token: 'tok', token_type: 'bearer', usuario: USUARIO }
          : falla(401, { detail: 'Email o clave incorrectos' }),
      ...TABLERO,
    })
    render(<App />)
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'admin@prueba.com' } })
    fireEvent.change(screen.getByLabelText('Clave'), { target: { value: 'otra' } })
    fireEvent.click(screen.getByRole('button', { name: 'Ingresar' }))
    expect(await screen.findByText('Email o clave incorrectos')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Clave'), { target: { value: 'clave-correcta' } })
    fireEvent.click(screen.getByRole('button', { name: 'Ingresar' }))
    expect(await screen.findByText('Recargo de importación')).toBeTruthy()
    expect(screen.getByText('40,9 %')).toBeTruthy()
    expect(screen.getByText('Juan (admin)')).toBeTruthy()
    expect(sesion.leer().access_token).toBe('tok')
    // Después del login, los pedidos llevan el token.
    const resumen = pedidos.find((p) => p.ruta === '/reportes/resumen')
    expect(resumen.headers.Authorization).toBe('Bearer tok')
  })

  it('si el token venció vuelve al login y borra la sesión', async () => {
    sesion.guardar({ access_token: 'vencido', usuario: USUARIO })
    servidorFalso({ 'GET /auth/yo': falla(401, { detail: 'Token inválido' }), ...TABLERO })
    render(<App />)
    expect(await screen.findByRole('button', { name: 'Ingresar' })).toBeTruthy()
    expect(sesion.leer()).toBeNull()
  })

  it('salir cierra la sesión', async () => {
    sesion.guardar({ access_token: 'tok', usuario: USUARIO })
    servidorFalso({ 'GET /auth/yo': USUARIO, ...TABLERO })
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Salir' }))
    expect(screen.getByRole('button', { name: 'Ingresar' })).toBeTruthy()
    expect(sesion.leer()).toBeNull()
  })
})
