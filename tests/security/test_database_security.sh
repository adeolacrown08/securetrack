#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

cd "$PROJECT_ROOT"

case "${1:-}" in
    development)
        ENV_FILE=".env"
        COMPOSE_PROJECT="securetrack"
        EXPECTED_DB="securetrack"
        ;;
    testing)
        ENV_FILE=".env.test"
        COMPOSE_PROJECT="securetrack-test"
        EXPECTED_DB="securetrack_test"
        ;;
    *)
        echo "Usage: $0 {development|testing}" >&2
        exit 1
        ;;
esac

if [ "$#" -ne 1 ]; then
    echo "Exactly one environment must be specified." >&2
    exit 1
fi

if [ ! -f "$ENV_FILE" ]; then
    echo "Required environment file not found." >&2
    exit 1
fi

echo "Assessment environment: $1"
echo "Docker Compose project: $COMPOSE_PROJECT"
echo "Expected database: $EXPECTED_DB"

docker compose \
    --env-file "$ENV_FILE" \
    -p "$COMPOSE_PROJECT" \
    exec -T \
    -e "EXPECTED_DB=$EXPECTED_DB" \
    postgres sh -s <<'SCRIPT'

set -eu

admin_sql() {
    PGPASSWORD="$POSTGRES_PASSWORD" psql \
        -X -h 127.0.0.1 \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        -w -v ON_ERROR_STOP=1 "$@"
}

migration_sql() {
    PGPASSWORD="$POSTGRES_MIGRATION_PASSWORD" psql \
        -X -h 127.0.0.1 \
        -U "$POSTGRES_MIGRATION_USER" \
        -d "$POSTGRES_DB" \
        -w -v ON_ERROR_STOP=1 "$@"
}

app_sql() {
    PGPASSWORD="$POSTGRES_APP_PASSWORD" psql \
        -X -h 127.0.0.1 \
        -U "$POSTGRES_APP_USER" \
        -d "$POSTGRES_DB" \
        -w -v ON_ERROR_STOP=1 "$@"
}

passed=0

pass() {
    echo "PASS: $1"
    passed=$((passed + 1))
}

fail() {
    echo "FAIL: $1" >&2
    exit 1
}

assert_equal() {
    if [ "$1" = "$2" ]; then
        pass "$3"
    else
        fail "$3"
    fi
}

expect_denied() {
    description="$1"
    statement="$2"

    if output=$(app_sql \
        -v VERBOSITY=verbose \
        -c "$statement" 2>&1); then

        fail "$description: operation was permitted"

    elif printf '%s\n' "$output" | grep -q "42501"; then

        pass "$description"

    else
        printf '%s\n' "$output" >&2
        fail "$description: unexpected database error"
    fi
}

echo "=== SecureTrack Database Security Assessment ==="

# Verify the intended database before performing assessments.

[ "$POSTGRES_DB" = "$EXPECTED_DB" ] \
    || fail "Unexpected container database configuration"

assert_equal \
    "$(admin_sql -Atc "SELECT current_database();")" \
    "$EXPECTED_DB" \
    "Administrator database identity"

assert_equal \
    "$(migration_sql -Atc "
        SELECT current_user || '|' ||
               current_database() || '|' ||
               current_schema();
    ")" \
    "securetrack_migrator|$EXPECTED_DB|securetrack" \
    "Migration connection context"

assert_equal \
    "$(app_sql -Atc "
        SELECT current_user || '|' ||
               current_database() || '|' ||
               current_schema();
    ")" \
    "securetrack_app|$EXPECTED_DB|securetrack" \
    "Application connection context"

# Verify credential isolation.

[ "${#POSTGRES_PASSWORD}" -eq 64 ] \
    || fail "Administrator password length"

[ "${#POSTGRES_MIGRATION_PASSWORD}" -eq 64 ] \
    || fail "Migration password length"

[ "${#POSTGRES_APP_PASSWORD}" -eq 64 ] \
    || fail "Application password length"

[ "$POSTGRES_PASSWORD" != "$POSTGRES_MIGRATION_PASSWORD" ] \
    || fail "Duplicate credentials"

[ "$POSTGRES_PASSWORD" != "$POSTGRES_APP_PASSWORD" ] \
    || fail "Duplicate credentials"

[ "$POSTGRES_MIGRATION_PASSWORD" != "$POSTGRES_APP_PASSWORD" ] \
    || fail "Duplicate credentials"

pass "Credential length and uniqueness"

# Verify authentication configuration.

rule_count=$(admin_sql -Atc "
    SELECT count(*)
    FROM pg_hba_file_rules;
")

[ "$rule_count" -gt 0 ] \
    || fail "No authentication rules found"

pass "Authentication rules present"

assert_equal \
    "$(admin_sql -Atc "
        SELECT count(*)
        FROM pg_hba_file_rules
        WHERE auth_method IS DISTINCT FROM 'scram-sha-256'
           OR error IS NOT NULL;
    ")" \
    "0" \
    "Authentication policy"

assert_equal \
    "$(admin_sql -Atc "SHOW data_checksums;")" \
    "on" \
    "Data integrity checksums"

# Verify database identities.

assert_equal \
    "$(migration_sql -Atc "SELECT current_user;")" \
    "$POSTGRES_MIGRATION_USER" \
    "Migration identity"

assert_equal \
    "$(app_sql -Atc "SELECT current_user;")" \
    "$POSTGRES_APP_USER" \
    "Application identity"

# Verify restricted role attributes.

assert_equal \
    "$(admin_sql -Atc "
        SELECT count(*)
        FROM pg_roles
        WHERE rolname IN (
            'securetrack_app',
            'securetrack_migrator'
        )
        AND rolcanlogin
        AND NOT rolsuper
        AND NOT rolcreatedb
        AND NOT rolcreaterole
        AND NOT rolreplication
        AND NOT rolbypassrls;
    ")" \
    "2" \
    "Restricted role attributes"

# Create an isolated assessment table.

test_table="securetrack.rbac_test_$$"

migration_sql -c "
CREATE TABLE $test_table (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);
" >/dev/null

cleanup() {
    migration_sql \
        -c "DROP TABLE IF EXISTS $test_table;" \
        >/dev/null
}

trap cleanup EXIT

pass "Migration account table creation"

# Verify application CRUD permissions.

record_id=$(app_sql -Atq -c "
INSERT INTO $test_table (name)
VALUES ('Security assessment')
RETURNING id;
")

[ -n "$record_id" ] || fail "Application INSERT"

pass "Application INSERT"

assert_equal \
    "$(app_sql -Atc "
        SELECT name FROM $test_table
        WHERE id = $record_id;
    ")" \
    "Security assessment" \
    "Application SELECT"

app_sql -c "
UPDATE $test_table
SET name = 'Updated assessment'
WHERE id = $record_id;
" >/dev/null

assert_equal \
    "$(app_sql -Atc "
        SELECT name FROM $test_table
        WHERE id = $record_id;
    ")" \
    "Updated assessment" \
    "Application UPDATE"

app_sql -c "
DELETE FROM $test_table
WHERE id = $record_id;
" >/dev/null

assert_equal \
    "$(app_sql -Atc "
        SELECT count(*) FROM $test_table;
    ")" \
    "0" \
    "Application DELETE"

# Verify prohibited operations.

expect_denied \
    "Unauthorized CREATE TABLE rejected" \
    "BEGIN; CREATE TABLE securetrack.denied_$$ (id INTEGER); ROLLBACK;"

expect_denied \
    "Unauthorized ALTER TABLE rejected" \
    "BEGIN; ALTER TABLE $test_table ADD COLUMN denied TEXT; ROLLBACK;"

expect_denied \
    "Unauthorized DROP TABLE rejected" \
    "BEGIN; DROP TABLE $test_table; ROLLBACK;"

expect_denied \
    "Unauthorized TRUNCATE rejected" \
    "BEGIN; TRUNCATE TABLE $test_table; ROLLBACK;"

expect_denied \
    "Unauthorized role creation rejected" \
    "BEGIN; CREATE ROLE denied_role_$$ SUPERUSER; ROLLBACK;"

# Verify negative TCP authentication.

if output=$(PGPASSWORD="intentionally_invalid_password" \
    psql -X -h 127.0.0.1 \
    -U "$POSTGRES_APP_USER" \
    -d "$POSTGRES_DB" \
    -w -c "SELECT current_user;" 2>&1); then

    fail "Invalid password accepted"

elif printf '%s\n' "$output" |
    grep -q "password authentication failed"; then

    pass "Invalid TCP password rejected"

else
    fail "Unexpected TCP authentication error"
fi

# Verify negative local authentication.

unset PGPASSWORD
export PGPASSFILE=/nonexistent/pgpass

if output=$(psql -X -h /run/postgresql \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    -w -c "SELECT current_user;" 2>&1); then

    fail "Passwordless administrator access permitted"

elif printf '%s\n' "$output" |
    grep -q "no password supplied"; then

    pass "Passwordless local access rejected"

else
    fail "Unexpected local authentication error"
fi

echo
echo "========================================"
echo "Security tests passed: $passed"
echo "Database security assessment: PASS"
echo "========================================"

SCRIPT