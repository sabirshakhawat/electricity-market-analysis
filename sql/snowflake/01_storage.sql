-- The named database and schema must be dedicated to this project. Each row
-- preserves the original EIA record as JSON alongside its logical key.
create table if not exists eia_retail_raw (
    period varchar not null,
    state_code varchar not null,
    sector_code varchar not null,
    state_name varchar not null,
    sector_name varchar not null,
    price varchar not null,
    sales varchar,
    revenue varchar,
    customers varchar,
    payload variant not null,
    loaded_at timestamp_ltz not null
);
