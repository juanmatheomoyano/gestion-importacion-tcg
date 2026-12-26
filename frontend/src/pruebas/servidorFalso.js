// Reemplaza fetch por un servidor falso: cada prueba dice qué devuelve cada ruta.
import { vi } from 'vitest'

export function servidorFalso(rutas) {
  const pedidos = []
  const fetchFalso = vi.fn(async (url, opciones = {}) => {
    const { pathname } = new URL(url)
    const metodo = opciones.method || 'GET'
    const cuerpo = opciones.body ? JSON.parse(opciones.body) : null
    pedidos.push({ metodo, ruta: pathname, cuerpo, headers: opciones.headers || {} })
    const manejador = rutas[`${metodo} ${pathname}`]
    if (!manejador) return respuesta(404, { detail: `Sin ruta falsa para ${metodo} ${pathname}` })
    const resultado = typeof manejador === 'function' ? manejador(cuerpo) : manejador
    if (resultado instanceof Falla) return respuesta(resultado.estado, resultado.datos)
    return respuesta(200, resultado)
  })
  globalThis.fetch = fetchFalso
  return { pedidos }
}

// Para que una ruta falsa responda con error: falla(409, { detail: '...' }).
class Falla {
  constructor(estado, datos) { this.estado = estado; this.datos = datos }
}
export const falla = (estado, datos) => new Falla(estado, datos)

function respuesta(status, datos) {
  return {
    status,
    ok: status >= 200 && status < 300,
    headers: { get: () => 'application/json' },
    json: async () => datos,
    text: async () => JSON.stringify(datos),
  }
}

export const USUARIO = { id: 1, email: 'admin@prueba.com', nombre: 'Juan', rol: 'admin', activo: true }

export const DESGLOSE = {
  unidades: 4,
  compra_ars: '264000.00',
  envio_ars: '48000.00',
  impuestos_ars: '60000.00',
  otros_gastos_ars: '0.00',
  total_ars: '372000.00',
  costo_promedio_unidad_ars: '93000.00',
  recargo_importacion: '0.4091',
}

export const RESUMEN = {
  mes: '2027-01',
  ventas_mes_ars: '150000.00',
  ganancia_mes_ars: '57000.00',
  unidades_mes: 1,
  stock_valorizado_ars: '279000.00',
  unidades_en_stock: 3,
  lotes_en_camino: 1,
  usd_en_camino: '260.00',
  productos_a_reponer: 1,
  operaciones_mes: 1,
  ticket_promedio_ars: '150000.00',
  margen_mes: '0.38',
  ventas_mes_anterior_ars: '112500.00',
  ganancia_mes_anterior_ars: '40000.00',
  unidades_mes_anterior: 1,
  variacion_ventas: '0.3333',
  variacion_ganancia: '0.425',
  ventas_12_meses_ars: '550000.00',
  ganancia_12_meses_ars: '178000.00',
  margen_12_meses: '0.3236',
  recargo_importacion: '0.4091',
  ultima_cotizacion: { id: 1, fecha: '2026-12-24', tipo: 'tarjeta', compra: null, venta: '2151.5000', fuente: 'dolarapi' },
}
