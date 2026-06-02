"""Paso 6 - Descarga masiva de pósters desde TMDB.
Para cada película de la tabla `film` busca su póster en TMDB y lo descarga
a data/posters/. Genera un CSV de metadata con el log de descargas y
actualiza dw.dim_film (poster_path, tmdb_id) si existe el esquema estrella.

Uso:
    python scripts/04_download_posters.py            # todas las películas
    python scripts/04_download_posters.py --limit 10 # prueba con 10
"""
import os
import sys
import time
import argparse
import importlib.util
import logging

import psycopg2
import pandas as pd
import requests
from tqdm import tqdm
from sqlalchemy import create_engine

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_CONFIG, POSTERS_PATH, TMDB_API_KEY, LOGS_PATH, get_sqlalchemy_url

# --- Importar TMDBClient desde 03_tmdb_api.py (nombre empieza por dígito) ---
_mod_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "03_tmdb_api.py")
_spec = importlib.util.spec_from_file_location("tmdb_api", _mod_path)
_tmdb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tmdb)
TMDBClient = _tmdb.TMDBClient
search_film_in_tmdb = _tmdb.search_film_in_tmdb

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(os.path.join(LOGS_PATH, "download_posters.log"), encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("posters")


def download_image(url, save_path):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        with open(save_path, "wb") as f:
            f.write(response.content)
        return True
    except Exception as e:
        log.warning("Error descargando %s: %s", url, e)
        return False


def get_poster_filename(film_id, title):
    safe_title = "".join(c if c.isalnum() else "_" for c in str(title))[:60]
    return f"{film_id:04d}_{safe_title}.jpg"


def download_posters_for_all_films(conn, limit=None):
    query = "SELECT film_id, title, release_year FROM film ORDER BY film_id"
    films = pd.read_sql(query, create_engine(get_sqlalchemy_url()))
    if limit:
        films = films.head(limit)
    log.info("Procesando %d películas...", len(films))

    client = TMDBClient(TMDB_API_KEY)
    results = []
    for _, row in tqdm(films.iterrows(), total=len(films)):
        film_id, title, year = row["film_id"], row["title"], row["release_year"]
        rec = {"film_id": film_id, "title": title, "poster_downloaded": False,
               "tmdb_id": None, "poster_path": None, "poster_file": None}

        # Saltar si ya existe el archivo (reanudable)
        existing = [f for f in os.listdir(POSTERS_PATH)
                    if f.startswith(f"{film_id:04d}_") and f.endswith(".jpg")]
        if existing:
            rec.update(poster_downloaded=True, poster_file=existing[0])
            results.append(rec)
            continue

        tmdb_movie = search_film_in_tmdb(client, title, year)
        if tmdb_movie:
            rec["tmdb_id"] = tmdb_movie.get("id")
            poster_path = tmdb_movie.get("poster_path")
            if poster_path:
                poster_url = client.get_poster_url(poster_path)
                filename = get_poster_filename(film_id, title)
                save_path = os.path.join(POSTERS_PATH, filename)
                if download_image(poster_url, save_path):
                    rec.update(poster_downloaded=True, poster_path=poster_path,
                               poster_file=filename)
        results.append(rec)
        time.sleep(0.1)

    results_df = pd.DataFrame(results)
    csv_path = os.path.join(POSTERS_PATH, "poster_download_log.csv")
    results_df.to_csv(csv_path, index=False)
    downloaded = int(results_df["poster_downloaded"].sum())
    log.info("Resumen: %d/%d pósters descargados -> %s",
             downloaded, len(results_df), csv_path)
    return results_df


def update_dim_film(conn, results_df):
    """Actualiza dw.dim_film con poster_path y tmdb_id (si existe el schema dw)."""
    try:
        with conn.cursor() as cur:
            for _, r in results_df.iterrows():
                if r["poster_downloaded"]:
                    cur.execute(
                        "UPDATE dw.dim_film SET poster_path=%s, tmdb_id=%s WHERE film_id=%s",
                        (r["poster_file"], r["tmdb_id"], int(r["film_id"])))
        conn.commit()
        log.info("dw.dim_film actualizado con rutas de pósters.")
    except Exception as e:
        conn.rollback()
        log.info("No se actualizó dw.dim_film (¿aún no creaste el esquema estrella?): %s", e)


def verify_downloaded_posters():
    jpg_files = [f for f in os.listdir(POSTERS_PATH) if f.endswith(".jpg")]
    log.info("Archivos .jpg en carpeta de pósters: %d", len(jpg_files))
    return len(jpg_files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None,
                    help="número máximo de películas a procesar (prueba)")
    args = ap.parse_args()

    if not TMDB_API_KEY:
        log.error("Falta TMDB_API_KEY en tu archivo .env")
        sys.exit(1)

    conn = psycopg2.connect(**DB_CONFIG)
    log.info("=== INICIANDO DESCARGA DE PÓSTERS ===")
    try:
        results = download_posters_for_all_films(conn, limit=args.limit)
        update_dim_film(conn, results)
        verify_downloaded_posters()
    finally:
        conn.close()
    log.info("=== PROCESO COMPLETADO ===")


if __name__ == "__main__":
    main()
