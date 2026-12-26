import { pesos, porcentaje } from '../api.js'

// Partes del costo puesto, en el orden en que se pagan.
const PARTES = [
  { clave: 'compra_ars', nombre: 'Compra al proveedor', color: '#111111' },
  { clave: 'envio_ars', nombre: 'Envío internacional', color: '#c9a227' },
  { clave: 'impuestos_ars', nombre: 'Impuestos y aduana', color: '#8a6d12' },
  { clave: 'otros_gastos_ars', nombre: 'Otros gastos', color: '#b8b8b8' },
]

export default function Desglose({ desglose }) {
  const total = Number(desglose.total_ars)
  return (
    <div className="desglose">
      <div className="barra-desglose" role="img" aria-label="Composición del costo puesto">
        {PARTES.map((p) => {
          const parte = total > 0 ? (Number(desglose[p.clave]) / total) * 100 : 0
          return parte > 0 ? (
            <span key={p.clave} style={{ width: `${parte}%`, background: p.color }} title={`${p.nombre}: ${parte.toFixed(1)} %`} />
          ) : null
        })}
      </div>
      <ul>
        {PARTES.map((p) => (
          <li key={p.clave}>
            <i style={{ background: p.color }} />
            {p.nombre}: <strong>{pesos(desglose[p.clave])}</strong>
          </li>
        ))}
      </ul>
      <p>
        Costo puesto: <strong>{pesos(desglose.total_ars)}</strong> ({desglose.unidades} unidades,{' '}
        {pesos(desglose.costo_promedio_unidad_ars)} promedio por unidad). Traerlo suma un{' '}
        <strong>{porcentaje(desglose.recargo_importacion)}</strong> sobre lo pagado al proveedor.
      </p>
    </div>
  )
}
