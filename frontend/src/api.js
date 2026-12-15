const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function pedir(ruta, opciones = {}) {
  const resp = await fetch(`${BASE}${ruta}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opciones,
  })
  const cuerpo = resp.status === 204 ? null : await resp.json()
  if (!resp.ok) {
    const detalle = cuerpo?.detail
    throw new Error(typeof detalle === 'string' ? detalle : 'Error al comunicarse con el servidor')
  }
  return cuerpo
}

export const api = {
  productos: () => pedir('/productos'),
  crearProducto: (datos) => pedir('/productos', { method: 'POST', body: JSON.stringify(datos) }),
  buscarCatalogo: (nombre) => pedir(`/catalogo/cartas?nombre=${encodeURIComponent(nombre)}`),
  altaDesdeCatalogo: (id) => pedir(`/productos/desde-catalogo/${encodeURIComponent(id)}`, { method: 'POST' }),
  lotes: () => pedir('/lotes'),
  crearLote: (datos) => pedir('/lotes', { method: 'POST', body: JSON.stringify(datos) }),
  cambiarEstado: (id, estado) =>
    pedir(`/lotes/${id}/estado`, { method: 'PATCH', body: JSON.stringify({ estado }) }),
  costos: (id, margen, comision) =>
    pedir(`/lotes/${id}/costos?margen=${margen}&comision_canal=${comision}`),
  stock: () => pedir('/stock'),
  ventas: () => pedir('/ventas'),
  registrarVenta: (datos) => pedir('/ventas', { method: 'POST', body: JSON.stringify(datos) }),
  rentabilidad: () => pedir('/rentabilidad'),
}

export const pesos = (n) =>
  Number(n).toLocaleString('es-AR', { style: 'currency', currency: 'ARS' })
export const dolares = (n) =>
  Number(n).toLocaleString('es-AR', { style: 'currency', currency: 'USD' })
