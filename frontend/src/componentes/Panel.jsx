// Contenedor de un bloque del tablero: título, subtítulo opcional y acciones a la derecha.
export default function Panel({ titulo, subtitulo, acciones, children, ancho = 1, className = '' }) {
  return (
    <section className={`panel ancho-${ancho} ${className}`}>
      {(titulo || acciones) && (
        <header className="panel-encabezado">
          <div>
            {titulo && <h2>{titulo}</h2>}
            {subtitulo && <p>{subtitulo}</p>}
          </div>
          {acciones && <div className="panel-acciones">{acciones}</div>}
        </header>
      )}
      {children}
    </section>
  )
}
