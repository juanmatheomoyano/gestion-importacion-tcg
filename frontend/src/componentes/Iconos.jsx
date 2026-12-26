// Íconos de línea simples, dibujados a mano para no sumar dependencias.
const trazos = {
  tablero: 'M4 13h6V4H4zm10 7h6V11h-6zM4 20h6v-4H4zm10-11h6V4h-6z',
  simulador: 'M6 3h12v18H6zM9 7h6M9 11h2m2 0h2m-6 4h2m2 0h2',
  productos: 'M4 7l8-4 8 4-8 4zm0 0v10l8 4 8-4V7m-8 4v10',
  lotes: 'M3 7h13v10H3zm13 3h3l2 3v4h-5M7 20a2 2 0 100-4 2 2 0 000 4zm10 0a2 2 0 100-4 2 2 0 000 4z',
  stock: 'M4 20V10m6 10V4m6 16v-7m6 7V8',
  reportes: 'M5 4h10l4 4v12H5zM14 4v5h5M8 14l2 2 4-4',
  cotizaciones: 'M12 3v18m4-14H10a3 3 0 000 6h4a3 3 0 010 6H7',
  configuracion: 'M12 15a3 3 0 100-6 3 3 0 000 6zm7-3l2-1-1-3-2 .5-1.5-1.5L17 5l-3-1-1 2h-2l-1-2-3 1 .5 2L6 8.5 4 8l-1 3 2 1v0l-2 1 1 3 2-.5L7.5 17 7 19l3 1 1-2h2l1 2 3-1-.5-2 1.5-1.5 2 .5 1-3z',
  salir: 'M15 4h4v16h-4M10 8l-4 4 4 4m-4-4h12',
}

export default function Icono({ nombre }) {
  return (
    <svg className="icono" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={trazos[nombre]} />
    </svg>
  )
}
