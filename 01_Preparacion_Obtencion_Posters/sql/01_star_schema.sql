-- =====================================================================
-- Data Warehouse DVD Rental  -  Esquema en ESTRELLA (DDL)
-- El DW se crea como un schema "dw" DENTRO de la misma base dvdrental,
-- de modo que el ETL pueda hacer INSERT...SELECT sin acceso cross-database.
--
--   psql -U postgres -d dvdrental -f sql/01_star_schema.sql
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS dw;

DROP TABLE IF EXISTS dw.fact_rental  CASCADE;
DROP TABLE IF EXISTS dw.dim_film     CASCADE;
DROP TABLE IF EXISTS dw.dim_customer CASCADE;
DROP TABLE IF EXISTS dw.dim_store    CASCADE;
DROP TABLE IF EXISTS dw.dim_staff    CASCADE;
DROP TABLE IF EXISTS dw.dim_date     CASCADE;

-- ---------------------------------------------------------------------
-- DIMENSIÓN: Fecha
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_date (
    date_key     INTEGER     PRIMARY KEY,        -- formato AAAAMMDD
    full_date    DATE        NOT NULL,
    year         SMALLINT    NOT NULL,
    quarter      SMALLINT    NOT NULL,
    month        SMALLINT    NOT NULL,
    month_name   VARCHAR(15) NOT NULL,
    day          SMALLINT    NOT NULL,
    day_of_week  SMALLINT    NOT NULL,
    day_name     VARCHAR(15) NOT NULL,
    is_weekend   BOOLEAN     NOT NULL
);

-- ---------------------------------------------------------------------
-- DIMENSIÓN: Película (denormaliza categoría e idioma)
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_film (
    film_key         SERIAL       PRIMARY KEY,
    film_id          INTEGER      NOT NULL UNIQUE,   -- clave natural (origen)
    title            VARCHAR(255) NOT NULL,
    description      TEXT,                            -- sinopsis (para el Transformer)
    release_year     INTEGER,
    language         VARCHAR(40),
    category         VARCHAR(40),
    rating           VARCHAR(10),
    length_min       INTEGER,
    rental_rate      NUMERIC(5,2),
    rental_duration  INTEGER,
    replacement_cost NUMERIC(6,2),
    poster_path      VARCHAR(255),   -- se completa tras descargar pósters de TMDB
    tmdb_id          INTEGER
);

-- ---------------------------------------------------------------------
-- DIMENSIÓN: Cliente
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_customer (
    customer_key SERIAL      PRIMARY KEY,
    customer_id  INTEGER     NOT NULL UNIQUE,
    first_name   VARCHAR(60),
    last_name    VARCHAR(60),
    email        VARCHAR(120),
    city         VARCHAR(60),
    country      VARCHAR(60),
    active       BOOLEAN
);

-- ---------------------------------------------------------------------
-- DIMENSIÓN: Tienda
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_store (
    store_key SERIAL  PRIMARY KEY,
    store_id  INTEGER NOT NULL UNIQUE,
    city      VARCHAR(60),
    country   VARCHAR(60)
);

-- ---------------------------------------------------------------------
-- DIMENSIÓN: Empleado
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_staff (
    staff_key  SERIAL  PRIMARY KEY,
    staff_id   INTEGER NOT NULL UNIQUE,
    first_name VARCHAR(60),
    last_name  VARCHAR(60),
    store_id   INTEGER
);

-- ---------------------------------------------------------------------
-- TABLA DE HECHOS: Alquileres (grano = una línea de alquiler)
-- ---------------------------------------------------------------------
CREATE TABLE dw.fact_rental (
    rental_key       BIGSERIAL PRIMARY KEY,
    rental_id        INTEGER   NOT NULL,
    date_key         INTEGER   REFERENCES dw.dim_date(date_key),
    return_date_key  INTEGER   REFERENCES dw.dim_date(date_key),
    customer_key     INTEGER   REFERENCES dw.dim_customer(customer_key),
    film_key         INTEGER   REFERENCES dw.dim_film(film_key),
    store_key        INTEGER   REFERENCES dw.dim_store(store_key),
    staff_key        INTEGER   REFERENCES dw.dim_staff(staff_key),
    -- Medidas
    amount               NUMERIC(7,2) DEFAULT 0,
    rental_duration_days INTEGER,
    is_returned          BOOLEAN
);

CREATE INDEX idx_fact_film     ON dw.fact_rental(film_key);
CREATE INDEX idx_fact_customer ON dw.fact_rental(customer_key);
CREATE INDEX idx_fact_date     ON dw.fact_rental(date_key);
