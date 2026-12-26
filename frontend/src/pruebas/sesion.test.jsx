import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import App from '../App.jsx'
import { sesion } from '../api.js'
import { RESUMEN, USUARIO, falla, servidorFalso } from './servidorFalso.js'

const TABLERO = {
  'GET /reportes/resumen': RESUMEN,
  'GET /reportes/ventas-por-mes': [
    { mes: '2026-12', unidades: 3, ventas_ars: '400000.00', comisiones_ars: '0.00', costo_ars: '279000.00', ganancia_ars: '121000.00' },
    { mes: '2027-01', unidades: 1, ventas_ars: '150000.00', comisiones_ars: '0.00', costo_ars: '93000.00', ganancia_ars: '57000.00' },
  ],
  'GET /reportes/ventas-por-dia': [
    { fecha: '2027-01-09', unidades: 0, operaciones: 0, ventas_ars: '0.00', ganancia_ars: '0.00' },
    { fecha: '2027-01-10', unidades: 1, operaciones: 1, ventas_ars: '150000.00', ganancia_ars: '57000.00' },
  ],
  'GET /reportes/rentabilidad-por-canal': [
    { canal: 'web', ventas: 1, unidades: 1, ventas_ars: '150000.00', comisiones_ars: '0.00', costo_ars: '93000.00', ganancia_ars: '57000.00', margen_sobre_ventas: '0.38' },
  ],
  'GET /reportes/ventas-por-tipo': [
    { tipo: 'sellado', unidades: 1, ventas_ars: '150000.00', ganancia_ars: '57000.00', margen_sobre_ventas: '0.38' },
  ],
  'GET /reportes/rentabilidad-por-producto': [
    { producto_id: 1, producto: 'Caja Aura Seeker', unidades: 1, ventas_ars: '150000.00', costo_ars: '93000.00', comisiones_ars: '0.00', ganancia_ars: '57000.00', margen_sobre_ventas: '0.38' },
  ],
  'GET /cotizaciones': [
    { id: 1, fecha: '2026-12-24', tipo: 'tarjeta', compra: null, venta: '2151.5000', fuente: 'dolarapi' },
    { id: 2, fecha: '2026-12-24', tipo: 'blue', compra: '1685', venta: '1705.0000', fuente: 'dolarapi' },
    { id: 3, fecha: '2026-12-24', tipo: 'oficial', compra: '1605', venta: '1655.0000', fuente: 'dolarapi' },
  ],
  'GET /reportes/stock-valorizado': [
    { producto_id: 1, producto: 'Caja Aura Seeker', disponible: 1, costo_promedio_ars: '93000.00', valor_ars: '93000.00', stock_minimo: 2, reponer: true, vendidas_90_dias: 3, dias_cobertura: 30 },
    { producto_id: 2, producto: 'Mew ex SAR', disponible: 0, costo_promedio_ars: '0', valor_ars: '0.00', stock_minimo: 0, reponer: false, vendidas_90_dias: 2, dias_cobertura: 0 },
  ],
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
    expect(screen.getByText('Juan')).toBeTruthy()
    expect(screen.getByText('Administrador')).toBeTruthy()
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

  it('el tablero muestra variación, ganancia por canal y stock para atender', async () => {
    sesion.guardar({ access_token: 'tok', usuario: USUARIO })
    servidorFalso({ 'GET /auth/yo': USUARIO, ...TABLERO })
    render(<App />)
    // Variación de ventas con flecha y texto, no solo con color.
    const variacion = await screen.findByText(/\+33,3 %/)
    expect(variacion.closest('.variacion').className).toContain('buena')
    expect(screen.getByText('Web propia')).toBeTruthy()
    const sinStock = screen.getByText('Mew ex SAR').closest('tr')
    expect(sinStock.textContent).toContain('Sin stock')
    expect(screen.getByText('Caja Aura Seeker', { selector: 'td' }).closest('tr').textContent).toContain('Reponer')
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
