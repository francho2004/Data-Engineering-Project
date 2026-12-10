-- Runs once, when the postgres_dwh volume is created (docker-entrypoint-initdb.d).
-- Layers of the warehouse:
--   raw           files copied as text by `python -m load`
--   staging       typed and cleaned views (dbt)
--   intermediate  entity resolution and business rules (dbt)
--   mart          star schema: Fact_Book_Ratings and its dimensions (dbt)
create schema if not exists raw;
create schema if not exists staging;
create schema if not exists intermediate;
create schema if not exists mart;
