"""Paso 5 - Cliente de la API de TMDB.
Permite buscar películas por título/año y construir la URL del póster.

Prueba rápida:
    python scripts/03_tmdb_api.py
"""
import os
import sys
import time
import requests

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import TMDB_API_KEY, TMDB_BASE_URL, TMDB_IMAGE_BASE_URL


class TMDBClient:
    """Cliente para interactuar con la API de TMDB (con rate limiting básico)."""

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = TMDB_BASE_URL
        self.session = requests.Session()
        self.session.params = {"api_key": self.api_key, "language": "es-ES"}
        self.last_request_time = 0.0
        self.request_delay = 0.2          # ~5 req/s, dentro del límite de TMDB

    def _rate_limit(self):
        elapsed = time.time() - self.last_request_time
        if elapsed < self.request_delay:
            time.sleep(self.request_delay - elapsed)
        self.last_request_time = time.time()

    def search_movie(self, title, year=None):
        self._rate_limit()
        url = f"{self.base_url}/search/movie"
        params = {"query": title}
        if year:
            params["year"] = year
        try:
            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
        except requests.RequestException as e:
            print(f"Error en search_movie('{title}'): {e}")
        return None

    def get_movie_details(self, movie_id):
        self._rate_limit()
        url = f"{self.base_url}/movie/{movie_id}"
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
        except requests.RequestException as e:
            print(f"Error en get_movie_details({movie_id}): {e}")
        return None

    def get_poster_url(self, poster_path, size="w500"):
        if not poster_path:
            return None
        return f"{TMDB_IMAGE_BASE_URL}{size}{poster_path}"


def search_film_in_tmdb(client, film_title, release_year=None):
    """Busca la película y devuelve el primer resultado (o None)."""
    result = client.search_movie(film_title, release_year)
    if result and result.get("results"):
        return result["results"][0]
    return None


if __name__ == "__main__":
    if not TMDB_API_KEY:
        print("⚠  Falta TMDB_API_KEY en tu archivo .env")
        sys.exit(1)
    client = TMDBClient(TMDB_API_KEY)
    result = client.search_movie("The Matrix")
    if result and result.get("results"):
        m = result["results"][0]
        print("OK - encontrada:", m.get("title"), "| poster:",
              client.get_poster_url(m.get("poster_path")))
    else:
        print("Sin resultados (revisa tu API key).")
