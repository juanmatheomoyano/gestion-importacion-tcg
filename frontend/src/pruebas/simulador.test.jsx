import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import Simulador, { armarPedido } from '../pages/Simulador.jsx'
import { DESGLOSE, falla, servidorFalso } from './servidorFalso.js'

afterEach(cleanup)

const CANALES = [
  { canal: 'web', comision: '0.0000', costo_fijo_ars: '0.00' },
  { canal: 'marketplace', comision: '0.1300', costo_fijo_ars: '1000.00' },
  { canal: 'presencial', comision: '0.0000', costo_fijo_ars: '0.00' },
]

const RESULTADO = {
  tipo_cambio: '1200.0000',
  origen_tipo_cambio: 'manual',
  impuestos_ars: '60000.00',
  comision_canal: '0',
  costo_fijo_canal_ars: '0',
  margen: '0.4',
  desglose: DESGLOSE,
  items: [
    {
      descripcion: 'Caja Aura Seeker',
      cantidad: 4,
      costo_unitario_ars: '93000.00',
      precio_equilibrio_ars: '93000.00',
      precio_sugerido_ars: '130200.00',
      ganancia_unitaria_ars: '37200.00',
    },
  ],
}

describe('armarPedido', () => {
  it('convierte el formulario al formato de la API', () => {
    const datos = armarPedido(
      { costo_envio_usd: '40', impuestos_pct: '', impuestos_ars: '60000', otros_gastos_ars: '', tipo_cambio: '', tipo_cotizacion: 'tarjeta', margen: '0.4', canal: '' },
      [{ descripcion: ' Caja ', cantidad: '4', precio_unitario_usd: '55' }],
    )
    expect(datos.items).toEqual([{ descripcion: 'Caja', cantidad: 4, precio_unitario_usd: '55' }])
    expect(datos.impuestos_pct).toBe('0')
    // Sin tipo de cambio ni canal, no se mandan: la API usa la última cotización y ninguna comisión.
    expect('tipo_cambio' in datos).toBe(false)
    expect('canal' in datos).toBe(false)
  })
})

describe('pantalla del simulador', () => {
  it('manda el pedido y muestra costo puesto, precio mínimo y sugerido', async () => {
    const { pedidos } = servidorFalso({ 'GET /canales': CANALES, 'POST /simulador/importacion': RESULTADO })
    render(<Simulador />)
    fireEvent.change(screen.getByLabelText('Producto 1'), { target: { value: 'Caja Aura Seeker' } })
    fireEvent.change(screen.getByLabelText('Cantidad 1'), { target: { value: '4' } })
    fireEvent.change(screen.getByLabelText('Precio USD 1'), { target: { value: '55' } })
    fireEvent.change(screen.getByLabelText('Envío total (USD)'), { target: { value: '40' } })
    fireEvent.change(screen.getByLabelText('Impuestos conocidos (ARS)'), { target: { value: '60000' } })
    fireEvent.change(screen.getByLabelText('Tipo de cambio (vacío = última cotización)'), { target: { value: '1200' } })
    fireEvent.click(screen.getByRole('button', { name: 'Calcular' }))

    const resultado = await screen.findByTestId('resultado-simulacion')
    const enviado = pedidos.find((p) => p.ruta === '/simulador/importacion').cuerpo
    expect(enviado.tipo_cambio).toBe('1200')
    expect(enviado.items[0]).toEqual({ descripcion: 'Caja Aura Seeker', cantidad: 4, precio_unitario_usd: '55' })
    const fila = within(resultado).getByText('Caja Aura Seeker').closest('tr')
    expect(fila.textContent).toContain('130.200,00')
    expect(fila.textContent).toContain('37.200,00')
    expect(resultado.textContent).toContain('40,9 %')
  })

  it('muestra la comisión del canal elegido', async () => {
    servidorFalso({ 'GET /canales': CANALES })
    render(<Simulador />)
    await screen.findByLabelText('Producto 1')
    fireEvent.change(screen.getByLabelText(/^Canal/), { target: { value: 'marketplace' } })
    expect(await screen.findByText(/Comisión 13,0 % más/)).toBeTruthy()
  })

  it('si no hay cotización muestra el error de la API', async () => {
    servidorFalso({
      'GET /canales': CANALES,
      'POST /simulador/importacion': falla(409, { detail: "No hay cotizaciones de tipo 'tarjeta'." }),
    })
    render(<Simulador />)
    fireEvent.change(screen.getByLabelText('Producto 1'), { target: { value: 'Caja' } })
    fireEvent.change(screen.getByLabelText('Precio USD 1'), { target: { value: '55' } })
    fireEvent.click(screen.getByRole('button', { name: 'Calcular' }))
    expect(await screen.findByText("No hay cotizaciones de tipo 'tarjeta'.")).toBeTruthy()
    expect(screen.queryByTestId('resultado-simulacion')).toBeNull()
  })
})
