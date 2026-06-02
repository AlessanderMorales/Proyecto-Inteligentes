# Fase 2 — Informe y Modelado Multimodal
### CNN + Transformer + GRU/LSTM · Sistemas Inteligentes

Esta carpeta contiene lo que pide el PDF `sistemas_inteligentes.pdf`: el **informe** y el
**notebook multimodal** (CNN sobre pósters + Transformer sobre sinopsis + GRU/LSTM sobre el
historial de alquileres). Consume los datos producidos en la **Fase 1** (carpeta `01_Preparacion_Obtencion_Posters`).

## Contenido
```
02_Informe_Multimodal/
├── sistemas_inteligentes.pdf          # enunciado (PDF original)
├── informe.pdf                        # informe de 2 páginas (teoría + resultados)
├── Modelo_Multimodal.ipynb           # notebook del pipeline trimodal
├── build_informe.py                   # regenera informe.pdf
└── build_notebook_dvdrental.py        # regenera el notebook
```

## Cómo ejecutar el notebook
El notebook necesita los datos de la Fase 1: `films.csv`, `rentals.csv` y la carpeta de pósters.

**Opción A — Google Colab (recomendado):**
1. Sube `Modelo_Multimodal.ipynb` a https://colab.research.google.com
2. Sube `films.csv` y `rentals.csv` (de `../01_Preparacion_Obtencion_Posters/data/processed/`)
   a una carpeta `data/processed/`, y los pósters a `data/posters/`.
3. Entorno de ejecución → GPU (T4) → **Ejecutar todo**.

**Opción B — Local:**
1. Copia aquí la carpeta `data/` de la Fase 1 (con `processed/` y `posters/`).
2. Reinicia el kernel y ejecuta todas las celdas.

## Regenerar entregables
```powershell
python build_informe.py             # -> informe.pdf
python build_notebook_dvdrental.py  # -> Modelo_Multimodal.ipynb
```

## Entregables (lo que pide el PDF)
| Entregable | Archivo |
|-----------|---------|
| Notebook con el pipeline CNN + Transformer + GRU/LSTM | `Modelo_Multimodal.ipynb` |
| Informe (teoría, ecuaciones, resultados) | `informe.pdf` |
| Embeddings + modelo + métricas | se generan en `artifacts/` al ejecutar el notebook |
