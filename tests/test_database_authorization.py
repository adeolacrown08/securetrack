import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


def test_application_role_attributes(test_engine):
    with test_engine.connect() as connection:
        role = connection.execute(
            text(
                """
                SELECT
                    rolcanlogin,
                    rolsuper,
                    rolcreatedb,
                    rolcreaterole,
                    rolreplication,
                    rolbypassrls
                FROM pg_roles
                WHERE rolname = current_user
                """
            )
        ).one()

        assert tuple(role) == (
            True,
            False,
            False,
            False,
            False,
            False,
        )


@pytest.mark.parametrize(
    "privilege",
    ["SELECT", "INSERT", "UPDATE", "DELETE"],
)
def test_application_allowed_table_privileges(
    test_engine,
    privilege,
):
    with test_engine.connect() as connection:
        allowed = connection.execute(
            text(
                """
                SELECT has_table_privilege(
                    current_user,
                    'securetrack.assets',
                    :privilege
                )
                """
            ),
            {"privilege": privilege},
        ).scalar_one()

        assert allowed is True


@pytest.mark.parametrize(
    "privilege",
    ["TRUNCATE", "REFERENCES", "TRIGGER", "MAINTAIN"],
)
def test_application_denied_table_privileges(
    test_engine,
    privilege,
):
    with test_engine.connect() as connection:
        allowed = connection.execute(
            text(
                """
                SELECT has_table_privilege(
                    current_user,
                    'securetrack.assets',
                    :privilege
                )
                """
            ),
            {"privilege": privilege},
        ).scalar_one()

        assert allowed is False


@pytest.mark.parametrize(
    "privilege",
    [
        "SELECT",
        "INSERT",
        "UPDATE",
        "DELETE",
        "TRUNCATE",
        "REFERENCES",
        "TRIGGER",
        "MAINTAIN",
    ],
)
def test_migration_history_protection(
    test_engine,
    privilege,
):
    with test_engine.connect() as connection:
        allowed = connection.execute(
            text(
                """
                SELECT has_table_privilege(
                    current_user,
                    'securetrack.alembic_version',
                    :privilege
                )
                """
            ),
            {"privilege": privilege},
        ).scalar_one()

        assert allowed is False


@pytest.mark.parametrize(
    ("privilege", "expected"),
    [
        ("USAGE", True),
        ("CREATE", False),
    ],
)
def test_application_schema_privileges(
    test_engine,
    privilege,
    expected,
):
    with test_engine.connect() as connection:
        allowed = connection.execute(
            text(
                """
                SELECT has_schema_privilege(
                    current_user,
                    'securetrack',
                    :privilege
                )
                """
            ),
            {"privilege": privilege},
        ).scalar_one()

        assert allowed is expected


@pytest.mark.parametrize(
    "statement",
    [
        "CREATE TABLE securetrack.unauthorized_table (id integer)",
        "ALTER TABLE securetrack.assets ADD COLUMN unauthorized text",
        "DROP TABLE securetrack.assets",
        "TRUNCATE TABLE securetrack.assets",
        "SELECT * FROM securetrack.alembic_version",
        "DELETE FROM securetrack.alembic_version",
        "UPDATE securetrack.alembic_version SET version_num = 'invalid'",
        "CREATE ROLE unauthorized_role",
    ],
    ids=[
        "create-table",
        "alter-table",
        "drop-table",
        "truncate-table",
        "read-migration-history",
        "delete-migration-history",
        "modify-migration-history",
        "create-role",
    ],
)
def test_unauthorized_database_operations(
    test_engine,
    statement,
):
    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            with pytest.raises(DBAPIError) as error:
                connection.execute(text(statement))

            assert error.value.orig.sqlstate == "42501"

        finally:
            transaction.rollback()


@pytest.mark.parametrize(
    "table_name",
    ["assets", "alembic_version"],
)
def test_database_table_ownership(
    test_engine,
    table_name,
):
    with test_engine.connect() as connection:
        owner = connection.execute(
            text(
                """
                SELECT tableowner
                FROM pg_tables
                WHERE schemaname = 'securetrack'
                AND tablename = :table_name
                """
            ),
            {"table_name": table_name},
        ).scalar_one()

        assert owner == "securetrack_migrator"
