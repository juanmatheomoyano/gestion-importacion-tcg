"""Las migraciones de Alembic tienen que dejar la base igual que el modelo de la aplicación."""
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app.database import Base

BACKEND = Path(__file__).resolve().parents[1]


def _config(url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migraciones"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def test_upgrade_coincide_con_el_modelo(tmp_path):
    url = f"sqlite:///{tmp_path / 'mig.db'}"
    command.upgrade(_config(url), "head")
    engine = create_engine(url)
    with engine.connect() as conexion:
        diferencias = compare_metadata(MigrationContext.configure(conexion), Base.metadata)
    assert diferencias == []


def test_downgrade_y_upgrade(tmp_path):
    url = f"sqlite:///{tmp_path / 'mig.db'}"
    cfg = _config(url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0001")
    tablas = set(inspect(create_engine(url)).get_table_names())
    assert "usuarios" not in tablas and "ventas" in tablas
    command.upgrade(cfg, "head")
    assert "usuarios" in set(inspect(create_engine(url)).get_table_names())
