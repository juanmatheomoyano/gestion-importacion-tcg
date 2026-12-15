"""Cliente de la API pública de Pokémon TCG (https://pokemontcg.io).

Se usa para buscar cartas y traer nombre, expansión e imagen al dar de alta un producto.
"""
from dataclasses import dataclass

import httpx

from ..config import POKEMONTCG_API_KEY, POKEMONTCG_API_URL


@dataclass(frozen=True)
class CartaCatalogo:
    id_catalogo: str
    nombre: str
    expansion: str | None
    numero: str | None
    imagen_url: str | None


class ErrorCatalogo(Exception):
    pass


def _mapear(carta: dict) -> CartaCatalogo:
    return CartaCatalogo(
        id_catalogo=carta["id"],
        nombre=carta["name"],
        expansion=(carta.get("set") or {}).get("name"),
        numero=carta.get("number"),
        imagen_url=(carta.get("images") or {}).get("small"),
    )


class ClienteCatalogo:
    def __init__(self, client: httpx.Client | None = None) -> None:
        headers = {"X-Api-Key": POKEMONTCG_API_KEY} if POKEMONTCG_API_KEY else {}
        self._client = client or httpx.Client(
            base_url=POKEMONTCG_API_URL, headers=headers, timeout=15
        )

    def buscar(self, nombre: str, limite: int = 20) -> list[CartaCatalogo]:
        consulta = nombre.replace('"', "").strip()
        # Sintaxis de la API: una palabra admite comodín (name:char*); varias van entre comillas.
        filtro = f'name:"{consulta}"' if " " in consulta else f"name:{consulta}*"
        try:
            resp = self._client.get("/cards", params={"q": filtro, "pageSize": limite})
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise ErrorCatalogo(f"No se pudo consultar el catálogo: {exc}") from exc
        return [_mapear(c) for c in resp.json().get("data", [])]

    def obtener(self, id_catalogo: str) -> CartaCatalogo:
        try:
            resp = self._client.get(f"/cards/{id_catalogo}")
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise ErrorCatalogo(f"No se pudo obtener la carta {id_catalogo}: {exc}") from exc
        return _mapear(resp.json()["data"])


def get_cliente_catalogo() -> ClienteCatalogo:
    return ClienteCatalogo()
