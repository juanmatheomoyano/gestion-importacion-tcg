import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tcg.db")
POKEMONTCG_API_URL = os.getenv("POKEMONTCG_API_URL", "https://api.pokemontcg.io/v2")
POKEMONTCG_API_KEY = os.getenv("POKEMONTCG_API_KEY", "")
