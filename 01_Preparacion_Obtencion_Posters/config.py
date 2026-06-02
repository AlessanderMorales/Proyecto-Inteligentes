"""Configuración central del proyecto (Semana 1 - DVD Rental).
Lee las variables sensibles desde el archivo .env (ver .env.example)."""
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Configuración de la base de datos relacional de origen (dvdrental)
# ---------------------------------------------------------------------------
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "dvdrental"),
    "user":     os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# Base de datos destino del Data Warehouse (esquema estrella)
DW_CONFIG = dict(DB_CONFIG)
DW_CONFIG["database"] = os.getenv("DW_NAME", "dvdrental_dw")

# ---------------------------------------------------------------------------
# Configuración de TMDB
# ---------------------------------------------------------------------------
TMDB_API_KEY        = os.getenv("TMDB_API_KEY", "")
TMDB_BASE_URL       = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/"   # se concatena con el tamaño, p.ej. w500

# ---------------------------------------------------------------------------
# Rutas de datos
# ---------------------------------------------------------------------------
DATA_RAW_PATH       = os.path.join(BASE_DIR, "data", "raw")
DATA_PROCESSED_PATH = os.path.join(BASE_DIR, "data", "processed")
POSTERS_PATH        = os.path.join(BASE_DIR, "data", "posters")
LOGS_PATH           = os.path.join(BASE_DIR, "logs")

# Crear directorios si no existen
for _p in (DATA_RAW_PATH, DATA_PROCESSED_PATH, POSTERS_PATH, LOGS_PATH):
    os.makedirs(_p, exist_ok=True)


def get_sqlalchemy_url(dw: bool = False) -> str:
    """Devuelve la URL SQLAlchemy para pandas.read_sql / to_sql.
    dw=True -> base del data warehouse; dw=False -> base relacional origen."""
    c = DW_CONFIG if dw else DB_CONFIG
    return (f"postgresql+psycopg2://{c['user']}:{c['password']}"
            f"@{c['host']}:{c['port']}/{c['database']}")
