# Reporte — Semana 1
### Proyecto: CNN + Transformer sobre DVD Rental

**Estudiante:** _________________________  **Grupo:** ________  **Fecha:** ____________

---

## 1. Resumen del proceso
Durante la Semana 1 se preparó la infraestructura de datos para el proyecto multimodal:
se restauró la base relacional **dvdrental** en PostgreSQL, se diseñó e implementó un
**data warehouse en esquema estrella** (schema `dw`), se desarrolló el **pipeline ETL**
que carga las dimensiones y la tabla de hechos, y se integró la **API de TMDB** para
descargar los **pósters reales** de las películas, generando además el log de metadata.

## 2. Diseño del Data Warehouse (esquema estrella)
- **Tabla de hechos:** `dw.fact_rental` (grano = una línea de alquiler).
  - Medidas: `amount` (ingreso del alquiler), `rental_duration_days`, `is_returned`.
  - Claves foráneas a las 6 dimensiones.
- **Dimensiones:**
  - `dim_date` — calendario derivado de las fechas de alquiler/devolución.
  - `dim_film` — película con categoría e idioma denormalizados (+ `poster_path`, `tmdb_id`).
  - `dim_customer` — cliente con ciudad y país.
  - `dim_store` — tienda con ubicación.
  - `dim_staff` — empleado.

> Justificación: el grano de alquiler permite analizar ingresos y comportamiento por
> película, cliente, tienda, empleado y tiempo, que son los ejes de análisis del negocio.

## 3. Resultados de la ETL
_(Completar con la salida de `scripts/02_etl.py` y `05_validate_dw.py`)_

| Tabla | Filas cargadas |
|-------|----------------|
| dim_date | ____ |
| dim_film | ____ |
| dim_customer | ____ |
| dim_store | ____ |
| dim_staff | ____ |
| fact_rental | ____ |

## 4. Descarga de pósters (TMDB)
- Total de películas procesadas: ____
- Pósters descargados con éxito: ____  ( ____ %)
- Películas sin póster: ____
- Archivo de metadata: `data/posters/poster_download_log.csv`

---

## 5. Preguntas de reflexión

**1. ¿Cuáles fueron las principales dificultades al transformar el esquema relacional a estrella?**
La normalización del modelo OLTP obliga a múltiples *joins* (p. ej. `customer → address → city → country`)
para denormalizar las dimensiones; decidir el **grano** correcto de la tabla de hechos y
relacionar `rental` con `film` a través de `inventory`; y construir `dim_date` a partir de
fechas dispersas garantizando una sola fila por día.

**2. ¿Cómo se manejan los casos en que TMDB no encuentra una película por su título exacto?**
La búsqueda usa título + año; si no hay resultados se registra `poster_downloaded = False`
sin abortar el proceso. Estrategias adicionales: limpiar el título (quitar sufijos), reintentar
sin el año, usar coincidencia aproximada (*fuzzy matching*) o búsqueda en inglés, y dejar un
placeholder para las que no se encuentren.

**3. ¿Qué estrategias propone para optimizar la descarga masiva de pósters?**
Descargas **concurrentes** (hilos / `asyncio`) respetando el *rate limit* de TMDB; **caché y
reanudación** (no volver a bajar lo ya descargado — ya implementado); reintentos con *backoff*
exponencial; y persistir el `tmdb_id` para evitar volver a buscar.

**4. ¿Cuántas películas no lograron tener póster? ¿Cuáles fueron?**
_(Completar tras ejecutar: ver filas con `poster_downloaded = False` en
`poster_download_log.csv`.)_ Total sin póster: ____.

**5. ¿Qué mejoras implementaría en el pipeline ETL para la próxima semana?**
Cargas **incrementales** en lugar de *full refresh*; validaciones automáticas de calidad
(nulos, rangos, claves huérfanas); orquestación con un *scheduler* (p. ej. Airflow/Prefect);
y manejo de dimensiones de cambio lento (SCD) para clientes.

---

## 6. Checklist de finalización
- [ ] Instalación de PostgreSQL y DVD Rental
- [ ] Creación de estructura de carpetas
- [ ] Configuración de variables de entorno (.env)
- [ ] Conexión exitosa a base de datos
- [ ] Diseño del esquema estrella
- [ ] Implementación de ETL básico
- [ ] Obtención de API Key de TMDB
- [ ] Implementación de búsqueda en TMDB
- [ ] Descarga de pósters (mínimo 10 en prueba, ≥600 final)
- [ ] Verificación de integridad
- [ ] Documentación completada
