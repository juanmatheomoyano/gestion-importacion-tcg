const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const CLAVE_SESION = 'gestion-tcg-sesion'

// La sesión (token y datos del usuario) se guarda en el navegador para no pedir login en cada recarga.
export const sesion = {
  leer() {
    try { return JSON.parse(localStorage.getItem(CLAVE_SESION)) } catch { return null }
  },
  guardar(datos) { localStorage.setItem(CLAVE_SESION, JSON.stringify(datos)) },
  cerrar() { localStorage.removeItem(CLAVE_SESION) },
}

let alVencerSesion = () => {}
export const cuandoVenzaLaSesion = (fn) => { alVencerSesion = fn }

async function pedir(ruta, opciones = {}) {
  const token = sesion.leer()?.access_token
  const resp = await fetch(`${BASE}${ruta}`, {
    ...opciones,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(opciones.headers || {}),
    },
  })
  if (resp.status === 401 && ruta !== '/auth/login') {
    sesion.cerrar()
    alVencerSesion()
    throw new Error('La sesión venció. Volvé a iniciar sesión.')
  }
  const esJson = resp.headers.get('content-type')?.includes('application/json')
  const cuerpo = resp.status === 204 ? null : esJson ? await resp.json() : await resp.text()
  if (!resp.ok) {
    const detalle = cuerpo?.detail
    if (Array.isArray(detalle)) throw new Error(detalle.map((d) => d.msg).join('. '))
    throw new Error(typeof detalle === 'string' ? detalle : 'Error al comunicarse con el servidor')
  }
  return cuerpo
}

const json = (metodo, datos) => ({ method: metodo, body: JSON.stringify(datos) })
const consulta = (params = {}) => {
  const limpio = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  const texto = new URLSearchParams(limpio).toString()
  return texto ? `?${texto}` : ''
}

async function descargar(ruta, nombreArchivo) {
  const token = sesion.leer()?.access_token
  const resp = await fetch(`${BASE}${ruta}`, { headers: { Authorization: `Bearer ${token}` } })
  if (!resp.ok) throw new Error('No se pudo descargar el archivo')
  const url = URL.createObjectURL(await resp.blob())
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombreArchivo
  enlace.click()
  URL.revokeObjectURL(url)
}

export const api = {
  // Sesión y usuarios
  login: (email, clave) => pedir('/auth/login', json('POST', { email, clave })),
  yo: () => pedir('/auth/yo'),
  cambiarClave: (clave_actual, clave_nueva) =>
    pedir('/auth/cambiar-clave', json('POST', { clave_actual, clave_nueva })),
  usuarios: () => pedir('/usuarios'),
  crearUsuario: (datos) => pedir('/usuarios', json('POST', datos)),
  modificarUsuario: (id, datos) => pedir(`/usuarios/${id}`, json('PATCH', datos)),

  // Productos y catálogo
  productos: (filtros) => pedir(`/productos${consulta(filtros)}`),
  crearProducto: (datos) => pedir('/productos', json('POST', datos)),
  modificarProducto: (id, datos) => pedir(`/productos/${id}`, json('PATCH', datos)),
  borrarProducto: (id) => pedir(`/productos/${id}`, { method: 'DELETE' }),
  buscarCatalogo: (nombre) => pedir(`/catalogo/cartas?nombre=${encodeURIComponent(nombre)}`),
  altaDesdeCatalogo: (id) => pedir(`/productos/desde-catalogo/${encodeURIComponent(id)}`, { method: 'POST' }),

  // Lotes
  lotes: (filtros) => pedir(`/lotes${consulta(filtros)}`),
  crearLote: (datos) => pedir('/lotes', json('POST', datos)),
  borrarLote: (id) => pedir(`/lotes/${id}`, { method: 'DELETE' }),
  cambiarEstado: (id, estado) => pedir(`/lotes/${id}/estado`, json('PATCH', { estado })),
  costos: (id, margen, comision, canal) =>
    pedir(`/lotes/${id}/costos${consulta({ margen, comision_canal: comision, canal })}`),

  // Simulador de compra (no guarda nada)
  simular: (datos) => pedir('/simulador/importacion', json('POST', datos)),

  // Stock y ventas
  stock: () => pedir('/stock'),
  ventas: (filtros) => pedir(`/ventas${consulta(filtros)}`),
  registrarVenta: (datos) => pedir('/ventas', json('POST', datos)),
  anularVenta: (id) => pedir(`/ventas/${id}/anular`, { method: 'PATCH' }),
  rentabilidad: () => pedir('/rentabilidad'),

  // Configuración
  canales: () => pedir('/canales'),
  guardarCanal: (canal, datos) => pedir(`/canales/${canal}`, json('PUT', datos)),
  cotizaciones: (filtros) => pedir(`/cotizaciones${consulta(filtros)}`),
  crearCotizacion: (datos) => pedir('/cotizaciones', json('POST', datos)),
  actualizarCotizaciones: () => pedir('/cotizaciones/actualizar', { method: 'POST' }),

  // Reportes
  resumen: () => pedir('/reportes/resumen'),
  ventasPorMes: (filtros) => pedir(`/reportes/ventas-por-mes${consulta(filtros)}`),
  rentabilidadPorProducto: (filtros) => pedir(`/reportes/rentabilidad-por-producto${consulta(filtros)}`),
  rentabilidadPorCanal: (filtros) => pedir(`/reportes/rentabilidad-por-canal${consulta(filtros)}`),
  costosPorLote: (filtros) => pedir(`/reportes/costos-por-lote${consulta(filtros)}`),
  stockValorizado: (filtros) => pedir(`/reportes/stock-valorizado${consulta(filtros)}`),
  descargarVentasCsv: (filtros) => descargar(`/reportes/ventas.csv${consulta(filtros)}`, 'ventas.csv'),
}

export const pesos = (n) =>
  Number(n).toLocaleString('es-AR', { style: 'currency', currency: 'ARS' })
export const dolares = (n) =>
  Number(n).toLocaleString('es-AR', { style: 'currency', currency: 'USD' })
export const porcentaje = (fraccion) =>
  `${(Number(fraccion) * 100).toLocaleString('es-AR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`
export const CANALES = { web: 'Web propia', marketplace: 'Marketplace', presencial: 'Presencial' }
export const ESTADOS_LOTE = { pedido: 'Pedido', en_transito: 'En tránsito', recibido: 'Recibido' }
export const hoy = () => new Date().toISOString().slice(0, 10)
