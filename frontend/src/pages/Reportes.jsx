import { useEffect, useState } from 'react'
import {
  api, CANALES, ESTADOS_LOTE, etiquetaMes, haceDias, hoy, numero, pesos, pesosCompacto, porcentaje, TIPOS_PRODUCTO,
} from '../api.js'
import Indicador from '../componentes/Indicador.jsx'
import Panel from '../componentes/Panel.jsx'
import { GraficoLineas, Medidores } from '../componentes/graficos.jsx'

const RANGOS = [
  { clave: '30', nombre: '30 días', desde: () => haceDias(29) },
  { clave: '90', nombre: '90 días', desde: () => haceDias(89) },
  { clave: '365', nombre: '12 meses', desde: () => haceDias(364) },
  { clave: 'todo', nombre: 'Todo', desde: () => '' },
]

const sumar = (filas, clave) => filas.reduce((t, f) => t + Number(f[clave]), 0)

// Barra segmentada chica para la tabla de lotes: qué parte es compra, envío, impuestos y otros.
function MiniDesglose({ d }) {
  const total = Number(d.total_ars) || 1
  const partes = ['compra_ars', 'envio_ars', 'impuestos_ars', 'otros_gastos_ars']
  return (
    <span className="barra-desglose mini" aria-hidden="true">
      {partes.map((p, i) => Number(d[p]) > 0 && (
        <span key={p} style={{ width: `${(Number(d[p]) / total) * 100}%`, background: `var(--serie-${i + 1})` }} />
      ))}
    </span>
  )
}

export default function Reportes() {
  const [rango, setRango] = useState('365')
  const [filtro, setFiltro] = useState({ desde: haceDias(364), hasta: hoy() })
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')

  const cargar = (f = filtro) => {
    setError('')
    Promise.all([
      api.ventasPorMes(f), api.rentabilidadPorProducto(f), api.stockValorizado(),
      api.rentabilidadPorCanal(f), api.costosPorLote(), api.ventasPorTipo(f),
    ])
      .then(([meses, productos, stock, canales, lotes, tipos]) => setDatos({ meses, productos, stock, canales, lotes, tipos }))
      .catch((e) => setError(e.message))
  }
  useEffect(() => { cargar() }, [])

  const elegirRango = (r) => {
    setRango(r.clave)
    const nuevo = { desde: r.desde(), hasta: hoy() }
    setFiltro(nuevo)
    cargar(nuevo)
  }
  const aplicar = (e) => { e.preventDefault(); setRango(''); cargar() }
  const exportar = () => api.descargarVentasCsv(filtro).catch((e) => setError(e.message))

  if (error) return <p className="error">{error}</p>
  if (!datos) return <p className="cargando">Cargando reportes...</p>

  const { meses, productos, stock, canales, lotes, tipos } = datos
  const ventas = sumar(meses, 'ventas_ars')
  const ganancia = sumar(meses, 'ganancia_ars')
  const comisiones = sumar(meses, 'comisiones_ars')
  const unidades = sumar(meses, 'unidades')
  const totalStock = sumar(stock, 'valor_ars')
  const maxGanancia = Math.max(...productos.map((p) => Math.abs(Number(p.ganancia_ars))), 1)

  return (
    <div className="reportes">
      <form onSubmit={aplicar} className="barra-filtros">
        <div className="segmentos" role="group" aria-label="Período">
          {RANGOS.map((r) => (
            <button type="button" key={r.clave} className={rango === r.clave ? 'activo' : ''} onClick={() => elegirRango(r)}>{r.nombre}</button>
          ))}
        </div>
        <label>Desde<input type="date" value={filtro.desde} onChange={(e) => setFiltro({ ...filtro, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={filtro.hasta} onChange={(e) => setFiltro({ ...filtro, hasta: e.target.value })} /></label>
        <button type="submit">Aplicar</button>
        <button type="button" onClick={exportar}>Exportar ventas a CSV</button>
      </form>

      <div className="indicadores">
        <Indicador titulo="Ventas del período" valor={pesosCompacto(ventas)} detalle={`${numero(unidades)} unidades`} tendencia={meses.map((m) => m.ventas_ars)} />
        <Indicador titulo="Ganancia neta" valor={pesosCompacto(ganancia)} detalle="después de costo y comisiones" tendencia={meses.map((m) => m.ganancia_ars)} />
        <Indicador titulo="Margen sobre ventas" valor={porcentaje(ventas ? ganancia / ventas : 0)} detalle={`comisiones: ${pesosCompacto(comisiones)}`} />
        <Indicador titulo="Stock valorizado" valor={pesosCompacto(totalStock)} detalle={`${numero(sumar(stock, 'disponible'))} unidades a costo`} />
      </div>

      <div className="rejilla">
        <Panel ancho={2} titulo="Evolución mensual" subtitulo="Ventas y ganancia neta">
          <GraficoLineas
            titulo="Evolución mensual"
            datos={meses}
            series={[{ clave: 'ventas_ars', nombre: 'Ventas' }, { clave: 'ganancia_ars', nombre: 'Ganancia' }]}
            etiqueta={(m) => etiquetaMes(m.mes)}
            formato={pesos}
            formatoEje={pesosCompacto}
          />
        </Panel>
        <Panel titulo="Por canal" subtitulo="Ganancia neta · margen">
          <Medidores formato={pesosCompacto}
            filas={canales.map((c) => ({ nombre: CANALES[c.canal], valor: c.ganancia_ars, detalle: porcentaje(c.margen_sobre_ventas) }))} />
          <h3 className="subtitulo-panel">Por tipo de producto</h3>
          <Medidores formato={pesosCompacto}
            filas={tipos.map((t) => ({ nombre: TIPOS_PRODUCTO[t.tipo], valor: t.ganancia_ars, detalle: porcentaje(t.margen_sobre_ventas) }))} />
        </Panel>
      </div>

      <Panel titulo="Rentabilidad por producto" subtitulo="Ordenado por ganancia neta" className="tabla-panel">
        <table className="tabla">
          <thead><tr><th>Producto</th><th className="num">Unidades</th><th className="num">Ventas</th><th className="num">Costo</th><th className="num">Comisiones</th><th className="num">Ganancia</th><th>Peso</th><th className="num">Margen</th></tr></thead>
          <tbody>
            {productos.map((p) => (
              <tr key={p.producto_id}>
                <td>{p.producto}</td><td className="num">{p.unidades}</td><td className="num">{pesos(p.ventas_ars)}</td>
                <td className="num">{pesos(p.costo_ars)}</td><td className="num">{pesos(p.comisiones_ars)}</td>
                <td className={`num ${Number(p.ganancia_ars) < 0 ? 'negativo' : ''}`}><strong>{pesos(p.ganancia_ars)}</strong></td>
                <td className="celda-barra"><span className="medidor-pista"><span className={`medidor-barra ${Number(p.ganancia_ars) < 0 ? 'negativa' : 'serie-1'}`} style={{ width: `${(Math.abs(Number(p.ganancia_ars)) / maxGanancia) * 100}%` }} /></span></td>
                <td className="num">{porcentaje(p.margen_sobre_ventas)}</td>
              </tr>
            ))}
            {productos.length === 0 && <tr><td colSpan="8" className="vacio">Sin ventas en el período.</td></tr>}
          </tbody>
        </table>
      </Panel>

      <div className="columnas">
        <Panel titulo="Ventas por mes" className="tabla-panel">
          <table className="tabla compacta">
            <thead><tr><th>Mes</th><th className="num">Unid.</th><th className="num">Ventas</th><th className="num">Comisiones</th><th className="num">Ganancia</th></tr></thead>
            <tbody>
              {[...meses].reverse().map((m) => (
                <tr key={m.mes}>
                  <td>{etiquetaMes(m.mes)}</td><td className="num">{m.unidades}</td><td className="num">{pesos(m.ventas_ars)}</td>
                  <td className="num">{pesos(m.comisiones_ars)}</td><td className="num"><strong>{pesos(m.ganancia_ars)}</strong></td>
                </tr>
              ))}
              {meses.length === 0 && <tr><td colSpan="5" className="vacio">Sin ventas en el período.</td></tr>}
            </tbody>
          </table>
        </Panel>
        <Panel titulo="Rentabilidad por canal" className="tabla-panel">
          <table className="tabla compacta">
            <thead><tr><th>Canal</th><th className="num">Ventas</th><th className="num">Ingresos</th><th className="num">Comisiones</th><th className="num">Ganancia</th><th className="num">Margen</th></tr></thead>
            <tbody>
              {canales.map((c) => (
                <tr key={c.canal}>
                  <td>{CANALES[c.canal]}</td><td className="num">{c.ventas}</td><td className="num">{pesos(c.ventas_ars)}</td><td className="num">{pesos(c.comisiones_ars)}</td>
                  <td className={`num ${Number(c.ganancia_ars) < 0 ? 'negativo' : ''}`}><strong>{pesos(c.ganancia_ars)}</strong></td>
                  <td className="num">{porcentaje(c.margen_sobre_ventas)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      </div>

      <Panel titulo="Costo puesto por lote" subtitulo="Compra, envío, impuestos y otros gastos de cada importación" className="tabla-panel">
        <ul className="leyenda">
          {['Compra', 'Envío', 'Impuestos', 'Otros'].map((n, i) => <li key={n}><i className={`muestra serie-${i + 1}`} />{n}</li>)}
        </ul>
        <table className="tabla">
          <thead><tr><th>Lote</th><th>Proveedor</th><th>Fecha</th><th>Estado</th><th className="num">Unid.</th><th className="num">Compra</th><th className="num">Envío</th><th className="num">Impuestos</th><th className="num">Total</th><th>Composición</th><th className="num">Recargo</th></tr></thead>
          <tbody>
            {lotes.map((l) => (
              <tr key={l.lote_id}>
                <td>{l.lote_id}</td><td>{l.proveedor}</td><td>{l.fecha_compra}</td><td>{ESTADOS_LOTE[l.estado]}</td><td className="num">{l.desglose.unidades}</td>
                <td className="num">{pesos(l.desglose.compra_ars)}</td><td className="num">{pesos(l.desglose.envio_ars)}</td><td className="num">{pesos(l.desglose.impuestos_ars)}</td>
                <td className="num"><strong>{pesos(l.desglose.total_ars)}</strong></td><td className="celda-barra"><MiniDesglose d={l.desglose} /></td>
                <td className="num">{porcentaje(l.desglose.recargo_importacion)}</td>
              </tr>
            ))}
            {lotes.length === 0 && <tr><td colSpan="11" className="vacio">Todavía no hay lotes.</td></tr>}
          </tbody>
        </table>
      </Panel>

      <Panel titulo={`Stock valorizado a costo: ${pesos(totalStock)}`} subtitulo="Días de cobertura al ritmo de venta de los últimos 90 días" className="tabla-panel">
        <table className="tabla">
          <thead><tr><th>Producto</th><th className="num">Disponible</th><th className="num">Costo promedio</th><th className="num">Valor</th><th className="num">Vendidas 90 días</th><th className="num">Cobertura</th><th className="num">Mínimo</th></tr></thead>
          <tbody>
            {stock.map((s) => (
              <tr key={s.producto_id} className={s.reponer ? 'alerta' : ''}>
                <td>{s.producto}</td><td className="num">{s.disponible}</td><td className="num">{pesos(s.costo_promedio_ars)}</td>
                <td className="num">{pesos(s.valor_ars)}</td><td className="num">{s.vendidas_90_dias}</td>
                <td className="num">{s.dias_cobertura === null ? '-' : `${s.dias_cobertura} días`}</td>
                <td className="num">{s.stock_minimo || '-'}{s.reponer && <span className="estado alerta"> ▲ reponer</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </div>
  )
}
