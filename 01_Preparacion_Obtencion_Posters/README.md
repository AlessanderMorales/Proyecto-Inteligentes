# Fase 1 — Preparación y Obtención de Pósters (DVD Rental)
### Proyecto: CNN + Transformer · Sistemas Inteligentes

Esta carpeta cubre la **Guía Paso a Paso** (`Guia_Obtencion_Posters.pdf`): construir el data
warehouse en esquema estrella desde la base relacional **DVD Rental**, ejecutar el **ETL** y
descargar los **pósters reales** desde la **API de TMDB**.

## Estructura
```
01_Preparacion_Obtencion_Posters/
├── Guia_Obtencion_Posters.pdf   # enunciado (PDF original)
├── config.py                    # configuración central (lee .env)
├── .env / .env.example          # credenciales (DB + TMDB)
├── requirements.txt
├── sql/
│   ├── 01_star_schema.sql        # DDL del esquema estrella (schema dw)
│   └── 02_etl_load.sql           # ETL relacional -> estrella
├── scripts/
│   ├── 02_etl.py                 # Paso 4: crea + puebla el DW
│   ├── 03_tmdb_api.py            # Paso 5: cliente TMDB
│   ├── 04_download_posters.py    # Paso 6: descarga de pósters
│   ├── 05_validate_dw.py         # Paso 7: validación
│   └── 06_export_for_notebook.py # Paso 8: export para la Fase 2
├── data/{raw,processed,posters}/
├── docs/reporte_semana1.md       # documentación + reflexión + checklist
└── logs/
```

## ✅ Estado actual (ya configurado en este equipo)
- **PostgreSQL 16.14** instalado (servicio `postgresql-x64-16`, puerto 5432, user `postgres`, pass `postgres`).
- Base **`dvdrental`** cargada con **Pagila** (mismo esquema mantenido; el host del sample original no era
  accesible). 100 % compatible: 1000 films, 599 clientes, 16 044 alquileres, 16 géneros.
- `.env` configurado · **ETL ejecutado** (dim_film=1000, fact_rental=16044) · **validación OK** ·
  **export OK** (`data/processed/films.csv`, `rentals.csv`).
- ⏳ **Pendiente:** descargar pósters — **tu red bloquea TMDB**; ejecútalo desde una red sin bloqueo
  (hotspot/VPN) o desde Colab.

## Cómo ejecutar (orden)
```powershell
pip install -r requirements.txt          # dependencias Python
python scripts/02_etl.py                 # data warehouse (estrella) + ETL
python scripts/03_tmdb_api.py            # probar conexión TMDB
python scripts/04_download_posters.py --limit 10   # prueba
python scripts/04_download_posters.py    # descarga completa (~1000)
python scripts/05_validate_dw.py         # validación
python scripts/06_export_for_notebook.py # export -> films.csv / rentals.csv (Fase 2)
```

## Entregables de la Semana 1
| # | Entregable | Dónde |
|---|-----------|-------|
| 1 | Data warehouse (esquema estrella) | `sql/01_star_schema.sql` |
| 2 | Pipeline ETL | `sql/02_etl_load.sql` + `scripts/02_etl.py` |
| 3 | Pósters (≥600) | `data/posters/*.jpg` |
| 4 | Metadata de pósters | `data/posters/poster_download_log.csv` |
| 5 | Documentación + reflexión | `docs/reporte_semana1.md` |
| 6 | Logs | `logs/*.log` |

> La carpeta `data/processed/` (films.csv, rentals.csv) alimenta la **Fase 2** (carpeta `02_Informe_Multimodal`).
