# SecureTrack

[![SecureTrack CI](https://github.com/adeolacrown08/securetrack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/adeolacrown08/securetrack/actions/workflows/ci.yml)

An enterprise vulnerability and risk management platform under active
development, demonstrating secure software engineering, database security,
DevSecOps automation, and cloud security architecture.

## Overview

SecureTrack is designed to help security teams maintain asset inventories,
track vulnerabilities, prioritize risks, and manage remediation activities.

The current implementation provides a persistent asset inventory API backed
by a hardened PostgreSQL database, with automated security validation,
reproducible testing environments, and continuous integration.

Security is integrated throughout the software development lifecycle,
from application design and database authorization to dependency integrity,
automated testing, and infrastructure provisioning.

## Verified Engineering Results

| Metric | Result |
|---|---:|
| Automated regression tests | 92/92 passed |
| Standalone database security checks | 22/22 passed |
| Infrastructure identity tests | 8/8 passed |
| Application statement coverage | 100% (201/201) |
| Application branch coverage | 100% (6/6) |
| Minimum CI coverage threshold | 90% |
| Database schema drift | None detected |
| Ruff linting and formatting | Passed |
| Database security finding ST-SEC-001 | Remediated |
| Local CI rehearsal | Passed |
| Infrastructure restoration | Passed |
| Initial remote CI and merge gate | Verified |
| Expanded PostgreSQL remote CI | Passed (workflow run #6) |

Coverage applies to the application directory. The standalone security
assessment and regression suite contain overlapping security checks.
These results do not establish the absence of vulnerabilities.

## Architecture

```mermaid
flowchart TD
    A[Client / Swagger UI] --> B[FastAPI REST API]
    B --> C[Pydantic Validation]
    C --> D[Service Layer]
    D --> E[SQLAlchemy ORM and Connection Pool]
    E --> F[PostgreSQL Application Role]
    F --> G[SecureTrack Schema]
    G --> H[Assets Table]

    I[Alembic Migration Engine] --> J[PostgreSQL Migration Role]
    J --> G
    J --> K[Migration Metadata]

    L[Database Administrator] --> M[Database Initialization]
    M --> G
```

The application runtime and migration engine authenticate using separate
database identities. The runtime identity can manipulate application
records but cannot modify the database schema or migration metadata.

### Environment Isolation

| Component | Development | Testing |
|---|---|---|
| Database | securetrack | securetrack_test |
| Host | 127.0.0.1 | 127.0.0.1 |
| Port | 5432 | 5433 |
| Compose project | securetrack | securetrack-test |
| Credentials | .env | .env.test |
| Volume | securetrack_postgres_data | securetrack-test_postgres_data |

Each environment uses independent credentials and persistent storage.

### Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Validation and configuration | Pydantic, Pydantic Settings |
| Database | PostgreSQL 17, Psycopg 3 |
| Persistence | SQLAlchemy, Alembic |
| Infrastructure | Docker, Docker Compose |
| Testing | Pytest, HTTPX, Coverage.py |
| Code quality | Ruff |
| Dependency management | pip-tools, SHA-256 lock files |
| Automation | Python, Bash, GitHub Actions |
| API documentation | OpenAPI, Swagger UI |
| Planned frontend | React |
| Planned cloud infrastructure | AWS, Terraform |

### Repository Structure

```text
securetrack/
├── .github/workflows/    # Continuous integration
├── app/
│   ├── api/              # REST API endpoints
│   ├── core/             # Configuration and exception handling
│   ├── db/               # Database sessions and connections
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic validation
│   ├── services/         # Application business logic
│   └── main.py
├── docs/                 # Engineering and security documentation
├── infrastructure/       # PostgreSQL initialization
├── migrations/           # Alembic schema migrations
├── scripts/              # Environment and CI automation
├── tests/                # Functional and security tests
├── .env.example
├── compose.yaml
├── alembic.ini
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── requirements-lock.txt
└── requirements-dev-lock.txt
```

## Implemented Capabilities

### Application Engineering

- RESTful asset inventory API with persistent PostgreSQL storage.
- Asset classification by type, environment, and criticality.
- IPv4 and IPv6 validation, ownership, and internet exposure tracking.
- Server-generated UUIDs and creation timestamps.
- SQLAlchemy connection pooling and transaction management.
- Alembic database migrations and schema drift detection.
- Sanitized database exception handling and interactive API documentation.

### Security Engineering

| Control | Implementation |
|---|---|
| Database authentication | SCRAM-SHA-256 |
| Least privilege | Restricted application runtime identity |
| Separation of duties | Administrative, migration, and application roles |
| Input validation | Pydantic schemas and unexpected field rejection |
| Database integrity | Constraints and PostgreSQL page checksums |
| Credential protection | Cryptographic generation, Git exclusion, file mode 600 |
| Network exposure | Loopback-only database port binding |
| Schema protection | Restricted schema and migration metadata access |
| Transaction integrity | Commit and rollback handling |
| Information disclosure | Sanitized database responses and logs |
| Container hardening | No-new-privileges and resource limits |
| Dependency integrity | SHA-256 package hash verification |
| Environment isolation | Independent databases, credentials, ports, and volumes |

### Database Authorization

| Identity | Responsibility |
|---|---|
| securetrack_admin | Database administration and initialization |
| securetrack_migrator | Schema ownership and migrations |
| securetrack_app | Application runtime data access |

The application identity can perform SELECT, INSERT, UPDATE, and DELETE
operations on application records.

It cannot create, alter, drop, or truncate application tables,
create database roles, or access Alembic migration metadata.

These restrictions are enforced by PostgreSQL and verified through
automated permission checks and active SQL authorization tests.

Database authorization does not replace application authentication
or end-user authorization.

## Security Assessment

### ST-SEC-001: Passwordless Local Database Authentication

| Attribute | Details |
|---|---|
| Category | Security misconfiguration |
| Classification | CWE-306 |
| Provisional severity | Medium |
| Status | Remediated and verified |

The initial PostgreSQL configuration permitted passwordless authentication
through local Unix socket connections.

The issue was reproduced and remediated by enforcing SCRAM-SHA-256
authentication for local and TCP connections.

Automated regression checks now verify rejection of passwordless local
authentication and invalid TCP credentials.

See the [Database Security Assessment](docs/security/database-security-assessment.md)
for the assessment methodology, remediation, validation evidence,
and residual risks.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Application liveness |
| GET | `/api/v1/assets` | Retrieve all assets |
| POST | `/api/v1/assets` | Register an asset |
| GET | `/api/v1/assets/{asset_id}` | Retrieve a specific asset |

The health endpoint verifies application liveness, not database availability.

### Example Asset Registration

```bash
curl -X POST http://127.0.0.1:8000/api/v1/assets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "production-payment-api",
    "asset_type": "application",
    "environment": "production",
    "criticality": "critical",
    "ip_address": "10.0.1.25",
    "internet_exposed": true,
    "owner": "Payments Engineering"
  }'
```

The API generates the asset identifier and creation timestamp automatically.
Records persist across application restarts.

## Getting Started

### Prerequisites

- Python 3.12
- Git
- Docker Engine or Docker Desktop
- Docker Compose v2
- Linux or Windows with WSL2

The local development environment has been validated using Ubuntu 24.04
on WSL2.

### 1. Clone and Configure

```bash
git clone https://github.com/adeolacrown08/securetrack.git
cd securetrack

python3 -m venv .venv
source .venv/bin/activate

python -m pip install \
    --require-hashes \
    -r requirements-dev-lock.txt

python -m pip check
```

### 2. Generate Development Credentials

Run once to generate three independent database passwords.
The command refuses to overwrite an existing `.env` file.

```bash
python - <<'PY'
import os
import secrets
from pathlib import Path

template = Path(".env.example").read_text()

for _ in range(3):
    template = template.replace(
        "REPLACE_ME",
        secrets.token_hex(32),
        1,
    )

previous_umask = os.umask(0o077)

try:
    with Path(".env").open("x") as env_file:
        env_file.write(template)
finally:
    os.umask(previous_umask)

Path(".env").chmod(0o600)

print("Development environment generated successfully.")
PY
```

Never commit generated credential files to version control.

### 3. Provision PostgreSQL and Apply Migrations

```bash
docker compose config --quiet
docker compose up -d --wait
docker compose ps

alembic upgrade head
alembic current --verbose
alembic check
```

PostgreSQL initialization creates the restricted database identities
and application schema when a new database volume is initialized.

Changing initialization scripts does not automatically reconfigure
an existing database volume.

### 4. Start the Application

```bash
python -m uvicorn app.main:app \
    --reload \
    --host 127.0.0.1 \
    --port 8000
```

| Resource | URL |
|---|---|
| Application | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health endpoint | http://127.0.0.1:8000/health |

### 5. Stop the Development Database

```bash
docker compose stop postgres
```

Stopping PostgreSQL preserves its persistent volume. Do not remove
database volumes unless permanent data deletion is intended.

## Automated Testing

Run the following commands from the repository root with the Python
virtual environment active.

### Provision the Isolated Test Environment

Generate test credentials only if `.env.test` does not already exist.

```bash
python -m scripts.generate_test_env
```

Provision PostgreSQL and verify authenticated readiness.

```bash
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    up -d --wait

python -m scripts.wait_for_test_db
python -m scripts.migrate_test_db
```

### Execute Security and Regression Tests

```bash
bash tests/security/test_database_security.sh testing

python -m pytest \
    --cov=app \
    --cov-branch \
    --cov-report=term-missing \
    --cov-report=xml \
    --cov-fail-under=90
```

| Test category | Tests |
|---|---:|
| Asset API | 16 |
| Asset service and transaction rollback | 3 |
| Configuration and credential protection | 10 |
| Database authorization | 29 |
| Database integrity | 22 |
| Database session management | 5 |
| Exception handling | 5 |
| System endpoints | 2 |
| Total | 92 |

Tests use isolated PostgreSQL infrastructure and transaction-based
cleanup to prevent test records from persisting between test cases.

### Code Quality

```bash
ruff check .
ruff format --check .

bash -n infrastructure/postgres/init/01-init.sh
bash -n tests/security/test_database_security.sh
bash -n scripts/rehearse_ci.sh
```

## DevSecOps and Continuous Integration

The GitHub Actions workflow validates pushes and pull requests
targeting the main branch.

```mermaid
flowchart TD
    A[Source Checkout] --> B[Hash-Verified Dependencies]
    B --> C[Code Quality and Syntax Validation]
    C --> D[Temporary Credential Generation]
    D --> E[Isolated PostgreSQL Provisioning]
    E --> F[Authenticated Database Readiness]
    F --> G[Migrations and Schema Drift Detection]
    G --> H[Database Security Assessment]
    H --> I[Regression Tests and Coverage Gate]
    I --> J[Database Cleanup Verification]
    J --> K[Required CI Status Check]
    K --> L[Merge Eligibility]
```

The workflow also uploads coverage artifacts when available and attempts
resource and credential cleanup regardless of the test outcome.

### Pipeline Security Controls

- Restricted GitHub token permissions.
- Disabled checkout credential persistence.
- Execution time limits and concurrency controls.
- Hash-verified dependency installation.
- Temporary database credentials and isolated infrastructure.
- Automated security checks and coverage enforcement.
- Coverage artifact generation and resource cleanup.

Production and development dependencies are maintained separately.
Resolved dependency lock files contain SHA-256 package hashes.

Hash verification improves package integrity and reproducibility but
does not replace dependency vulnerability scanning.

### Branch Protection

The main branch is protected by a GitHub repository ruleset requiring
pull requests and successful execution of the Code Quality and Tests
status check.

Branch deletion and force pushes are restricted.

A controlled failing test previously demonstrated that unsuccessful
CI execution prevents pull request merging.

### Local CI Rehearsal

```bash
bash scripts/rehearse_ci.sh
```

The rehearsal reproduces the principal CI execution stages using a fresh
Python environment, temporary credentials, and an independent PostgreSQL
volume.

The script operates independently of the current Git branch and requires
healthy development and test database environments.

Safety controls include:

- Repository, credential, and configuration validation.
- Exclusive advisory locking using flock.
- Docker context and endpoint validation.
- Container identity, volume attachment, and port verification.
- Infrastructure revalidation immediately before test database shutdown.
- Authenticated database readiness and restoration verification.

The original test database is temporarily stopped and restored after
the rehearsal. Its persistent volume is preserved.

Do not execute concurrent database tests or unrelated Docker operations
during rehearsal. The advisory lock protects cooperating rehearsal
processes within the repository.

The rehearsal currently expects the validated local WSL Docker context
and Unix socket endpoint.

The complete local rehearsal and expanded remote PostgreSQL CI
workflow passed successfully.

GitHub Actions workflow run #6 validated commit edc677c in
pull request #3. All 20 configured workflow stages completed
successfully in 35 seconds, including 92 regression tests,
22 database security checks, and 100% application statement
and branch coverage.

## Engineering Documentation

| Document | Contents |
|---|---|
| [Database Architecture](docs/architecture/database-architecture.md) | Data model, persistence, database identities, and infrastructure |
| [Database Security Assessment](docs/security/database-security-assessment.md) | Security findings, remediation, evidence, and residual risks |
| [Testing Strategy](docs/engineering/testing-strategy.md) | Test architecture, isolation, authorization, integrity, and coverage |
| [CI Pipeline](docs/engineering/ci-pipeline.md) | Pipeline architecture, supply chain controls, quality gates, and rehearsal |

## Development Roadmap

### Phase 1: Application Foundation — Completed

- [x] FastAPI application architecture and asset inventory API
- [x] Input validation, automated testing, and code quality
- [x] Initial GitHub Actions CI and branch protection
- [x] Controlled merge gate verification

### Phase 2: Database and Application Security — In Progress

- [x] PostgreSQL persistence, SQLAlchemy, and Alembic
- [x] Database authentication hardening and role separation
- [x] Database integrity and authorization testing
- [x] Transaction management and sanitized exception handling
- [x] Isolated testing infrastructure and local CI rehearsal
- [x] Expanded remote CI verification
- [ ] Application authentication and authorization
- [ ] Application role-based access control
- [ ] Security audit logging

### Phase 3: Vulnerability and Risk Management — Planned

- [ ] Vulnerability ingestion and CVE tracking
- [ ] CVSS severity classification and asset-based risk scoring
- [ ] Remediation tracking and risk acceptance workflows
- [ ] Security reporting and React frontend dashboard

### Phase 4: DevSecOps Engineering — Planned

- [ ] Application containerization and container hardening
- [ ] Static application security testing (SAST)
- [ ] Software composition analysis (SCA)
- [ ] Automated secret detection and container vulnerability scanning
- [ ] Software bill of materials (SBOM)
- [ ] Infrastructure as code security scanning
- [ ] GitHub Actions commit SHA pinning

### Phase 5: AWS Cloud Security Architecture — Planned

- [ ] Terraform infrastructure provisioning
- [ ] VPC segmentation and IAM least privilege
- [ ] Amazon ECR, ECS, and RDS
- [ ] AWS Secrets Manager
- [ ] GitHub OIDC federation and continuous deployment
- [ ] CloudWatch monitoring and CloudTrail audit logging

## Current Limitations

SecureTrack is a development prototype and is not intended for
production use.

Outstanding security and operational requirements include:

- Application authentication, authorization, and tenant isolation.
- Database TLS encryption and automated credential rotation.
- Production secrets management and database backup and recovery.
- Dedicated application, dependency, container, and infrastructure scanning.
- Container image digest pinning and GitHub Actions commit SHA pinning.
- Production security audit logging and monitoring.
- Resolution of the Starlette TestClient dependency deprecation warning.
- GitHub Actions Node.js 20 runtime deprecation affecting
  checkout, setup-python, and upload-artifact actions.

Environment variables may be accessible to privileged Docker users.
Infrastructure validation reduces but does not eliminate race conditions.
Rehearsal cleanup cannot be guaranteed following forced termination
or system failure.

Automated testing, database security validation, and package integrity
verification do not guarantee the absence of security vulnerabilities.

## Project Status

Active development.

Current milestone: Persistent asset inventory, hardened PostgreSQL
infrastructure, automated security validation, and reproducible
local CI execution.