import { Minilinea } from './graficos.jsx'

// Variación contra el período anterior. El color nunca va solo: lleva flecha y texto.
export function Variacion({ valor, invertir = false, sufijo = 'vs. mes anterior' }) {
  if (valor === null || valor === undefined) return <span className="variacion neutra">sin dato del mes anterior</span>
  const n = Number(valor)
  const bueno = invertir ? n < 0 : n > 0
  const clase = n === 0 ? 'neutra' : bueno ? 'buena' : 'mala'
  const flecha = n > 0 ? '▲' : n < 0 ? '▼' : '■'
  const texto = `${n > 0 ? '+' : ''}${(n * 100).toLocaleString('es-AR', { maximumFractionDigits: 1 })} %`
  return (
    <span className={`variacion ${clase}`}>
      <span aria-hidden="true">{flecha}</span> {texto} <small>{sufijo}</small>
    </span>
  )
}

export default function Indicador({ titulo, valor, detalle, variacion, invertir, tendencia, children }) {
  return (
    <article className="indicador">
      <header>{titulo}</header>
      <div className="indicador-cuerpo">
        <strong className="indicador-valor">{valor}</strong>
        {tendencia && <Minilinea valores={tendencia} />}
      </div>
      {variacion !== undefined && <Variacion valor={variacion} invertir={invertir} />}
      {detalle && <small className="indicador-detalle">{detalle}</small>}
      {children}
    </article>
  )
}
