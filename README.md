# Proyecto: CNN + Transformer + GRU/LSTM sobre DVD Rental
### Sistemas Inteligentes — recomendador de películas multimodal

Proyecto unificado en **dos fases**, una por cada documento de la materia:

| Carpeta | Documento | Contenido |
|---------|-----------|-----------|
| **`01_Preparacion_Obtencion_Posters/`** | Guía Paso a Paso (obtención de pósters) | Data warehouse (esquema estrella) + ETL + descarga de pósters reales de TMDB |
| **`02_Informe_Multimodal/`** | `sistemas_inteligentes.pdf` | Notebook trimodal (CNN + Transformer + GRU/LSTM) + informe.pdf |

La Fase 1 produce los datos (pósters, `films.csv`, `rentals.csv`) que consume la Fase 2.

---

## 🔧 Instalación (una sola vez)

### 1. PostgreSQL  *(ya instalado en este equipo: v16, user `postgres`, pass `postgres`)*
Si fuera necesario reinstalarlo:
```powershell
winget install -e --id PostgreSQL.PostgreSQL.16 --override "--mode unattended --unattendedmodeui none --superpassword postgres --serverport 5432"
```

### 2. Base de datos DVD Rental  *(ya cargada como `dvdrental`)*
Si fuera necesario recargarla (se usa Pagila, esquema equivalente, en `01_.../data/raw/`):
```powershell
$env:PGPASSWORD="postgres"; $psql="C:\Program Files\PostgreSQL\16\bin\psql.exe"
& $psql -U postgres -c "CREATE DATABASE dvdrental;"
& $psql -U postgres -d dvdrental -f "01_Preparacion_Obtencion_Posters\data\raw\pagila-schema.sql"
& $psql -U postgres -d dvdrental -f "01_Preparacion_Obtencion_Posters\data\raw\pagila-data.sql"
```

### 3. Dependencias de Python
```powershell
# Fase 1 (ETL + pósters)
pip install -r 01_Preparacion_Obtencion_Posters\requirements.txt
# Fase 2 (deep learning) — en Colab ya vienen; en local:
pip install torch torchvision transformers scikit-learn pillow tqdm matplotlib pandas
```

> Nota: si `import torch` falla en Windows con `WinError 1114`, instala el
> **Visual C++ Redistributable** más reciente (https://aka.ms/vs/17/release/vc_redist.x64.exe).

---

## ▶️ Ejecución

### Fase 1 — preparación de datos (carpeta `01_...`)
```powershell
cd 01_Preparacion_Obtencion_Posters
python scripts/02_etl.py                 # data warehouse + ETL
python scripts/03_tmdb_api.py            # probar TMDB  (requiere TMDB_API_KEY en .env)
python scripts/04_download_posters.py    # descargar pósters
python scripts/05_validate_dw.py         # validar
python scripts/06_export_for_notebook.py # exportar films.csv / rentals.csv
```

### Fase 2 — modelado (carpeta `02_...`)
Ejecuta `Modelo_Multimodal.ipynb` en Google Colab (GPU) o en local,
con los datos de la Fase 1 disponibles. Ver `02_Informe_Multimodal/README.md`.

---

## ⚠️ Pendiente
La **descarga de pósters** (`04_download_posters.py`) requiere que tu red alcance la API de TMDB.
La red actual la bloquea → ejecútalo desde **otra red (hotspot/VPN)** o desde **Colab**.
Todo lo demás (PostgreSQL, base de datos, ETL, validación, export, informe, notebook) ya está listo.
