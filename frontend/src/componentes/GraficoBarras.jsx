// Gráfico de barras simple en SVG, sin bibliotecas externas.
// series: [{ clave, nombre, color }]; datos: [{ etiqueta, [clave]: número }]
export default function GraficoBarras({ datos, series, alto = 220, formato = (n) => n }) {
  if (!datos.length) return <p className="vacio">Todavía no hay datos para mostrar.</p>
  const ancho = 640
  const margen = { arriba: 16, abajo: 32, izquierda: 8, derecha: 8 }
  const maximo = Math.max(1, ...datos.flatMap((d) => series.map((s) => Number(d[s.clave]) || 0)))
  const anchoGrupo = (ancho - margen.izquierda - margen.derecha) / datos.length
  const anchoBarra = Math.min(36, (anchoGrupo - 12) / series.length)
  const altoUtil = alto - margen.arriba - margen.abajo
  const y = (valor) => margen.arriba + altoUtil - (Math.max(0, valor) / maximo) * altoUtil

  return (
    <figure className="grafico">
      <svg viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label="Gráfico de barras">
        <line x1={margen.izquierda} x2={ancho - margen.derecha} y1={y(0)} y2={y(0)} className="eje" />
        {datos.map((d, i) => {
          const inicio = margen.izquierda + i * anchoGrupo + (anchoGrupo - anchoBarra * series.length) / 2
          return (
            <g key={d.etiqueta}>
              {series.map((s, j) => {
                const valor = Number(d[s.clave]) || 0
                return (
                  <rect key={s.clave} x={inicio + j * anchoBarra} y={y(valor)} width={anchoBarra - 2}
                    height={Math.max(0, y(0) - y(valor))} fill={s.color}>
                    <title>{`${s.nombre} ${d.etiqueta}: ${formato(valor)}`}</title>
                  </rect>
                )
              })}
              <text x={margen.izquierda + i * anchoGrupo + anchoGrupo / 2} y={alto - 10} textAnchor="middle" className="etiqueta">
                {d.etiqueta}
              </text>
            </g>
          )
        })}
      </svg>
      <figcaption>
        {series.map((s) => (
          <span key={s.clave}><i style={{ background: s.color }} />{s.nombre}</span>
        ))}
      </figcaption>
    </figure>
  )
}
