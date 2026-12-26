// Gráficos en SVG, sin librerías. Reglas del sistema visual:
// - colores por rol (variables --serie-1 a --serie-4), en el mismo orden siempre;
// - líneas de 2 px, barras finas con puntas redondeadas y 2 px de aire entre marcas;
// - grilla y ejes en líneas finas y suaves, nunca punteadas;
// - cada gráfico tiene tooltip al pasar el mouse y leyenda cuando hay más de una serie.
import { useEffect, useRef, useState } from 'react'

const MARGEN = { arriba: 16, derecha: 16, abajo: 28, izquierda: 64 }

// Ancho real del contenedor, para que el texto no se deforme al escalar.
function useAncho(inicial = 640) {
  const ref = useRef(null)
  const [ancho, setAncho] = useState(inicial)
  useEffect(() => {
    if (!ref.current || typeof ResizeObserver === 'undefined') return
    const obs = new ResizeObserver(([e]) => setAncho(Math.max(240, Math.floor(e.contentRect.width))))
    obs.observe(ref.current)
    return () => obs.disconnect()
  }, [])
  return [ref, ancho]
}

// Divisiones "lindas" para el eje: 0, 5 M, 10 M, 15 M...
export function divisiones(min, max, cantidad = 4) {
  if (max === min) max = min + 1
  const paso0 = (max - min) / cantidad
  const potencia = 10 ** Math.floor(Math.log10(paso0))
  const paso = [1, 2, 2.5, 5, 10].map((m) => m * potencia).find((p) => p >= paso0)
  const desde = Math.floor(min / paso) * paso
  const hasta = Math.ceil(max / paso) * paso
  const lista = []
  for (let v = desde; v <= hasta + paso / 2; v += paso) lista.push(Number(v.toFixed(10)))
  return lista
}

function Leyenda({ series }) {
  if (series.length < 2) return null
  return (
    <ul className="leyenda">
      {series.map((s, i) => (
        <li key={s.clave}><i className={`muestra serie-${i + 1}`} />{s.nombre}</li>
      ))}
    </ul>
  )
}

function Tooltip({ x, ancho, titulo, filas }) {
  const izquierda = Math.min(Math.max(x + 12, 0), ancho - 190)
  return (
    <div className="tooltip" style={{ left: izquierda }} role="status">
      <strong>{titulo}</strong>
      {filas.map((f) => (
        <div key={f.nombre} className="tooltip-fila">
          {f.serie && <i className={`muestra serie-${f.serie}`} />}
          <span>{f.nombre}</span>
          <b>{f.valor}</b>
        </div>
      ))}
    </div>
  )
}

/** Series en el tiempo: líneas de 2 px; la primera puede llevar área suave. */
export function GraficoLineas({ datos, series, formato, formatoEje = formato, etiqueta, alto = 260, area = true, desdeCero = true, titulo }) {
  const [ref, ancho] = useAncho()
  const [activo, setActivo] = useState(null)
  if (!datos.length) return <p className="vacio">Sin datos para el período.</p>
  const valores = datos.flatMap((d) => series.map((s) => Number(d[s.clave])))
  const marcas = divisiones(desdeCero ? Math.min(0, ...valores) : Math.min(...valores), Math.max(...valores))
  const yMin = marcas[0]
  const yMax = marcas[marcas.length - 1]
  const anchoUtil = ancho - MARGEN.izquierda - MARGEN.derecha
  const altoUtil = alto - MARGEN.arriba - MARGEN.abajo
  const x = (i) => MARGEN.izquierda + (datos.length === 1 ? anchoUtil / 2 : (i * anchoUtil) / (datos.length - 1))
  const y = (v) => MARGEN.arriba + altoUtil - ((v - yMin) / (yMax - yMin)) * altoUtil
  const camino = (clave) => datos.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(Number(d[clave]))}`).join(' ')
  const salto = Math.ceil(datos.length / Math.max(2, Math.floor(anchoUtil / 70)))

  const mover = (e) => {
    const caja = e.currentTarget.getBoundingClientRect()
    const px = ((e.clientX - caja.left) / caja.width) * ancho
    const i = Math.round(((px - MARGEN.izquierda) / anchoUtil) * (datos.length - 1))
    setActivo(Math.min(Math.max(i, 0), datos.length - 1))
  }

  return (
    <figure className="grafico" ref={ref} aria-label={titulo}>
      <Leyenda series={series} />
      <div className="lienzo">
        <svg width={ancho} height={alto} role="img" aria-label={titulo} onMouseMove={mover} onMouseLeave={() => setActivo(null)}>
          {marcas.map((m) => (
            <g key={m}>
              <line className="linea-grilla" x1={MARGEN.izquierda} x2={ancho - MARGEN.derecha} y1={y(m)} y2={y(m)} />
              <text className="eje-texto" x={MARGEN.izquierda - 8} y={y(m)} dy="0.32em" textAnchor="end">{formatoEje(m)}</text>
            </g>
          ))}
          <line className="base" x1={MARGEN.izquierda} x2={ancho - MARGEN.derecha} y1={y(Math.max(yMin, 0))} y2={y(Math.max(yMin, 0))} />
          {datos.map((d, i) => (i % salto === 0 || i === datos.length - 1) && (
            <text key={i} className="eje-texto" x={x(i)} y={alto - 8} textAnchor="middle">{etiqueta(d)}</text>
          ))}
          {area && (
            <path className="area serie-1" d={`${camino(series[0].clave)} L${x(datos.length - 1)},${y(Math.max(yMin, 0))} L${x(0)},${y(Math.max(yMin, 0))} Z`} />
          )}
          {series.map((s, i) => <path key={s.clave} className={`linea serie-${i + 1}`} d={camino(s.clave)} />)}
          {activo !== null && (
            <g>
              <line className="cursor" x1={x(activo)} x2={x(activo)} y1={MARGEN.arriba} y2={MARGEN.arriba + altoUtil} />
              {series.map((s, i) => (
                <circle key={s.clave} className={`punto serie-${i + 1}`} cx={x(activo)} cy={y(Number(datos[activo][s.clave]))} r="4" />
              ))}
            </g>
          )}
        </svg>
        {activo !== null && (
          <Tooltip
            x={x(activo)}
            ancho={ancho}
            titulo={etiqueta(datos[activo])}
            filas={series.map((s, i) => ({ nombre: s.nombre, valor: formato(datos[activo][s.clave]), serie: i + 1 }))}
          />
        )}
      </div>
    </figure>
  )
}

/** Barras verticales de una serie (por ejemplo, ventas de cada día). */
export function GraficoBarras({ datos, clave, nombre, formato, formatoEje = formato, etiqueta, alto = 220, titulo }) {
  const [ref, ancho] = useAncho()
  const [activo, setActivo] = useState(null)
  if (!datos.length) return <p className="vacio">Sin datos para el período.</p>
  const valores = datos.map((d) => Number(d[clave]))
  const marcas = divisiones(0, Math.max(...valores, 1))
  const yMax = marcas[marcas.length - 1]
  const anchoUtil = ancho - MARGEN.izquierda - MARGEN.derecha
  const altoUtil = alto - MARGEN.arriba - MARGEN.abajo
  const banda = anchoUtil / datos.length
  const barra = Math.max(2, Math.min(28, banda - 2))
  const y = (v) => MARGEN.arriba + altoUtil - (v / yMax) * altoUtil
  const salto = Math.ceil(datos.length / Math.max(2, Math.floor(anchoUtil / 60)))
  const radio = Math.min(4, barra / 2)

  return (
    <figure className="grafico" ref={ref} aria-label={titulo}>
      <div className="lienzo">
        <svg width={ancho} height={alto} role="img" aria-label={titulo} onMouseLeave={() => setActivo(null)}>
          {marcas.map((m) => (
            <g key={m}>
              <line className="linea-grilla" x1={MARGEN.izquierda} x2={ancho - MARGEN.derecha} y1={y(m)} y2={y(m)} />
              <text className="eje-texto" x={MARGEN.izquierda - 8} y={y(m)} dy="0.32em" textAnchor="end">{formatoEje(m)}</text>
            </g>
          ))}
          {datos.map((d, i) => {
            const v = Number(d[clave])
            const cx = MARGEN.izquierda + banda * i + banda / 2
            const h = Math.max(0, y(0) - y(v))
            // Barra con punta redondeada arriba y base recta sobre el eje.
            const r = Math.min(radio, h)
            const x0 = cx - barra / 2
            const camino = h > 0
              ? `M${x0},${y(0)} V${y(v) + r} Q${x0},${y(v)} ${x0 + r},${y(v)} H${x0 + barra - r} Q${x0 + barra},${y(v)} ${x0 + barra},${y(v) + r} V${y(0)} Z`
              : ''
            return (
              <g key={i} onMouseEnter={() => setActivo(i)}>
                <rect className="zona" x={MARGEN.izquierda + banda * i} y={MARGEN.arriba} width={banda} height={altoUtil} />
                {camino && <path className={`barra serie-1 ${activo !== null && activo !== i ? 'atenuada' : ''}`} d={camino} />}
                {(i % salto === 0 || i === datos.length - 1) && (
                  <text className="eje-texto" x={cx} y={alto - 8} textAnchor="middle">{etiqueta(d)}</text>
                )}
              </g>
            )
          })}
          <line className="base" x1={MARGEN.izquierda} x2={ancho - MARGEN.derecha} y1={y(0)} y2={y(0)} />
        </svg>
        {activo !== null && (
          <Tooltip
            x={MARGEN.izquierda + banda * activo + banda / 2}
            ancho={ancho}
            titulo={etiqueta(datos[activo])}
            filas={[{ nombre, valor: formato(datos[activo][clave]) }, ...(datos[activo].extra || [])]}
          />
        )}
      </div>
    </figure>
  )
}

/** Lista de medidores: un nombre, una barra y una cifra por fila, barras alineadas. */
export function Medidores({ filas, formato, total, maximo }) {
  const tope = maximo ?? Math.max(...filas.map((f) => Math.abs(Number(f.valor))), 1)
  const suma = total ?? filas.reduce((t, f) => t + Number(f.valor), 0)
  return (
    <ul className="medidores">
      {filas.map((f) => {
        const v = Number(f.valor)
        const parte = suma ? (v / suma) * 100 : 0
        return (
          <li key={f.nombre} title={`${f.nombre}: ${formato(v)}`}>
            <span className="medidor-nombre">{f.nombre}</span>
            <span className="medidor-pista">
              <span className={`medidor-barra ${v < 0 ? 'negativa' : 'serie-1'}`} style={{ width: `${Math.max(0, (Math.abs(v) / tope) * 100)}%` }} />
            </span>
            <span className="medidor-valor">{formato(v)}</span>
            {f.detalle !== undefined
              ? <span className="medidor-detalle">{f.detalle}</span>
              : <span className="medidor-detalle">{parte.toLocaleString('es-AR', { maximumFractionDigits: 1 })} %</span>}
          </li>
        )
      })}
    </ul>
  )
}

/** Línea mínima para un indicador: muestra la tendencia, sin ejes. */
export function Minilinea({ valores, alto = 32, ancho = 120 }) {
  const numeros = valores.map(Number)
  if (numeros.length < 2) return null
  const min = Math.min(...numeros)
  const max = Math.max(...numeros)
  const y = (v) => alto - 3 - ((v - min) / (max - min || 1)) * (alto - 6)
  const x = (i) => (i * ancho) / (numeros.length - 1)
  const d = numeros.map((v, i) => `${i ? 'L' : 'M'}${x(i)},${y(v)}`).join(' ')
  return (
    <svg className="minilinea" width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} aria-hidden="true">
      <path className="linea serie-1" d={d} />
      <circle className="punto serie-1" cx={x(numeros.length - 1)} cy={y(numeros[numeros.length - 1])} r="3" />
    </svg>
  )
}
