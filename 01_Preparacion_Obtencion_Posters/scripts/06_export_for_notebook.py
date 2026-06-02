"""Paso 8 (puente) - Exportar datos del Data Warehouse para el notebook multimodal.

Genera en data/processed/:
  - films.csv    : una fila por película (con sinopsis, género real y ruta de póster)
  - rentals.csv  : historial real de alquileres (cliente, película, fecha, género)
                   -> usado para las secuencias del módulo GRU/LSTM

Estos dos CSV + la carpeta data/posters/ son la entrada del notebook
proyecto_multimodal_dvdrental.ipynb (fase de modelado).

Uso:
    python scripts/06_export_for_notebook.py
"""
import os
import sys
import logging
import pandas as pd
from sqlalchemy import create_engine

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATA_PROCESSED_PATH, LOGS_PATH, get_sqlalchemy_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(os.path.join(LOGS_PATH, "export.log"), encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("export")

FILMS_SQL = """
SELECT film_id, title, description, release_year,
       category, rating, language, poster_path AS poster_file, tmdb_id
FROM dw.dim_film
ORDER BY film_id
"""

RENTALS_SQL = """
SELECT dc.customer_id, df.film_id, df.category, dd.full_date AS rental_date
FROM dw.fact_rental fr
JOIN dw.dim_customer dc ON dc.customer_key = fr.customer_key
JOIN dw.dim_film     df ON df.film_key     = fr.film_key
JOIN dw.dim_date     dd ON dd.date_key     = fr.date_key
WHERE df.category IS NOT NULL
ORDER BY dc.customer_id, dd.full_date
"""


def main():
    engine = create_engine(get_sqlalchemy_url())
    try:
        films = pd.read_sql(FILMS_SQL, engine)
        rentals = pd.read_sql(RENTALS_SQL, engine)
    finally:
        engine.dispose()

    films_path = os.path.join(DATA_PROCESSED_PATH, "films.csv")
    rentals_path = os.path.join(DATA_PROCESSED_PATH, "rentals.csv")
    films.to_csv(films_path, index=False)
    rentals.to_csv(rentals_path, index=False)

    con_poster = films["poster_file"].notna().sum()
    log.info("films.csv   : %d películas (%d con póster)  -> %s", len(films), con_poster, films_path)
    log.info("rentals.csv : %d alquileres, %d clientes    -> %s",
             len(rentals), rentals["customer_id"].nunique(), rentals_path)
    log.info("Géneros reales: %s", sorted(films["category"].dropna().unique().tolist()))
    log.info("Export listo para el notebook multimodal.")


if __name__ == "__main__":
    main()
