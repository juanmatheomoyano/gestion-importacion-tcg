import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import Reportes from '../pages/Reportes.jsx'
import { porcentaje } from '../api.js'
import { DESGLOSE, servidorFalso } from './servidorFalso.js'

afterEach(cleanup)

describe('reportes', () => {
  it('muestra rentabilidad por canal y costo puesto por lote', async () => {
    servidorFalso({
      'GET /reportes/ventas-por-mes': [],
      'GET /reportes/rentabilidad-por-producto': [],
      'GET /reportes/stock-valorizado': [],
      'GET /reportes/rentabilidad-por-canal': [
        { canal: 'marketplace', ventas: 1, unidades: 1, ventas_ars: '160000.00', comisiones_ars: '16000.00', costo_ars: '93000.00', ganancia_ars: '51000.00', margen_sobre_ventas: '0.3188' },
        { canal: 'presencial', ventas: 0, unidades: 0, ventas_ars: '0.00', comisiones_ars: '0.00', costo_ars: '0.00', ganancia_ars: '0.00', margen_sobre_ventas: '0' },
      ],
      'GET /reportes/ventas-por-tipo': [],
      'GET /reportes/costos-por-lote': [
        { lote_id: 7, proveedor: 'Tienda de Tokio', fecha_compra: '2027-01-10', estado: 'en_transito', tipo_cambio: '1200', desglose: DESGLOSE },
      ],
    })
    render(<Reportes />)
    const marketplace = (await screen.findAllByText('Marketplace')).find((e) => e.closest('tr')).closest('tr')
    expect(marketplace.textContent).toContain('51.000,00')
    expect(marketplace.textContent).toContain('31,9 %')
    const lote = screen.getByText('Tienda de Tokio').closest('tr')
    expect(lote.textContent).toContain('En tránsito')
    expect(lote.textContent).toContain('372.000,00')
    expect(lote.textContent).toContain('40,9 %')
  })

  it('formatea porcentajes con un decimal', () => {
    expect(porcentaje('0.4091')).toBe('40,9 %')
    expect(porcentaje(0)).toBe('0,0 %')
  })
})
