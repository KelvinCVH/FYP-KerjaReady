from pathlib import Path

import pytest

from conftest import FUNCTIONS_DIR, load_function

MIGRATIONS = FUNCTIONS_DIR / "run-database-migration" / "migrations"
MIGRATION = MIGRATIONS / "017_add_decision_emailed_at.sql"


@pytest.fixture
def statements(monkeypatch):
    for name in ("CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME"):
        monkeypatch.setenv(name, "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-5")
    runner = load_function("run-database-migration")
    return runner.split_statements(Path(MIGRATION).read_text(encoding="utf-8"))


def test_the_migration_is_the_last_one_and_runs_after_016():
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    assert names[-2:] == ["016_add_application_insight_runs.sql", "017_add_decision_emailed_at.sql"]


def test_the_migration_runner_reads_two_statements(statements):
    assert len(statements) == 2


def test_every_statement_can_run_again_on_the_next_deploy(statements):
    assert statements[0].startswith("ALTER TABLE applications ADD COLUMN IF NOT EXISTS ")
    assert statements[1].startswith("COMMENT ON COLUMN ")
    assert "DROP" not in Path(MIGRATION).read_text(encoding="utf-8").upper()


def test_the_column_is_a_nullable_timestamp_with_no_default(statements):
    assert statements[0] == "ALTER TABLE applications ADD COLUMN IF NOT EXISTS decision_emailed_at timestamptz;"
    assert "NOT NULL" not in statements[0] and "DEFAULT" not in statements[0]


def test_the_column_is_commented(statements):
    assert statements[1].startswith("COMMENT ON COLUMN applications.decision_emailed_at IS '")
