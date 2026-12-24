
# SecureTrack Testing Strategy

## 1. Purpose and Scope

This document describes the automated testing architecture,
security validation methodology, environment isolation,
coverage requirements, and regression prevention mechanisms
implemented for SecureTrack.

The testing strategy validates application functionality,
database authorization, data integrity, transaction management,
configuration security, and exception handling.

## 2. Testing Objectives

- Verify expected application functionality.
- Detect application and infrastructure regressions.
- Validate database security boundaries.
- Verify rejection of unauthorized database operations.
- Enforce database integrity independently of API validation.
- Validate transaction rollback behavior.
- Prevent test operations from modifying development data.
- Verify sanitized error responses and logging.
- Enforce measurable application coverage requirements.
- Support reproducible local and CI execution.

## 3. Testing Architecture

```mermaid
flowchart TD
    A[Pytest] --> B[API Tests]
    A --> C[Service Tests]
    A --> D[Configuration Tests]
    A --> E[Database Security Tests]

    B --> F[FastAPI TestClient]
    F --> G[Dependency Override]
    G --> H[Isolated SQLAlchemy Session]

    C --> H
    E --> I[Direct SQL Connections]
    H --> J[Test PostgreSQL Database]
    I --> J

    K[Standalone Security Assessment] --> J
    L[Coverage.py] --> M[Coverage Quality Gate]
    A --> L
```

The testing architecture combines application-level
validation with direct database security assessments.

Database integration tests execute against PostgreSQL
rather than substituting an in-memory database with
different authorization and data type behavior.

Selected exception and transaction failure scenarios
use controlled fault injection.

## 4. Testing Categories

### 4.1. Functional API Testing

Functional tests validate the externally observable
behavior of the asset inventory API.

Test scenarios include:

- Successful asset registration.
- Asset inventory retrieval.
- Individual asset retrieval.
- Retrieval of nonexistent assets.
- Invalid asset identifier handling.
- Server-generated UUIDs and timestamps.
- Invalid asset classification rejection.
- Invalid IP address rejection.
- Required field enforcement.
- Unexpected field rejection.
- Field length restrictions.

Invalid requests must not introduce unintended database
records.

### 4.2. Database Authorization Testing

Database authorization tests validate effective PostgreSQL
privileges using the restricted application identity.

The assessment combines privilege inspection with active
attempts to execute unauthorized SQL operations.

| Operation | Expected Result |
|---|---|
| SELECT application records | Allowed |
| INSERT application records | Allowed |
| UPDATE application records | Allowed |
| DELETE application records | Allowed |
| CREATE TABLE | Denied |
| ALTER TABLE | Denied |
| DROP TABLE | Denied |
| TRUNCATE TABLE | Denied |
| CREATE ROLE | Denied |
| Access migration metadata | Denied |

Unauthorized operations are expected to return PostgreSQL
SQLSTATE 42501, indicating insufficient privilege.

Checking the expected SQLSTATE prevents unrelated SQL
failures from being incorrectly interpreted as successful
authorization enforcement.

### 4.3. Database Integrity Testing

Database integrity tests bypass the application API and
execute SQL directly against PostgreSQL.

This verifies that database constraints remain effective
even when application input validation is bypassed.

Test scenarios include:

- Invalid asset classifications.
- Invalid environment classifications.
- Invalid criticality classifications.
- Invalid name and owner lengths.
- Missing required database attributes.
- Duplicate primary keys.
- Malformed IP addresses.
- IPv4 and IPv6 network ranges.
- Valid IPv4 and IPv6 host addresses.
- Nullable IP address handling.
- Valid application data manipulation.

### 4.4. Configuration Security Testing

Configuration tests validate:

- Application and migration settings separation.
- Database connection URL construction.
- Credential masking during ordinary object representation.
- Required credential enforcement.
- Database port validation.
- Application environment validation.
- Settings cache behavior.

Credential masking reduces accidental disclosure but
does not prevent privileged access to secret values.

### 4.5. Database Session Testing

Database session tests validate:

- SQLAlchemy engine configuration.
- Connection pool configuration.
- Session factory configuration.
- Expected database connection identity.
- Session closure.
- Connection return to the pool.
- Transaction rollback following exceptions.

The current tests do not establish connection pool
performance under concurrent production workloads.

### 4.6. Transaction Failure Testing

Controlled fault injection validates application rollback
behavior when database operations fail.

Failure scenarios include:

- Session flush failure.
- Session refresh failure.
- Session commit invocation failure.

The tests verify that rollback is invoked and that
uncommitted asset records do not remain in the database.

The simulated commit failure occurs before a successful
database commit. Ambiguous commit outcomes are not covered.

### 4.7. Exception Handling Testing

Exception handling tests simulate database failures and
verify sanitized HTTP responses.

| Failure | Expected HTTP Status |
|---|---|
| Unique constraint violation | 409 |
| Other integrity violation | 500 |
| Database operational error | 503 |
| Database timeout | 503 |
| Unexpected SQLAlchemy error | 500 |

Tests also verify that deliberately introduced sensitive
exception details are absent from the client response
and application database error logs.

### 4.8. System Endpoint Testing

System tests validate the application information and
health endpoints.

The health endpoint represents application liveness,
not authenticated database readiness.

## 5. Test Environment Isolation

Development and testing use independent PostgreSQL
databases, credentials, Compose projects, and volumes.

| Component | Development | Testing |
|---|---|---|
| Database | securetrack | securetrack_test |
| Host | 127.0.0.1 | 127.0.0.1 |
| Port | 5432 | 5433 |
| Environment file | .env | .env.test |
| Compose project | securetrack | securetrack-test |
| Volume | securetrack_postgres_data | securetrack-test_postgres_data |

The test configuration validates the expected database
name, connection identity, host, port, and application
environment before executing database tests.

The test suite rejects conflicting database configuration
environment variables.

The test database must contain no asset records when
the test engine fixture initializes.

These safeguards reduce the risk of accidentally executing
automated tests against development data.

## 6. Test Fixture Architecture

Pytest fixtures manage configuration, database connections,
transaction boundaries, and FastAPI dependency overrides.

| Fixture | Scope | Responsibility |
|---|---|---|
| test_settings | Session | Validate isolated test configuration |
| test_engine | Session | Create and validate test database engine |
| db_session | Function | Provide transaction-isolated database session |
| client | Function | Override application database dependency |
| valid_asset | Function | Provide valid synthetic asset data |

The test engine uses NullPool to avoid retaining database
connections between independent test operations.

Selected database session tests separately exercise the
application's actual connection pooling configuration.

## 7. Transaction-Based Test Isolation

API integration tests use an external database transaction
and SQLAlchemy savepoints.

```mermaid
flowchart TD
    A[Begin External Transaction] --> B[Create Test Session]
    B --> C[Create Savepoint]
    C --> D[Execute API Operation]
    D --> E[Application Commit]
    E --> F[Release Savepoint]
    F --> G[Complete Assertions]
    G --> H[Close Session]
    H --> I[Rollback External Transaction]
    I --> J[Remove Test Changes]
```

The SQLAlchemy session uses the create_savepoint
transaction joining mode.

Application commit operations can complete within the
test session without committing the enclosing external
database transaction.

At test completion, the external transaction is rolled
back to remove test records.

Direct database tests use explicit transaction management
and rollback where appropriate.

An independent database query verifies that no asset
records remain after the complete CI test execution.

## 8. Standalone Database Security Assessment

The standalone Bash security assessment validates the
provisioned PostgreSQL security configuration independently
of the application API.

The assessment covers:

- Database connection identities.
- Credential length and uniqueness.
- Authentication rule presence.
- SCRAM-SHA-256 authentication policy.
- PostgreSQL data page checksums.
- Restricted database role attributes.
- Migration account table creation.
- Application data manipulation privileges.
- Unauthorized schema modification rejection.
- Unauthorized role creation rejection.
- Invalid password rejection.
- Passwordless local authentication rejection.

The script creates a temporary assessment table and
removes it after execution.

The assessment supports explicit development and testing
environment selection.

```bash
bash tests/security/test_database_security.sh development

bash tests/security/test_database_security.sh testing
```

A failed assertion returns a nonzero exit code.

The current expanded assessment contains 22 checks.

Some standalone assessment checks overlap with the
Pytest database authorization and integrity tests.

## 9. Test Execution Procedures

### 9.1. Prerequisites

Activate the Python virtual environment and install
the verified development dependencies.

```bash
source .venv/bin/activate

python -m pip install \
    --require-hashes \
    -r requirements-dev-lock.txt
```

### 9.2. Generate Test Credentials

Execute only if .env.test does not already exist.

```bash
python -m scripts.generate_test_env
```

The generator refuses to overwrite an existing file.

### 9.3. Provision the Test Database

```bash
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    up -d --wait
```

### 9.4. Verify Readiness and Migrations

```bash
python -m scripts.wait_for_test_db

python -m scripts.migrate_test_db
```

### 9.5. Execute the Complete Test Suite

```bash
python -m pytest
```

### 9.6. Execute Individual Test Modules

```bash
python -m pytest tests/test_database_authorization.py -v

python -m pytest tests/test_database_integrity.py -v

python -m pytest tests/test_exceptions.py -v

python -m pytest tests/test_asset_service.py -v
```

Targeted execution supports troubleshooting without
requiring the complete regression suite for every
development change.

### 9.7. Execute a Specific Test

```bash
python -m pytest tests/test_assets.py -k "create" -v
```

The -k option selects tests using name expressions.

### 9.8. Execute Tests with Coverage

```bash
python -m pytest \
    --cov=app \
    --cov-branch \
    --cov-report=term-missing \
    --cov-report=xml \
    --cov-fail-under=90
```

## 10. Coverage Strategy

Coverage.py measures executable application statements
and branch execution.

The configured coverage threshold is 90%.

Coverage enforcement causes the test command to fail
when the measured coverage falls below this threshold.

| Coverage Metric | Verified Result |
|---|---:|
| Application statements | 201 |
| Covered statements | 201 |
| Missing statements | 0 |
| Application branches | 6 |
| Covered branches | 6 |
| Statement coverage | 100% |
| Branch coverage | 100% |
| Minimum required coverage | 90% |

Coverage measurement is restricted to the app directory.

The current measurement does not establish coverage of
all migration scripts, infrastructure configurations,
automation scripts, or security assessment logic.

High coverage indicates code execution during testing.
It does not establish correctness under every possible
input, operating condition, or attack scenario.

## 11. Verified Test Baseline

The following baseline was verified during the fresh
local CI rehearsal on December 23, 2026.

| Test Module | Passed | Failed |
|---|---:|---:|
| test_asset_service.py | 3 | 0 |
| test_assets.py | 16 | 0 |
| test_config.py | 10 | 0 |
| test_database_authorization.py | 29 | 0 |
| test_database_integrity.py | 22 | 0 |
| test_database_session.py | 5 | 0 |
| test_exceptions.py | 5 | 0 |
| test_system.py | 2 | 0 |
| Total | 92 | 0 |

Additional execution results:

| Assessment | Result |
|---|---|
| Standalone database security assessment | 22 of 22 passed |
| Application coverage | 100% |
| Regression test execution time | 7.26 seconds |
| Dependency compatibility | Passed |
| Ruff linting | Passed |
| Code formatting | Passed |
| Schema drift detection | No new upgrade operations |
| Test database cleanup | Passed |
| Local CI rehearsal | Passed |
| Original environment restoration | Passed |

Execution time represents the observed local rehearsal
and is not a guaranteed performance benchmark.

One Starlette TestClient dependency deprecation warning
was reported.

## 12. Continuous Integration Quality Gates

The GitHub Actions workflow is configured to enforce:

- Verified dependency installation.
- Dependency compatibility.
- Repository linting and formatting.
- Database security script syntax validation.
- Authenticated database readiness.
- Database migration execution.
- Schema drift detection.
- Standalone database security assessment.
- Automated regression testing.
- Minimum application coverage of 90%.
- Test database cleanup verification.

The protected main branch requires successful completion
of the Code Quality and Tests status check.

A controlled failing test previously demonstrated that
failed CI execution prevents pull request merging.

The expanded PostgreSQL workflow has passed local
The expanded CI workflow has been validated through both local
rehearsal and remote GitHub Actions execution.

Workflow run #6 reproduced the local testing baseline:

| Metric | Remote result |
|---|---:|
| Automated regression tests | 92 passed |
| Standalone database security checks | 22 passed |
| Covered application statements | 201/201 |
| Covered application branches | 6/6 |
| Statement coverage | 100% |
| Branch coverage | 100% |
| Required coverage threshold | 90% |
| Regression test duration | 1.93 seconds |
| Total CI job duration | 35 seconds |

The remote execution reproduced the previously identified
Starlette TestClient dependency deprecation warning without
affecting test execution or coverage enforcement.

## 13. Testing Limitations and Future Improvements

The current testing strategy does not provide complete
security or operational assurance.

Future testing requirements include:

- Application authentication and authorization testing.
- Tenant isolation testing.
- Cross-tenant data access prevention.
- API rate limiting and abuse prevention.
- Property-based input validation testing.
- Concurrent database transaction testing.
- Connection pool exhaustion testing.
- Stale database connection recovery testing.
- Database readiness retry and exhaustion testing.
- Migration safety guard testing.
- Ambiguous transaction outcome testing.
- Performance and load testing.
- Database backup and recovery testing.
- Container security testing.
- Infrastructure security testing.
- Cloud integration testing.
- End-to-end frontend testing.

Dedicated SAST, dependency vulnerability scanning,
secret detection, and container vulnerability scanning
remain future DevSecOps implementation requirements.

## 14. Testing Principles

The SecureTrack testing strategy follows these principles:

1. Test observable behavior rather than implementation
   details where practical.

2. Validate security controls using both permitted and
   prohibited operations.

3. Verify specific failure conditions rather than accepting
   arbitrary exceptions as successful security enforcement.

4. Use real infrastructure where infrastructure behavior
   is essential to the control being assessed.

5. Use controlled fault injection for exceptional
   conditions that are difficult to reproduce reliably.

6. Isolate test data from development data.

7. Make test execution reproducible and suitable for
   automated CI enforcement.

8. Treat coverage as one engineering quality metric,
   not as proof of security.

## 15. Related Documentation

- [Project README](../../README.md)
- [Database Architecture](../architecture/database-architecture.md)
- [Database Security Assessment](../security/database-security-assessment.md)
- [CI Pipeline](ci-pipeline.md)
