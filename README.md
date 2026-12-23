
# SecureTrack
[![SecureTrack CI](https://github.com/adeolacrown08/securetrack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/adeolacrown08/securetrack/actions/workflows/ci.yml)

An enterprise vulnerability and risk management platform
designed to demonstrate secure software development, cloud
security architecture, and DevSecOps engineering practices.

## Overview

SecureTrack is designed to help security teams maintain
an inventory of organizational assets, track vulnerabilities,
prioritize security risks, and monitor remediation activities.

The project integrates security controls throughout the
software development lifecycle, from application development
and automated testing to infrastructure provisioning and
cloud deployment.

## Current Features

- RESTful API built with FastAPI
- Asset inventory management
- Structured input validation
- Asset criticality classification
- Environment classification
- IP address validation
- Internet exposure tracking
- Asset ownership tracking
- Server-generated UUIDs and timestamps
- Protection against unauthorized field assignment
- Automated functional and security validation tests
- Statement and branch coverage enforcement
- Static code analysis and formatting
- Hash-verified dependency management

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.12, FastAPI |
| Application Server | Uvicorn |
| Data Validation | Pydantic |
| API Documentation | OpenAPI, Swagger UI |
| Testing | Pytest, HTTPX |
| Code Coverage | Coverage.py, Pytest Cov |
| Code Quality | Ruff |
| Dependency Management | pip-tools |
| Version Control | Git, GitHub |
| Continuous Integration | GitHub Actions |

## Project Structure

```text
securetrack/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── api/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
│   ├── conftest.py
│   ├── test_assets.py
│   └── test_system.py
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── requirements-lock.txt
├── requirements-dev-lock.txt
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Application information |
| GET | `/health` | Application health check |
| GET | `/api/v1/assets` | Retrieve all assets |
| POST | `/api/v1/assets` | Register a new asset |
| GET | `/api/v1/assets/{asset_id}` | Retrieve a specific asset |

## Local Development

### Prerequisites

- Python 3.12
- Git
- Linux, macOS, or Windows with WSL2

### Environment Setup

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install development dependencies with package integrity
verification:

```bash
python -m pip install --require-hashes \
  -r requirements-dev-lock.txt
```

Verify dependency compatibility:

```bash
python -m pip check
```

### Run the Application

```bash
uvicorn app.main:app --reload
```

The application is available at:

http://localhost:8000

Interactive API documentation:

http://localhost:8000/docs

Alternative API documentation:

http://localhost:8000/redoc

## Automated Testing

Execute the automated test suite:

```bash
python -m pytest
```

Run tests with statement and branch coverage:

```bash
python -m pytest \
  --cov=app \
  --cov-branch \
  --cov-report=term-missing \
  --cov-fail-under=90
```

### Current Local Quality Baseline

| Metric | Result |
|--------|--------|
| Automated Tests | 18 passed |
| Statement Coverage | 100% |
| Branch Coverage | 100% |
| Minimum Required Coverage | 90% |
| Ruff Linting | Passed |
| Code Formatting | Passed |

## Code Quality

Run static code analysis:

```bash
ruff check app tests
```

Validate code formatting:

```bash
ruff format --check app tests
```

## Continuous Integration

The GitHub Actions workflow is configured to automatically
validate code changes on pushes and pull requests targeting
the main branch.

The CI pipeline includes:

1. Source code checkout
2. Python environment configuration
3. Hash-verified dependency installation
4. Dependency compatibility validation
5. Static code analysis
6. Code formatting validation
7. Automated functional and security validation tests
8. Statement and branch coverage analysis
9. Minimum coverage enforcement of 90%
10. Coverage report artifact generation

The workflow uses restricted GitHub token permissions,
execution time limits, dependency caching, and concurrency
controls.

## Software Supply Chain Security

Production and development dependencies are maintained
separately to minimize unnecessary packages in production
environments.

| File | Purpose |
|------|---------|
| requirements.txt | Direct production dependencies |
| requirements-dev.txt | Direct development dependencies |
| requirements-lock.txt | Resolved production dependencies |
| requirements-dev-lock.txt | Resolved development dependencies |

Dependency lock files use SHA-256 hashes to verify
downloaded package integrity and improve build
reproducibility.

## Security Controls

The current implementation incorporates the following
application and development security controls:

| Control | Implementation |
|---------|----------------|
| Input Validation | Pydantic schemas |
| Data Integrity | Server-generated identifiers |
| Mass Assignment Protection | Rejection of unexpected fields |
| Input Restrictions | Enumerations and field constraints |
| IP Address Validation | Structured IP address validation |
| Regression Testing | Automated Pytest test suite |
| Code Quality | Ruff static analysis |
| Dependency Integrity | SHA-256 package hash verification |
| CI Least Privilege | Restricted GitHub token permissions |
| Coverage Enforcement | Minimum 90% coverage threshold |

## Development Roadmap

### Phase 1: Application Foundation

- [x] Development environment configuration
- [x] Backend application architecture
- [x] Asset inventory REST API
- [x] Input validation
- [x] Automated testing
- [x] Code coverage enforcement
- [x] Static code analysis
- [x] CI workflow configuration
- [ ] Remote CI validation
- [ ] Branch protection

### Phase 2: Database and Application Security

- [ ] PostgreSQL database integration
- [ ] SQLAlchemy ORM
- [ ] Alembic database migrations
- [ ] Authentication and authorization
- [ ] Role-based access control
- [ ] Security audit logging

### Phase 3: Vulnerability and Risk Management

- [ ] Vulnerability ingestion
- [ ] CVE tracking
- [ ] CVSS severity classification
- [ ] Asset-based risk scoring
- [ ] Remediation tracking
- [ ] Security reporting
- [ ] React frontend dashboard

### Phase 4: DevSecOps Engineering

- [ ] Docker containerization
- [ ] Container hardening
- [ ] Static application security testing (SAST)
- [ ] Software composition analysis (SCA)
- [ ] Automated secret detection
- [ ] Container vulnerability scanning
- [ ] Software bill of materials (SBOM)
- [ ] Infrastructure as code security scanning

### Phase 5: AWS Cloud Security Architecture

- [ ] Terraform infrastructure provisioning
- [ ] VPC and network segmentation
- [ ] IAM least privilege architecture
- [ ] Amazon ECR
- [ ] Amazon ECS
- [ ] AWS Secrets Manager
- [ ] GitHub OIDC federation
- [ ] Automated continuous deployment
- [ ] CloudWatch monitoring
- [ ] CloudTrail audit logging

## Security Considerations

SecureTrack is currently a development prototype.

Asset records are stored in memory. Persistent storage,
authentication, authorization, and production deployment
security controls are under development.

The application is not intended for production use in its
current state.

Automated test coverage and package integrity verification
do not guarantee the absence of security vulnerabilities.

## Project Objectives

This project demonstrates practical engineering capabilities
across the following disciplines:

- Security engineering
- Software engineering
- Application security
- Cloud security architecture
- DevSecOps
- Software supply chain security
- Infrastructure as code
- Security automation
- Vulnerability and risk management

## Project Status

Active development.
