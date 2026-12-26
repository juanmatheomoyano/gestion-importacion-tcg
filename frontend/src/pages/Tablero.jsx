import { useEffect, useState } from 'react'
import {
  api, CANALES, dolares, ES_DEMO, etiquetaDia, etiquetaMes, haceDias, hoy, mesLargo, numero,
  pesos, pesosCompacto, porcentaje, TIPOS_PRODUCTO,
} from '../api.js'
import { FECHA_DEMO } from '../demo/api.js'
import Indicador from '../componentes/Indicador.jsx'
import Panel from '../componentes/Panel.jsx'
import { GraficoBarras, GraficoLineas, Medidores } from '../componentes/graficos.jsx'

const TIPOS_DOLAR = [
  { clave: 'tarjeta', nombre: 'Tarjeta' },
  { clave: 'blue', nombre: 'Blue' },
  { clave: 'oficial', nombre: 'Oficial' },
]

// Pasa la lista de cotizaciones (una fila por tipo y día) a una fila por día.
export function cotizacionesPorDia(lista) {
  const dias = {}
  for (const c of lista) {
    dias[c.fecha] = dias[c.fecha] || { fecha: c.fecha }
    dias[c.fecha][c.tipo] = Number(c.venta)
  }
  return Object.values(dias)
    .filter((d) => TIPOS_DOLAR.every((t) => d[t.clave] !== undefined))
    .sort((a, b) => a.fecha.localeCompare(b.fecha))
}

function Estado({ fila }) {
  if (fila.disponible <= 0) return <span className="estado critico"><span aria-hidden="true">●</span> Sin stock</span>
  if (fila.reponer) return <span className="estado alerta"><span aria-hidden="true">▲</span> Reponer</span>
  return <span className="estado bien"><span aria-hidden="true">✓</span> En orden</span>
}

export default function Tablero({ irA }) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const anio = { desde: haceDias(364) }
    Promise.all([
      api.resumen(),
      api.ventasPorMes(anio),
      api.ventasPorDia({ dias: 30 }),
      api.rentabilidadPorCanal(anio),
      api.ventasPorTipo(anio),
      api.rentabilidadPorProducto(anio),
      api.cotizaciones({ desde: haceDias(45) }),
      api.stockValorizado(),
    ])
      .then(([resumen, meses, dias, canales, tipos, productos, cotizaciones, stock]) =>
        setDatos({ resumen, meses: meses.slice(-12), dias, canales, tipos, productos, cotizaciones, stock }))
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!datos) return <p className="cargando">Cargando tablero...</p>

  const { resumen: r, meses, dias, canales, tipos, productos, cotizaciones, stock } = datos
  const dolar = cotizacionesPorDia(cotizaciones)
  const cotizacion = r.ultima_cotizacion
  const criticos = stock
    .filter((s) => s.reponer || s.disponible <= 0 || (s.dias_cobertura !== null && s.dias_cobertura < 30))
    .sort((a, b) => (a.dias_cobertura ?? 9999) - (b.dias_cobertura ?? 9999))
  const ventas30 = dias.reduce((t, d) => t + Number(d.ventas_ars), 0)
  const operaciones30 = dias.reduce((t, d) => t + d.operaciones, 0)

  return (
    <div className="tablero">
      <div className="titulo-pagina">
        <div>
          <h1>Tablero</h1>
          <p>{mesLargo(r.mes)} · datos al {etiquetaDia(ES_DEMO ? FECHA_DEMO : hoy())}</p>
        </div>
        <div className="acciones-pagina">
          <button onClick={() => irA('simulador')}>Simular una compra</button>
          <button className="primario" onClick={() => irA('stock')}>Registrar venta</button>
        </div>
      </div>

      <div className="indicadores">
        <Indicador titulo="Ventas del mes" valor={pesosCompacto(r.ventas_mes_ars)} variacion={r.variacion_ventas}
          tendencia={meses.map((m) => m.ventas_ars)} detalle={`${numero(r.unidades_mes)} unidades en ${numero(r.operaciones_mes)} operaciones`} />
        <Indicador titulo="Ganancia del mes" valor={pesosCompacto(r.ganancia_mes_ars)} variacion={r.variacion_ganancia}
          tendencia={meses.map((m) => m.ganancia_ars)} detalle="después de costo y comisiones" />
        <Indicador titulo="Margen del mes" valor={porcentaje(r.margen_mes)}
          detalle={`${porcentaje(r.margen_12_meses)} en los últimos 12 meses`} />
        <Indicador titulo="Ticket promedio" valor={pesosCompacto(r.ticket_promedio_ars)}
          detalle={`${numero(operaciones30)} operaciones en 30 días`} />
        <Indicador titulo="Ventas de 12 meses" valor={pesosCompacto(r.ventas_12_meses_ars)}
          detalle={`ganancia ${pesosCompacto(r.ganancia_12_meses_ars)}`} />
        <Indicador titulo="Stock valorizado" valor={pesosCompacto(r.stock_valorizado_ars)}
          detalle={`${numero(r.unidades_en_stock)} unidades a costo`} />
        <Indicador titulo="Recargo de importación" valor={porcentaje(r.recargo_importacion)}
          detalle="envío, impuestos y gastos sobre la compra" />
        <Indicador titulo={`Dólar ${cotizacion?.tipo || ''}`} valor={cotizacion ? pesos(cotizacion.venta) : 'Sin cargar'}
          tendencia={dolar.map((d) => d[cotizacion?.tipo] ?? d.tarjeta)}
          detalle={cotizacion ? `al ${etiquetaDia(cotizacion.fecha)} · ${dolares(r.usd_en_camino)} en camino` : 'Cargá una cotización'}>
          {!cotizacion && <button onClick={() => irA('cotizaciones')}>Cargar</button>}
        </Indicador>
      </div>

      <div className="rejilla">
        <Panel ancho={2} titulo="Ventas y ganancia por mes" subtitulo="Últimos 12 meses, en pesos">
          <GraficoLineas
            titulo="Ventas y ganancia por mes"
            datos={meses}
            series={[{ clave: 'ventas_ars', nombre: 'Ventas' }, { clave: 'ganancia_ars', nombre: 'Ganancia' }]}
            etiqueta={(m) => etiquetaMes(m.mes)}
            formato={pesos}
            formatoEje={pesosCompacto}
          />
        </Panel>
        <Panel titulo="Ganancia por canal" subtitulo="Últimos 12 meses · margen sobre ventas">
          <Medidores
            formato={pesosCompacto}
            filas={canales.map((c) => ({ nombre: CANALES[c.canal], valor: c.ganancia_ars, detalle: porcentaje(c.margen_sobre_ventas) }))}
          />
          <h3 className="subtitulo-panel">Por tipo de producto</h3>
          <Medidores
            formato={pesosCompacto}
            filas={tipos.map((t) => ({ nombre: TIPOS_PRODUCTO[t.tipo], valor: t.ventas_ars }))}
          />
        </Panel>

        <Panel ancho={2} titulo="Ventas por día" subtitulo={`Últimos 30 días · ${pesosCompacto(ventas30)} en ${numero(operaciones30)} operaciones`}>
          <GraficoBarras
            titulo="Ventas por día"
            datos={dias.map((d) => ({ ...d, extra: [{ nombre: 'Operaciones', valor: numero(d.operaciones) }] }))}
            clave="ventas_ars"
            nombre="Ventas"
            etiqueta={(d) => etiquetaDia(d.fecha)}
            formato={pesos}
            formatoEje={pesosCompacto}
          />
        </Panel>
        <Panel titulo="Productos que más ganancia dejan" subtitulo="Últimos 12 meses">
          <Medidores
            formato={pesosCompacto}
            filas={productos.slice(0, 6).map((p) => ({ nombre: p.producto, valor: p.ganancia_ars, detalle: porcentaje(p.margen_sobre_ventas) }))}
          />
        </Panel>

        <Panel ancho={2} titulo="Dólar" subtitulo="Cotización de venta, últimos 45 días">
          <GraficoLineas
            titulo="Cotización del dólar"
            datos={dolar}
            series={TIPOS_DOLAR}
            area={false}
            desdeCero={false}
            etiqueta={(d) => etiquetaDia(d.fecha)}
            formato={pesos}
            formatoEje={(v) => numero(Math.round(v))}
          />
        </Panel>
        <Panel titulo="Stock para atender" subtitulo="Sin stock, bajo el mínimo o con menos de 30 días">
          {criticos.length === 0 ? (
            <p className="vacio">Todo el stock está en orden.</p>
          ) : (
            <table className="tabla compacta">
              <thead><tr><th>Producto</th><th className="num">Disp.</th><th className="num">Días</th><th>Estado</th></tr></thead>
              <tbody>
                {criticos.slice(0, 7).map((s) => (
                  <tr key={s.producto_id}>
                    <td>{s.producto}</td>
                    <td className="num">{s.disponible}</td>
                    <td className="num">{s.dias_cobertura ?? '-'}</td>
                    <td><Estado fila={s} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>
      </div>
    </div>
  )
}
