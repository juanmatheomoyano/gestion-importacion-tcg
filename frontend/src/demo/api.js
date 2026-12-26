// Modo demostración (VITE_DEMO=1): la interfaz no llama al servidor, lee respuestas
// guardadas con datos de ejemplo (generadas con python -m app.exportar_demo).
// Sirve para mostrar la plataforma con un link, sin instalar nada. No guarda cambios.
import datos from './datos.json'

export const USUARIO_DEMO = { id: 1, email: 'demo@ejemplo.com', nombre: 'Demo', rol: 'admin', activo: true }
export const FECHA_DEMO = datos._generado

const NO_GUARDA = 'Esta es una demostración con datos de ejemplo: no guarda cambios.'

export async function pedirDemo(ruta, opciones = {}) {
  const metodo = opciones.method || 'GET'
  const camino = ruta.split('?')[0]
  if (camino === '/auth/login') return { access_token: 'demo', token_type: 'bearer', usuario: USUARIO_DEMO }
  if (camino === '/auth/yo') return USUARIO_DEMO
  if (camino === '/usuarios' && metodo === 'GET') return [USUARIO_DEMO]
  if (camino === '/simulador/importacion') return simular(JSON.parse(opciones.body))
  if (metodo !== 'GET') throw new Error(NO_GUARDA)
  if (camino === '/cotizaciones/ultima') return datos['/reportes/resumen'].ultima_cotizacion
  if (camino in datos) return structuredClone(datos[camino])
  throw new Error('Esta pantalla no tiene datos en la demostración.')
}

// Mismas reglas que services/simulador.py, para que el simulador funcione en la demo.
const r2 = (n) => Math.round(n * 100) / 100
function simular(p) {
  let tipoCambio = Number(p.tipo_cambio)
  let origen = 'manual'
  if (!p.tipo_cambio) {
    const cot = datos['/cotizaciones'].find((c) => c.tipo === p.tipo_cotizacion)
    if (!cot) throw new Error(`No hay cotizaciones de tipo '${p.tipo_cotizacion}'.`)
    tipoCambio = Number(cot.venta)
    origen = `${cot.tipo} del ${cot.fecha}`
  }
  const canal = datos['/canales'].find((c) => c.canal === p.canal)
  const comision = canal ? Number(canal.comision) : 0
  const fijo = canal ? Number(canal.costo_fijo_ars) : 0
  const margen = Number(p.margen)
  const envio = Number(p.costo_envio_usd)
  const compraUsd = p.items.reduce((t, i) => t + Number(i.precio_unitario_usd) * i.cantidad, 0)
  const impuestos = r2((compraUsd + envio) * tipoCambio * Number(p.impuestos_pct) + Number(p.impuestos_ars))
  const otros = Number(p.otros_gastos_ars)
  const unidades = p.items.reduce((t, i) => t + i.cantidad, 0)
  const items = p.items.map((i) => {
    const valor = Number(i.precio_unitario_usd) * i.cantidad
    const parte = compraUsd > 0 ? valor / compraUsd : i.cantidad / unidades
    const total = (valor + envio * parte) * tipoCambio + (impuestos + otros) * parte
    const costo = r2(total / i.cantidad)
    const sugerido = r2((costo * (1 + margen) + fijo) / (1 - comision))
    return {
      descripcion: i.descripcion,
      cantidad: i.cantidad,
      costo_unitario_ars: costo,
      precio_equilibrio_ars: r2((costo + fijo) / (1 - comision)),
      precio_sugerido_ars: sugerido,
      ganancia_unitaria_ars: r2(sugerido * (1 - comision) - fijo - costo),
    }
  })
  const compra = compraUsd * tipoCambio
  const total = compra + envio * tipoCambio + impuestos + otros
  return {
    tipo_cambio: tipoCambio,
    origen_tipo_cambio: origen,
    impuestos_ars: impuestos,
    comision_canal: comision,
    costo_fijo_canal_ars: fijo,
    margen,
    desglose: {
      unidades,
      compra_ars: r2(compra),
      envio_ars: r2(envio * tipoCambio),
      impuestos_ars: impuestos,
      otros_gastos_ars: otros,
      total_ars: r2(total),
      costo_promedio_unidad_ars: r2(total / unidades),
      recargo_importacion: compra ? (total - compra) / compra : 0,
    },
    items,
  }
}
