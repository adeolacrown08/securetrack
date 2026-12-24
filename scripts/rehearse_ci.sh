
#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"

fail() {
    echo "Preflight validation failed: $1" >&2
    exit 1
}

verify_docker_context() {
    local context
    local endpoint

    context="$(docker context show)" || return 1

    endpoint="$(docker context inspect "$context" \
        --format '{{.Endpoints.docker.Host}}')" || return 1

    if [ "$context" != "default" ] || \
        [ "$endpoint" != "unix:///var/run/docker.sock" ]; then
        echo "Unexpected Docker context or endpoint." >&2
        return 1
    fi

    echo "Docker context validation: PASS"
}

verify_database_infrastructure() {
    local project="$1"
    local expected_volume="$2"
    local expected_port="$3"
    local container="${project}-postgres-1"

    local actual_project
    local actual_service
    local actual_mount
    local actual_ports
    local actual_volume_project
    local actual_volume_label
    local actual_health

    actual_project="$(docker inspect "$container" \
        --format '{{index .Config.Labels "com.docker.compose.project"}}')" \
        || return 1

    actual_service="$(docker inspect "$container" \
        --format '{{index .Config.Labels "com.docker.compose.service"}}')" \
        || return 1

    actual_mount="$(docker inspect "$container" \
        --format '{{range .Mounts}}{{if eq .Type "volume"}}{{.Name}}|{{.Destination}}|{{.RW}}{{end}}{{end}}')" \
        || return 1

    actual_ports="$(docker inspect "$container" \
        --format '{{json .HostConfig.PortBindings}}')" \
        || return 1

    actual_volume_project="$(docker volume inspect "$expected_volume" \
        --format '{{index .Labels "com.docker.compose.project"}}')" \
        || return 1

    actual_volume_label="$(docker volume inspect "$expected_volume" \
        --format '{{index .Labels "com.docker.compose.volume"}}')" \
        || return 1

    actual_health="$(docker inspect "$container" \
        --format '{{.State.Health.Status}}')" \
        || return 1

    [ "$actual_project" = "$project" ] || return 1

    [ "$actual_service" = "postgres" ] || return 1

    [ "$actual_mount" = \
        "$expected_volume|/var/lib/postgresql/data|true" ] \
        || return 1

    [ "$actual_ports" = \
        "{\"5432/tcp\":[{\"HostIp\":\"127.0.0.1\",\"HostPort\":\"$expected_port\"}]}" ] \
        || return 1

    [ "$actual_volume_project" = "$project" ] || return 1

    [ "$actual_volume_label" = "postgres_data" ] || return 1

    [ "$actual_health" = "healthy" ] || return 1

    echo "Infrastructure identity ($project): PASS"
}

echo "=== Stage 0: Safety preflight ==="

# Verify required tooling.
for tool in git docker python3 flock tar stat mktemp; do
    command -v "$tool" >/dev/null 2>&1 \
        || fail "Required tool unavailable: $tool"
done

# Verify repository root.
GIT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" \
    || fail "Not a Git repository."

[ "$GIT_ROOT" = "$PROJECT_ROOT" ] \
    || fail "Unexpected repository root."

# Verify expected repository files.
for required_file in \
    compose.yaml \
    pyproject.toml \
    requirements-dev-lock.txt \
    .github/workflows/ci.yml \
    scripts/generate_test_env.py \
    scripts/wait_for_test_db.py \
    scripts/migrate_test_db.py \
    infrastructure/postgres/init/01-init.sh \
    tests/security/test_database_security.sh
do
    [ -f "$required_file" ] \
        || fail "Required file missing: $required_file"
done

# Validate the existing test credential file.
[ -f .env.test ] \
    || fail "Existing test environment not found."

[ ! -L .env.test ] \
    || fail "Test environment file must not be a symbolic link."

[ "$(stat -c '%a' .env.test)" = "600" ] \
    || fail "Unexpected test credential file permissions."

git check-ignore -q .env.test \
    || fail "Test credential file is not ignored by Git."

[ -z "$(git ls-files -- .env .env.test)" ] \
    || fail "Credential files are tracked by Git."

# Reject unexpected Compose overrides.
for override_file in \
    compose.override.yaml \
    compose.override.yml \
    docker-compose.override.yaml \
    docker-compose.override.yml
do
    [ ! -e "$override_file" ] \
        || fail "Unexpected Compose override: $override_file"
done

# Reject inherited configuration overrides.
if env | cut -d= -f1 \
    | grep -Eq '^(POSTGRES_|APP_|COMPOSE_|DOCKER_HOST$|DOCKER_CONTEXT$)'
then
    fail "Conflicting environment variables detected."
fi

# Prevent overlapping rehearsal executions.
LOCK_FILE="$(git rev-parse --absolute-git-dir)/securetrack-rehearsal.lock"

exec 9>"$LOCK_FILE"

flock -n 9 \
    || fail "Another rehearsal is already running."

echo "Execution lock acquired."

# Verify Docker availability.
docker info >/dev/null 2>&1 \
    || fail "Docker engine unavailable."

docker compose version >/dev/null 2>&1 \
    || fail "Docker Compose unavailable."

# Verify Docker execution target.
verify_docker_context \
    || fail "Docker context validation failed."

# Verify development infrastructure identity.
verify_database_infrastructure \
    securetrack \
    securetrack_postgres_data \
    5432 \
    || fail "Development infrastructure identity mismatch."

# Verify test infrastructure identity.
verify_database_infrastructure \
    securetrack-test \
    securetrack-test_postgres_data \
    5433 \
    || fail "Test infrastructure identity mismatch."

# Verify existing database volumes before infrastructure changes.
docker volume inspect securetrack_postgres_data \
    >/dev/null 2>&1 \
    || fail "Development database volume not found."

docker volume inspect securetrack-test_postgres_data \
    >/dev/null 2>&1 \
    || fail "Original test database volume not found."

# Verify the original test database configuration.
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    config --quiet \
    || fail "Invalid test Compose configuration."

# Verify authenticated database identity.
python3 -m scripts.wait_for_test_db \
    || fail "Original test database readiness failed."

echo "Repository validation: PASS"
echo "Credential protection: PASS"
echo "Database volume validation: PASS"
echo "Original test database readiness: PASS"
echo "Safety preflight: PASS"

TEMP_DIR="$(mktemp -d)"
REHEARSAL_VOLUME="securetrack_ci_rehearsal_$(basename "$TEMP_DIR")"
ORIGINAL_STOPPED=0
REHEARSAL_STARTED=0

if docker volume inspect "$REHEARSAL_VOLUME" \
    >/dev/null 2>&1; then
    rmdir -- "$TEMP_DIR"
    fail "Rehearsal volume already exists."
fi

cleanup() {
    local result=$?
    local cleanup_failed=0

    trap - EXIT
    set +e

    echo
    echo "=== Rehearsal cleanup ==="

    if [ "$REHEARSAL_STARTED" -eq 1 ]; then
        (
            cd "$TEMP_DIR"
            docker compose \
                --env-file .env.test \
                -p securetrack-test \
                down --remove-orphans
        ) || cleanup_failed=1

        if docker volume inspect "$REHEARSAL_VOLUME" \
            >/dev/null 2>&1; then
            docker volume rm "$REHEARSAL_VOLUME" \
                || cleanup_failed=1
        fi
    fi

    if [ "$ORIGINAL_STOPPED" -eq 1 ]; then
        (
            cd "$PROJECT_ROOT" || exit 1

            docker compose \
                --env-file .env.test \
                -p securetrack-test \
                up -d --wait --wait-timeout 120 \
                || exit 1

            python3 -m scripts.wait_for_test_db \
                || exit 1

            docker volume inspect \
                securetrack-test_postgres_data \
                >/dev/null \
                || exit 1

            verify_docker_context \
                || exit 1

            verify_database_infrastructure \
                securetrack \
                securetrack_postgres_data \
                5432 \
                || exit 1

            verify_database_infrastructure \
                securetrack-test \
                securetrack-test_postgres_data \
                5433 \
                || exit 1
            echo "Original test environment restoration: PASS"
        ) || cleanup_failed=1
    fi

    if [ "$cleanup_failed" -eq 0 ]; then
        rm -rf -- "$TEMP_DIR"
        echo "Rehearsal cleanup: PASS"
    else
        echo "Cleanup requires manual inspection." >&2
        echo "Temporary workspace: $TEMP_DIR" >&2
        result=1
    fi

    exit "$result"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "=== Stage 1: Prepare temporary workspace ==="

git ls-files --cached --others --exclude-standard -z \
    | tar --null -T - -cf - \
    | tar -xf - -C "$TEMP_DIR"

test ! -e "$TEMP_DIR/.env"
test ! -e "$TEMP_DIR/.env.test"

cd "$TEMP_DIR"

git init -q

echo "Temporary workspace: $TEMP_DIR"

echo "=== Stage 2: Install verified dependencies ==="

python3 -m venv .venv

source .venv/bin/activate

python -m pip install \
    --require-hashes \
    -r requirements-dev-lock.txt

python -m pip check

echo "=== Stage 3: Validate repository quality ==="

ruff check .
ruff format --check .

bash -n infrastructure/postgres/init/01-init.sh
bash -n tests/security/test_database_security.sh

echo "=== Stage 4: Generate temporary credentials ==="

python -m scripts.generate_test_env

test "$(stat -c '%a' .env.test)" = "600"

git check-ignore -q .env.test

test -z "$(git ls-files -- .env.test)"

echo "=== Stage 5: Configure isolated rehearsal volume ==="

cat > compose.override.yaml <<EOF
volumes:
  postgres_data:
    name: $REHEARSAL_VOLUME
EOF

docker compose \
    --env-file .env.test \
    -p securetrack-test \
    config --quiet

echo "=== Stage 6: Release existing test database port ==="

cd "$PROJECT_ROOT"

# Revalidate infrastructure immediately before shutdown.
verify_docker_context \
    || fail "Docker context changed during rehearsal."

verify_database_infrastructure \
    securetrack \
    securetrack_postgres_data \
    5432 \
    || fail "Development infrastructure changed."

verify_database_infrastructure \
    securetrack-test \
    securetrack-test_postgres_data \
    5433 \
    || fail "Test infrastructure changed."

ORIGINAL_STOPPED=1

docker compose \
    --env-file .env.test \
    -p securetrack-test \
    down

docker volume inspect securetrack-test_postgres_data \
    >/dev/null

echo "Original test database volume preserved."

echo "=== Stage 7: Provision fresh test database ==="

cd "$TEMP_DIR"

REHEARSAL_STARTED=1

docker compose \
    --env-file .env.test \
    -p securetrack-test \
    up -d --wait --wait-timeout 120

echo "=== Stage 8: Verify authenticated readiness ==="

python -m scripts.wait_for_test_db

echo "=== Stage 9: Apply database migrations ==="

python -m scripts.migrate_test_db

echo "=== Stage 10: Execute database security assessment ==="

bash tests/security/test_database_security.sh testing

echo "=== Stage 11: Execute automated regression tests ==="

python -m pytest \
    --cov=app \
    --cov-branch \
    --cov-report=term-missing \
    --cov-report=xml \
    --cov-fail-under=90

echo "=== Stage 12: Verify database cleanup ==="

asset_count=$(docker compose \
    --env-file .env.test \
    -p securetrack-test \
    exec -T postgres sh -c '
        PGPASSWORD="$POSTGRES_APP_PASSWORD" psql \
            -X \
            -h 127.0.0.1 \
            -U "$POSTGRES_APP_USER" \
            -d "$POSTGRES_DB" \
            -w \
            -v ON_ERROR_STOP=1 \
            -Atc "SELECT COUNT(*) FROM securetrack.assets;"
    ')

test "$asset_count" = "0"

test -s coverage.xml

echo "Test database cleanup: PASS"
echo "Coverage artifact generation: PASS"

echo
echo "========================================"
echo "Local CI rehearsal: PASS"
echo "========================================"
