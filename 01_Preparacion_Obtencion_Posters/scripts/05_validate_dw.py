"""Paso 7 - Validación de integridad de datos.
Verifica el esquema relacional de origen y, si existe, el esquema estrella (dw).

Uso:
    python scripts/05_validate_dw.py
"""
import os
import sys
import logging
import pandas as pd
from sqlalchemy import create_engine

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import POSTERS_PATH, LOGS_PATH, get_sqlalchemy_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(os.path.join(LOGS_PATH, "validate.log"), encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("validate")

# Validaciones sobre el esquema relacional de origen
RELACIONAL = [
    {"name": "Cantidad de películas", "query": "SELECT COUNT(*) FROM film",     "min": 600,   "max": 1200},
    {"name": "Cantidad de clientes",  "query": "SELECT COUNT(*) FROM customer", "min": 500,   "max": 700},
    {"name": "Cantidad de alquileres","query": "SELECT COUNT(*) FROM rental",   "min": 10000, "max": 20000},
    {"name": "Ingreso total",         "query": "SELECT SUM(amount) FROM payment","min": 60000, "max": 80000},
]

# Validaciones sobre el esquema estrella (si existe)
ESTRELLA = [
    {"name": "dw.dim_film",    "query": "SELECT COUNT(*) FROM dw.dim_film",    "min": 600,   "max": 1200},
    {"name": "dw.fact_rental", "query": "SELECT COUNT(*) FROM dw.fact_rental", "min": 10000, "max": 20000},
    {"name": "Ingreso DW",     "query": "SELECT SUM(amount) FROM dw.fact_rental", "min": 60000, "max": 80000},
]


def run_validations(engine, checks, titulo):
    log.info("=== %s ===", titulo)
    ok = True
    for v in checks:
        try:
            value = pd.read_sql(v["query"], engine).iloc[0, 0]
            status = "OK" if (v["min"] <= float(value) <= v["max"]) else "FALLO"
            ok = ok and status == "OK"
            log.info("%-26s: %s  [%s]  (esperado %s..%s)",
                     v["name"], value, status, v["min"], v["max"])
        except Exception as e:
            log.warning("%-26s: no disponible (%s)", v["name"], str(e).splitlines()[0])
    return ok


def validate_posters():
    if not os.path.isdir(POSTERS_PATH):
        return
    jpgs = [f for f in os.listdir(POSTERS_PATH) if f.endswith(".jpg")]
    log.info("Pósters descargados: %d  [%s]", len(jpgs),
             "OK" if len(jpgs) >= 600 else "INCOMPLETO (<600)")


def main():
    engine = create_engine(get_sqlalchemy_url())
    try:
        run_validations(engine, RELACIONAL, "VALIDACIONES ESQUEMA RELACIONAL")
        run_validations(engine, ESTRELLA, "VALIDACIONES ESQUEMA ESTRELLA (dw)")
        validate_posters()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
