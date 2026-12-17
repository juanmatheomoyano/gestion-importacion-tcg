"""Usuarios, comisiones por canal, cotizaciones, stock mínimo y comisión de cada venta.

Revision ID: 0002
Revises: 0001
Create Date: 2027-01-05
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

rol = sa.Enum("admin", "vendedor", name="rol")
# El tipo "canal" ya existe desde la migración 0001; no se vuelve a crear.
canal = sa.Enum("web", "marketplace", "presencial", name="canal", create_type=False)


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(200), nullable=False, unique=True),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("clave_hash", sa.String(200), nullable=False),
        sa.Column("rol", rol, nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("creado", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "comisiones_canal",
        sa.Column("canal", canal, primary_key=True),
        sa.Column("comision", sa.Numeric(14, 4), nullable=False),
        sa.Column("costo_fijo_ars", sa.Numeric(14, 2), nullable=False),
    )
    op.create_table(
        "cotizaciones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("compra", sa.Numeric(14, 4), nullable=True),
        sa.Column("venta", sa.Numeric(14, 4), nullable=False),
        sa.Column("fuente", sa.String(60), nullable=False),
    )
    with op.batch_alter_table("productos") as tabla:
        tabla.add_column(sa.Column("stock_minimo", sa.Integer(), nullable=False, server_default="0"))
    with op.batch_alter_table("ventas") as tabla:
        tabla.add_column(sa.Column("comision_ars", sa.Numeric(14, 2), nullable=False, server_default="0"))
        tabla.add_column(sa.Column("anulada", sa.Boolean(), nullable=False, server_default=sa.false()))
        tabla.add_column(sa.Column("usuario_id", sa.Integer(), nullable=True))
        tabla.create_foreign_key("fk_ventas_usuario", "usuarios", ["usuario_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("ventas") as tabla:
        tabla.drop_constraint("fk_ventas_usuario", type_="foreignkey")
        tabla.drop_column("usuario_id")
        tabla.drop_column("anulada")
        tabla.drop_column("comision_ars")
    with op.batch_alter_table("productos") as tabla:
        tabla.drop_column("stock_minimo")
    op.drop_table("cotizaciones")
    op.drop_table("comisiones_canal")
    op.drop_table("usuarios")
    rol.drop(op.get_bind(), checkfirst=True)
