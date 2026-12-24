#!/usr/bin/env bash

set -euo pipefail

echo "Initializing SecureTrack database security configuration..."

PGPASSWORD="$POSTGRES_PASSWORD" psql \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --no-password \
    --set=ON_ERROR_STOP=1 <<'SQL'

\getenv db_name POSTGRES_DB
\getenv migration_user POSTGRES_MIGRATION_USER
\getenv migration_password POSTGRES_MIGRATION_PASSWORD
\getenv app_user POSTGRES_APP_USER
\getenv app_password POSTGRES_APP_PASSWORD

BEGIN;

-- Create the database migration role.
CREATE ROLE :"migration_user"
    WITH LOGIN
    PASSWORD :'migration_password'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

-- Create the application runtime role.
CREATE ROLE :"app_user"
    WITH LOGIN
    PASSWORD :'app_password'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

-- Remove implicit database access.
REVOKE ALL ON DATABASE :"db_name" FROM PUBLIC;

GRANT CONNECT ON DATABASE :"db_name"
    TO :"migration_user", :"app_user";

-- Restrict the default public schema.
REVOKE ALL ON SCHEMA public FROM PUBLIC;

-- Create a dedicated application schema.
CREATE SCHEMA securetrack
    AUTHORIZATION :"migration_user";

GRANT USAGE ON SCHEMA securetrack
    TO :"app_user";

-- Configure default table privileges.
ALTER DEFAULT PRIVILEGES
    FOR ROLE :"migration_user"
    IN SCHEMA securetrack
    GRANT SELECT, INSERT, UPDATE, DELETE
    ON TABLES TO :"app_user";

-- Configure default sequence privileges.
ALTER DEFAULT PRIVILEGES
    FOR ROLE :"migration_user"
    IN SCHEMA securetrack
    GRANT USAGE, SELECT
    ON SEQUENCES TO :"app_user";

-- Configure schema resolution.
ALTER ROLE :"migration_user"
    IN DATABASE :"db_name"
    SET search_path TO securetrack;

ALTER ROLE :"app_user"
    IN DATABASE :"db_name"
    SET search_path TO securetrack;

COMMIT;

SQL

echo "SecureTrack database security initialization completed."