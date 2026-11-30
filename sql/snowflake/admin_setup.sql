-- Run these statements with an authorized administrator in the target account.
-- Review the object names and warehouse parameters before running this file.
-- Use an existing project warehouse if available. A running warehouse bills credits.
use role sysadmin;
create warehouse if not exists EIA_WH
    warehouse_size = 'XSMALL'
    auto_suspend = 60
    auto_resume = true
    initially_suspended = true
    statement_timeout_in_seconds = 120;
create database if not exists EIA_DB;
create schema if not exists EIA_DB.RETAIL;

use role securityadmin;
create role if not exists EIA_PIPELINE_ROLE;
grant role EIA_PIPELINE_ROLE to role SYSADMIN;

-- Supply only the base64 body of the RSA public key, without header/footer lines.
-- Review the placeholder and run the user enrollment separately.
-- create user EIA_PIPELINE_USER type = SERVICE
--     rsa_public_key = '<PUBLIC_KEY_BODY>'
--     default_role = EIA_PIPELINE_ROLE
--     default_warehouse = EIA_WH
--     default_namespace = 'EIA_DB.RETAIL';
-- grant role EIA_PIPELINE_ROLE to user EIA_PIPELINE_USER;

grant usage on warehouse EIA_WH to role EIA_PIPELINE_ROLE;
grant usage on database EIA_DB to role EIA_PIPELINE_ROLE;
grant usage on schema EIA_DB.RETAIL to role EIA_PIPELINE_ROLE;
grant create table, create view on schema EIA_DB.RETAIL to role EIA_PIPELINE_ROLE;
