"""Modelo inicial: productos, lotes, ítems de lote y ventas (avance de diciembre 2026).

Revision ID: 0001
Revises:
Create Date: 2026-12-15
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

tipo_producto = sa.Enum("carta", "sellado", name="tipoproducto")
estado_lote = sa.Enum("pedido", "en_transito", "recibido", name="estadolote")
canal = sa.Enum("web", "marketplace", "presencial", name="canal")


def upgrade() -> None:
    op.create_table(
        "productos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("tipo", tipo_producto, nullable=False),
        sa.Column("idioma", sa.String(10), nullable=False),
        sa.Column("expansion", sa.String(120), nullable=True),
        sa.Column("id_catalogo", sa.String(60), nullable=True, unique=True),
        sa.Column("imagen_url", sa.String(300), nullable=True),
    )
    op.create_table(
        "lotes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("proveedor", sa.String(120), nullable=False),
        sa.Column("fecha_compra", sa.Date(), nullable=False),
        sa.Column("estado", estado_lote, nullable=False),
        sa.Column("tipo_cambio", sa.Numeric(14, 4), nullable=False),
        sa.Column("costo_envio_usd", sa.Numeric(14, 2), nullable=False),
        sa.Column("impuestos_ars", sa.Numeric(14, 2), nullable=False),
        sa.Column("otros_gastos_ars", sa.Numeric(14, 2), nullable=False),
    )
    op.create_table(
        "items_lote",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lote_id", sa.Integer(), sa.ForeignKey("lotes.id"), nullable=False),
        sa.Column("producto_id", sa.Integer(), sa.ForeignKey("productos.id"), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("precio_unitario_usd", sa.Numeric(14, 2), nullable=False),
    )
    op.create_table(
        "ventas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("producto_id", sa.Integer(), sa.ForeignKey("productos.id"), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("precio_unitario_ars", sa.Numeric(14, 2), nullable=False),
        sa.Column("canal", canal, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ventas")
    op.drop_table("items_lote")
    op.drop_table("lotes")
    op.drop_table("productos")
    bind = op.get_bind()
    for tipo in (canal, estado_lote, tipo_producto):
        tipo.drop(bind, checkfirst=True)
