-- Представления для подключения Yandex DataLens к PostgreSQL.
CREATE OR REPLACE VIEW dl_properties_by_city AS
SELECT city, property_type, status, COUNT(*) AS properties_count,
       ROUND(AVG(price), 2) AS average_price
FROM properties
GROUP BY city, property_type, status;

CREATE OR REPLACE VIEW dl_viewing_requests_by_status AS
SELECT status, COUNT(*) AS requests_count
FROM viewing_requests
GROUP BY status;

CREATE OR REPLACE VIEW dl_monthly_requests AS
SELECT DATE_TRUNC('month', created_at)::date AS month,
       COUNT(*) AS requests_count
FROM viewing_requests
GROUP BY DATE_TRUNC('month', created_at)
ORDER BY month;

CREATE OR REPLACE VIEW dl_catalog_summary AS
SELECT COUNT(*) AS total_properties,
       COUNT(*) FILTER (WHERE status = 'available') AS available_properties,
       ROUND(AVG(price), 2) AS average_price
FROM properties;
