"""Paso 4 - Implementación ETL.
Crea el esquema estrella (schema dw) y lo puebla desde el esquema relacional,
ejecutando los scripts SQL con psycopg2 (no requiere psql en el PATH).

Uso:
    python scripts/02_etl.py
"""
import os
import sys
import logging
import psycopg2

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_CONFIG, LOGS_PATH, BASE_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(os.path.join(LOGS_PATH, "etl.log"), encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("etl")

SQL_DIR = os.path.join(BASE_DIR, "sql")
SQL_FILES = ["01_star_schema.sql", "02_etl_load.sql"]


def run_sql_file(conn, path):
    log.info("Ejecutando %s ...", os.path.basename(path))
    with open(path, "r", encoding="utf-8") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
        # Si el último statement devolvió filas (resumen), mostrarlas
        try:
            rows = cur.fetchall()
            for r in rows:
                log.info("   %s", r)
        except psycopg2.ProgrammingError:
            pass
    conn.commit()


def main():
    log.info("=== INICIANDO ETL: relacional -> esquema estrella ===")
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        for fname in SQL_FILES:
            run_sql_file(conn, os.path.join(SQL_DIR, fname))
        log.info("=== ETL COMPLETADO CORRECTAMENTE ===")
    except Exception as e:
        conn.rollback()
        log.exception("ETL falló: %s", e)
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
