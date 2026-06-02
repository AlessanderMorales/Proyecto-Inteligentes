-- =====================================================================
-- ETL: poblar el esquema estrella (dw.*) desde el esquema relacional (public.*)
--   psql -U postgres -d dvdrental -f sql/02_etl_load.sql
-- Es idempotente: vacía las tablas dw antes de recargar.
-- =====================================================================

TRUNCATE dw.fact_rental, dw.dim_film, dw.dim_customer,
         dw.dim_store, dw.dim_staff, dw.dim_date RESTART IDENTITY CASCADE;

-- ---------------------------------------------------------------------
-- dim_date : todas las fechas presentes en rental (alquiler y devolución)
-- ---------------------------------------------------------------------
INSERT INTO dw.dim_date (date_key, full_date, year, quarter, month,
                         month_name, day, day_of_week, day_name, is_weekend)
SELECT DISTINCT
    EXTRACT(YEAR FROM d)*10000 + EXTRACT(MONTH FROM d)*100 + EXTRACT(DAY FROM d) AS date_key,
    d::date,
    EXTRACT(YEAR    FROM d),
    EXTRACT(QUARTER FROM d),
    EXTRACT(MONTH   FROM d),
    TRIM(TO_CHAR(d, 'Month')),
    EXTRACT(DAY     FROM d),
    EXTRACT(DOW     FROM d),
    TRIM(TO_CHAR(d, 'Day')),
    EXTRACT(DOW FROM d) IN (0, 6)
FROM (
    SELECT rental_date::date AS d FROM rental WHERE rental_date IS NOT NULL
    UNION
    SELECT return_date::date AS d FROM rental WHERE return_date IS NOT NULL
) fechas;

-- ---------------------------------------------------------------------
-- dim_film : una fila por película (categoría e idioma denormalizados)
-- ---------------------------------------------------------------------
INSERT INTO dw.dim_film (film_id, title, description, release_year, language, category,
                         rating, length_min, rental_rate, rental_duration,
                         replacement_cost)
SELECT
    f.film_id, f.title, f.description, f.release_year,
    TRIM(l.name)          AS language,
    c.name                AS category,
    f.rating::text,
    f.length, f.rental_rate, f.rental_duration, f.replacement_cost
FROM film f
LEFT JOIN language     l  ON l.language_id = f.language_id
LEFT JOIN film_category fc ON fc.film_id   = f.film_id
LEFT JOIN category     c  ON c.category_id = fc.category_id;

-- ---------------------------------------------------------------------
-- dim_customer
-- ---------------------------------------------------------------------
INSERT INTO dw.dim_customer (customer_id, first_name, last_name, email,
                             city, country, active)
SELECT
    cu.customer_id, cu.first_name, cu.last_name, cu.email,
    ci.city, co.country, (cu.active = 1)
FROM customer cu
LEFT JOIN address a  ON a.address_id = cu.address_id
LEFT JOIN city    ci ON ci.city_id   = a.city_id
LEFT JOIN country co ON co.country_id = ci.country_id;

-- ---------------------------------------------------------------------
-- dim_store
-- ---------------------------------------------------------------------
INSERT INTO dw.dim_store (store_id, city, country)
SELECT
    s.store_id, ci.city, co.country
FROM store s
LEFT JOIN address a  ON a.address_id = s.address_id
LEFT JOIN city    ci ON ci.city_id   = a.city_id
LEFT JOIN country co ON co.country_id = ci.country_id;

-- ---------------------------------------------------------------------
-- dim_staff
-- ---------------------------------------------------------------------
INSERT INTO dw.dim_staff (staff_id, first_name, last_name, store_id)
SELECT staff_id, first_name, last_name, store_id
FROM staff;

-- ---------------------------------------------------------------------
-- fact_rental : grano = una línea de alquiler
--   amount = suma de pagos asociados a ese rental
--   film y store provienen de inventory
-- ---------------------------------------------------------------------
INSERT INTO dw.fact_rental (rental_id, date_key, return_date_key,
                            customer_key, film_key, store_key, staff_key,
                            amount, rental_duration_days, is_returned)
SELECT
    r.rental_id,
    EXTRACT(YEAR FROM r.rental_date)*10000 + EXTRACT(MONTH FROM r.rental_date)*100 + EXTRACT(DAY FROM r.rental_date),
    CASE WHEN r.return_date IS NOT NULL
         THEN EXTRACT(YEAR FROM r.return_date)*10000 + EXTRACT(MONTH FROM r.return_date)*100 + EXTRACT(DAY FROM r.return_date)
         END,
    dc.customer_key,
    df.film_key,
    ds.store_key,
    dst.staff_key,
    COALESCE(p.amount, 0),
    CASE WHEN r.return_date IS NOT NULL
         THEN EXTRACT(DAY FROM (r.return_date - r.rental_date))::int END,
    (r.return_date IS NOT NULL)
FROM rental r
JOIN inventory i        ON i.inventory_id = r.inventory_id
LEFT JOIN dw.dim_film df     ON df.film_id     = i.film_id
LEFT JOIN dw.dim_store ds    ON ds.store_id    = i.store_id
LEFT JOIN dw.dim_customer dc ON dc.customer_id = r.customer_id
LEFT JOIN dw.dim_staff dst   ON dst.staff_id   = r.staff_id
LEFT JOIN ( SELECT rental_id, SUM(amount) AS amount
            FROM payment GROUP BY rental_id ) p ON p.rental_id = r.rental_id;

-- Resumen
SELECT 'dim_date'     AS tabla, COUNT(*) FROM dw.dim_date
UNION ALL SELECT 'dim_film',     COUNT(*) FROM dw.dim_film
UNION ALL SELECT 'dim_customer', COUNT(*) FROM dw.dim_customer
UNION ALL SELECT 'dim_store',    COUNT(*) FROM dw.dim_store
UNION ALL SELECT 'dim_staff',    COUNT(*) FROM dw.dim_staff
UNION ALL SELECT 'fact_rental',  COUNT(*) FROM dw.fact_rental;
