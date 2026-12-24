
# SecureTrack Continuous Integration Pipeline

## 1. Purpose and Scope

This document describes the continuous integration architecture,
automated quality gates, software supply chain controls,
database provisioning, security validation, and resource
lifecycle management implemented for SecureTrack.

The pipeline validates application and database changes
before they are eligible for integration into the main branch.

Continuous deployment and AWS infrastructure deployment
are outside the scope of the current implementation.

## 2. Pipeline Objectives

- Detect application and infrastructure regressions.
- Verify software dependency integrity.
- Enforce repository code quality requirements.
- Provision reproducible testing infrastructure.
- Validate database authentication and authorization.
- Detect database schema inconsistencies.
- Enforce automated regression testing.
- Enforce measurable application coverage requirements.
- Prevent failed changes from entering the main branch.
- Remove temporary credentials and infrastructure resources.

## 3. Pipeline Configuration

| Parameter | Configuration |
|---|---|
| Platform | GitHub Actions |
| Workflow | SecureTrack CI |
| Workflow file | .github/workflows/ci.yml |
| Required job | Code Quality and Tests |
| Runner | ubuntu-latest |
| Python version | 3.12 |
| Job timeout | 15 minutes |
| GitHub token permissions | contents: read |
| Coverage threshold | 90% |
| Coverage artifact retention | 7 days |

### 3.1. Workflow Triggers

The workflow executes automatically for:

- Pushes to the main branch.
- Pull requests targeting the main branch.

The workflow does not currently deploy application
components or provision AWS infrastructure.

### 3.2. Concurrency Management

Workflow concurrency is grouped by workflow name and
Git reference.

Superseded workflow executions are cancelled to reduce
redundant processing and unnecessary resource consumption.

### 3.3. Execution Permissions

The workflow uses read-only repository content permissions.

Checkout credential persistence is disabled to reduce
unnecessary credential availability during subsequent
workflow steps.

No persistent AWS credentials are required by the
current pipeline.

## 4. Pipeline Architecture

```mermaid
flowchart TD
    A[Push or Pull Request] --> B[Checkout Source]
    B --> C[Configure Python]
    C --> D[Verify Dependencies]
    D --> E[Lint and Format]
    E --> F[Validate Scripts and Docker]
    F --> G[Generate Temporary Credentials]
    G --> H[Provision PostgreSQL]
    H --> I[Verify Authenticated Readiness]
    I --> J[Apply Database Migrations]
    J --> K[Check Schema Drift]
    K --> L[Database Security Assessment]
    L --> M[Automated Regression Tests]
    M --> N[Coverage Enforcement]
    N --> O[Verify Database Cleanup]
    O --> P[Required Status Check]
    P --> Q[Merge Eligibility]

    M --> R[Coverage Artifact]
    P --> S[Resource Cleanup]
```

The workflow executes validation stages sequentially.

A failed mandatory stage causes the job to fail and
prevents subsequent ordinary validation stages from
executing.

Resource cleanup steps are configured to execute even
when preceding stages fail, subject to runner availability
and workflow termination conditions.

## 5. Pipeline Execution Stages

| Stage | Purpose | Failure Condition |
|---|---|---|
| Source checkout | Retrieve repository source | Checkout failure |
| Python setup | Configure Python 3.12 | Environment setup failure |
| Dependency installation | Install hash-verified packages | Installation or hash verification failure |
| Dependency validation | Verify package compatibility | Incompatible dependencies |
| Ruff linting | Enforce code quality rules | Lint violations |
| Formatting validation | Enforce consistent formatting | Formatting violations |
| Script validation | Validate Bash syntax | Syntax errors |
| Docker verification | Verify container tooling | Docker unavailable |
| Credential generation | Generate isolated credentials | Generation failure |
| Credential protection | Validate permissions and Git exclusion | Protection requirement failure |
| Compose validation | Validate infrastructure configuration | Invalid configuration |
| Database provisioning | Start isolated PostgreSQL | Provisioning or health failure |
| Authenticated readiness | Verify actual database connections | Authentication or identity failure |
| Database migrations | Apply migrations and detect schema drift | Migration or schema inconsistency |
| Security assessment | Validate database security controls | Failed security assertion |
| Regression testing | Execute automated tests | Failed test or insufficient coverage |
| Database cleanup verification | Confirm no persistent test records | Residual asset records |
| Artifact upload | Preserve coverage evidence when available | Artifact upload failure |
| Database resource removal | Remove temporary infrastructure | Cleanup failure |
| Credential removal | Remove temporary environment file | File removal failure |

## 6. Software Supply Chain Security

### 6.1. Dependency Separation

Production and development dependencies are maintained
in separate requirement files.

| File | Responsibility |
|---|---|
| requirements.txt | Direct production dependencies |
| requirements-dev.txt | Direct development dependencies |
| requirements-lock.txt | Resolved production dependencies |
| requirements-dev-lock.txt | Resolved development dependencies |

### 6.2. Hash Verification

The pipeline installs development dependencies using:

```bash
python -m pip install \
    --require-hashes \
    -r requirements-dev-lock.txt
```

Hash verification ensures that downloaded packages match
the approved hashes recorded in the dependency lock file.

Unexpected package content causes installation to fail.

This control improves package integrity and reproducibility
but does not establish that an approved package is free
from vulnerabilities or malicious behavior.

### 6.3. Dependency Compatibility

```bash
python -m pip check
```

This command verifies compatibility between installed
packages and their declared dependency requirements.

It is not a vulnerability scanner.

### 6.4. Dependency Caching

The Python setup action caches pip downloads using the
development dependency lock file.

Caching reduces repeated package downloads.

The pipeline continues to enforce hash verification
during dependency installation.

### 6.5. Remaining Supply Chain Risks

The current workflow uses version tags for GitHub Actions
dependencies rather than immutable commit SHA references.

The PostgreSQL image also uses a mutable image tag.

Future improvements include:

- GitHub Actions commit SHA pinning.
- Container image digest pinning.
- Software composition analysis.
- Software bill of materials generation.
- Dependency update automation.
- Container vulnerability scanning.

## 7. Temporary Credential Management

### 7.1. Credential Generation

The pipeline executes:

```bash
python -m scripts.generate_test_env
```

The generator creates three independent database passwords
using the Python secrets module.

Each password contains 64 hexadecimal characters derived
from 32 random bytes.

The generated environment file is restricted to mode 600.

The generator refuses to overwrite an existing file.

### 7.2. Credential Masking

When executing within GitHub Actions, generated passwords
are registered with the workflow secret masking mechanism.

Masking reduces accidental disclosure of matching secret
values in workflow logs.

It does not prevent disclosure through every possible
encoding, transformation, or privileged process.

### 7.3. Credential Protection Validation

The workflow verifies that:

- The environment file has permissions set to 600.
- The environment file is excluded by Git ignore rules.
- The environment file is not tracked by Git.

The workflow does not require permanent database
credentials stored in GitHub repository secrets.

### 7.4. Credential Lifecycle

```mermaid
flowchart LR
    A[Generate Credentials] --> B[Mask Values]
    B --> C[Write Restricted File]
    C --> D[Provision Database]
    D --> E[Execute Tests]
    E --> F[Remove Database]
    F --> G[Remove Credential File]
```

Temporary credentials are intended to exist only for the
duration of the workflow execution.

## 8. Database Infrastructure Provisioning

The workflow provisions PostgreSQL using Docker Compose.

| Parameter | Configuration |
|---|---|
| Compose project | securetrack-test |
| Database | securetrack_test |
| Host address | 127.0.0.1 |
| Host port | 5433 |
| PostgreSQL image | postgres:17-alpine |
| Credential file | .env.test |
| Persistent storage | Temporary named volume |

Database initialization creates the administrator,
migration, and application identities.

The application schema and restricted privileges are
configured during database initialization.

### 8.1. Infrastructure Validation

```bash
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    config --quiet
```

This validates Compose configuration without printing
the resolved configuration and its credential values.

### 8.2. Database Provisioning

```bash
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    up -d --wait --wait-timeout 120
```

The workflow waits for the PostgreSQL container to
report a healthy state.

### 8.3. Authenticated Readiness

```bash
python -m scripts.wait_for_test_db
```

The readiness script independently verifies successful
authentication using the migration and application
database identities.

It validates the expected database, identity, and schema.

Authenticated readiness provides stronger evidence of
database usability than the container health check alone.

## 9. Database Migration and Schema Validation

The workflow executes:

```bash
python -m scripts.migrate_test_db
```

The migration script validates the isolated test database
configuration before executing database migrations.

The migration process includes:

1. Validate expected connection settings.
2. Verify the authenticated migration identity.
3. Apply migrations to the latest revision.
4. Inspect the current migration revision.
5. Check for schema drift.

The current migration revision is:

    47a636944175

Alembic schema comparison detects supported differences
between the ORM metadata and the actual database schema.

It does not independently validate every database
security setting, privilege, or infrastructure property.

Database security validation is performed separately.

## 10. Automated Security and Quality Gates

### 10.1. Code Quality

```bash
ruff check .

ruff format --check .
```

Ruff validates configured linting and formatting rules.

Ruff is not a dedicated static application security
testing platform.

### 10.2. Database Security Assessment

```bash
bash tests/security/test_database_security.sh testing
```

The standalone assessment validates 22 database
security requirements and operational checks.

These include authentication, role restrictions,
data manipulation privileges, schema modification
restrictions, and rejection of invalid credentials.

A failed assertion returns a nonzero exit code.

### 10.3. Automated Regression Testing

```bash
python -m pytest \
    --cov=app \
    --cov-branch \
    --cov-report=term-missing \
    --cov-report=xml \
    --cov-fail-under=90
```

The automated regression suite validates application
behavior, database authorization, database integrity,
configuration, session management, transaction handling,
and exception handling.

### 10.4. Coverage Enforcement

The workflow requires a minimum measured application
coverage of 90%.

A coverage result below the threshold causes the test
command to fail.

Coverage is restricted to the app directory and does
not establish complete infrastructure or repository
security assurance.

### 10.5. Database Cleanup Verification

Following successful regression testing, the workflow
queries the test assets table using the restricted
application identity.

The expected asset count is zero.

This provides independent evidence that test records
did not persist after test execution.

## 11. Branch Protection and Merge Enforcement

The main branch is protected using a GitHub repository
ruleset.

Configured protections include:

- Pull requests required before merging.
- Successful Code Quality and Tests status check.
- Branches required to be up to date before merging.
- Restricted branch deletion.
- Blocked force pushes.
- No configured ruleset bypass actors.

The repository currently uses zero mandatory reviewer
approvals because it is maintained by a single developer.

Independent reviewer approval would be appropriate
for a collaborative production engineering repository.

### 11.1. Merge Enforcement Validation

A controlled negative test was introduced during the
initial CI implementation.

The test intentionally failed during automated test
execution.

GitHub reported the required status check as failed,
preventing the pull request from being merged.

The intentional failure was subsequently removed.

This demonstrated enforcement of the initial CI merge
gate rather than relying solely on configuration review.

The expanded PostgreSQL workflow retains the same
required job name.

Remote execution of the expanded workflow has been successfully
verified through GitHub Actions.

### Remote Execution Evidence

| Attribute | Result |
|---|---|
| Workflow | SecureTrack CI |
| Workflow run | #6 |
| Pull request | #3 |
| Validated commit | edc677c |
| Execution environment | GitHub hosted Linux runner |
| Python version | 3.12.16 |
| Configured workflow stages | 20/20 passed |
| Job duration | 35 seconds |
| Automated regression tests | 92 passed |
| Standalone database security checks | 22 passed |
| Application statement coverage | 100% |
| Application branch coverage | 100% |
| Coverage report upload | Passed |
| Test database cleanup verification | Passed |
| Resource and credential cleanup stages | Passed |

The remote execution reproduced the verified local baseline
without regression.

### Outstanding Technical Debt

#### ST-TECH-001: GitHub Actions Runtime Deprecation

GitHub Actions reported that the following actions target
Node.js 20 and are being forced to execute using Node.js 24:

- actions/checkout@v4
- actions/setup-python@v5
- actions/upload-artifact@v4

Status: Open, nonblocking.

Planned remediation:

- Evaluate supported action releases.
- Upgrade to supported runtime versions.
- Pin approved action versions to full commit SHAs.
- Repeat remote CI compatibility validation.

#### ST-TECH-002: Starlette TestClient Deprecation

The automated regression suite reports a deprecation warning
concerning HTTPX usage with Starlette TestClient.

Status: Open, nonblocking.

Planned remediation:

- Assess supported testing dependencies.
- Validate compatibility before changing dependency versions.
- Regenerate dependency lock files.
- Execute the complete regression suite.

Neither warning prevented successful pipeline execution.
These items represent technical debt rather than confirmed
security vulnerabilities.

## 12. Coverage Artifacts and Resource Cleanup

### 12.1. Coverage Evidence

The workflow generates coverage.xml during automated
regression testing.

When the file exists, it is uploaded as a workflow
artifact named coverage-report.

The configured retention period is seven days.

Coverage evidence may remain available even when a
test or coverage assertion fails.

### 12.2. Database Resource Cleanup

The workflow removes temporary database infrastructure
using:

```bash
docker compose \
    --env-file .env.test \
    -p securetrack-test \
    down -v --remove-orphans
```

This operation removes the temporary test database
volume and its contents.

The command is intended for disposable CI infrastructure.

It must not be applied to persistent development or
production database volumes without explicit authorization.

### 12.3. Credential Cleanup

The workflow removes the temporary environment file
after database cleanup.

Both cleanup steps use an always-execute condition.

This supports cleanup following ordinary workflow
failures but cannot guarantee cleanup after every
possible abrupt runner termination.

## 13. Local CI Rehearsal

The local rehearsal script reproduces the principal
validation stages of the GitHub Actions workflow.

```bash
bash scripts/rehearse_ci.sh
```

### 13.1. Rehearsal Architecture

The rehearsal:

1. Creates a private temporary working directory.
2. Copies repository files while excluding ignored files.
3. Creates a fresh Python virtual environment.
4. Installs hash-verified dependencies.
5. Executes repository quality checks.
6. Generates independent temporary database credentials.
7. Preserves the existing test database volume.
8. Temporarily releases the test database port.
9. Provisions an independent PostgreSQL volume.
10. Verifies authenticated database readiness.
11. Applies migrations and checks schema drift.
12. Executes database security assessments.
13. Executes regression tests and coverage checks.
14. Verifies test database cleanup.
15. Removes temporary resources.
16. Restores the original testing environment.

The development database remains separate from the
rehearsal infrastructure.

### 13.2. Operational Requirements

The rehearsal script operates independently of the current Git branch.

Execution requires an existing, healthy development and test database
environment, valid local credentials and the required development tools.

#### Automated Safety Controls

| Control | Enforcement |
|---|---|
| Repository validation | Git root and required project files |
| Credential protection | File permissions, symbolic link rejection and Git exclusion |
| Configuration protection | Conflicting environment variables and Compose overrides rejected |
| Concurrency control | Exclusive advisory lock using flock |
| Docker context | Expected context and Unix socket endpoint |
| Container identity | Compose project and service labels |
| Storage isolation | Actual persistent volume attachments and volume labels |
| Network exposure | Loopback binding and distinct database ports |
| Database readiness | Authenticated migration and application connections |
| Shutdown protection | Infrastructure revalidation immediately before shutdown |
| Volume collision protection | Existing rehearsal volume names rejected |
| Restoration verification | Authenticated readiness and infrastructure identity |

#### Safety Control Validation

Controlled negative testing confirmed rejection of:

- Conflicting environment configuration.
- Overlapping rehearsal executions.
- Unexpected Compose override files.

Eight independent infrastructure validation tests passed,
including valid infrastructure acceptance and rejection of
incorrect ports, volume assignments and nonexistent projects.

The improved rehearsal subsequently passed all 22 database
security checks and 92 regression tests, maintaining 100%
application statement and branch coverage.

#### Operational Limitations

The advisory lock protects cooperating rehearsal processes
within the repository. It does not prevent unrelated Docker
operations or concurrent database tests.

Docker context validation is specific to the current WSL
environment and its configured Unix socket endpoint.

Infrastructure revalidation reduces but does not eliminate
time of check to time of use race conditions.

Cleanup cannot be guaranteed following forced process
termination or system failure.

Do not run concurrent database tests or modify Docker
infrastructure while the rehearsal is executing.
### 13.3. Verified Rehearsal Results

The local rehearsal was successfully executed on
December 23, 2026.

| Validation | Result |
|---|---|
| Fresh dependency installation | PASS |
| Dependency compatibility | PASS |
| Ruff linting | PASS |
| Code formatting | PASS |
| Temporary credential generation | PASS |
| Database provisioning | PASS |
| Authenticated readiness | PASS |
| Database migration | PASS |
| Schema drift detection | PASS |
| Database security assessment | 22 of 22 passed |
| Automated regression tests | 92 of 92 passed |
| Application coverage | 100% |
| Test database cleanup | PASS |
| Temporary resource removal | PASS |
| Original test environment restoration | PASS |
| Development asset preservation | PASS |

Overall local rehearsal result: PASS.

The local rehearsal does not reproduce every GitHub
Actions runner behavior, artifact service interaction,
or remote branch protection condition.

## 14. Pipeline Failure Handling

| Failure Scenario | Expected Pipeline Behavior |
|---|---|
| Dependency hash mismatch | Fail dependency installation |
| Incompatible dependency | Fail compatibility validation |
| Lint violation | Fail code quality stage |
| Invalid Compose configuration | Fail infrastructure validation |
| Database authentication failure | Fail readiness verification |
| Migration failure | Fail migration stage |
| Schema drift | Fail schema validation |
| Database privilege regression | Fail security assessment |
| Application regression | Fail automated tests |
| Coverage below 90% | Fail coverage enforcement |
| Persistent test records | Fail cleanup verification |

These behaviors are defined by the workflow and its
underlying validation commands.

Not every failure scenario has been independently
induced within the expanded remote workflow.

Cleanup stages are intended to execute after ordinary
validation failures.

## 15. Current Limitations and Future Improvements

The current pipeline implements continuous integration,
not continuous deployment.

Future DevSecOps improvements include:

- Static application security testing.
- Software composition analysis.
- Dedicated secret scanning.
- Container vulnerability scanning.
- Software bill of materials generation.
- Infrastructure as code security scanning.
- GitHub Actions commit SHA pinning.
- Container image digest pinning.
- Container image signing and provenance verification.
- GitHub OIDC federation with AWS.
- Deployment environment protection.
- Automated cloud deployment.
- Deployment rollback procedures.
- Runtime monitoring and security validation.

The expanded PostgreSQL workflow has passed local
The expanded PostgreSQL CI workflow has been successfully
validated through local rehearsal and remote GitHub Actions
execution.
GitHub Actions runner.

## 16. Related Documentation

- [Project README](../../README.md)
- [Database Architecture](../architecture/database-architecture.md)
- [Database Security Assessment](../security/database-security-assessment.md)
- [Testing Strategy](testing-strategy.md)
