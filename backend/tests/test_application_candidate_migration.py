from pathlib import Path

import pytest

from conftest import FUNCTIONS_DIR, load_function

MIGRATION = FUNCTIONS_DIR / "run-database-migration" / "migrations" / "015_add_application_candidate.sql"
REPEATABLE = (
    "ALTER TABLE applications ADD COLUMN IF NOT EXISTS ",
    "CREATE UNIQUE INDEX IF NOT EXISTS ",
    "COMMENT ON ",
)


@pytest.fixture
def statements(monkeypatch):
    for name in ("CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME"):
        monkeypatch.setenv(name, "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-5")
    runner = load_function("run-database-migration")
    return runner.split_statements(Path(MIGRATION).read_text(encoding="utf-8"))


def test_the_migration_runner_reads_four_statements(statements):
    assert len(statements) == 4


def test_every_statement_can_run_again_on_the_next_deploy(statements):
    for statement in statements:
        assert statement.startswith(REPEATABLE), statement
    assert "DROP" not in Path(MIGRATION).read_text(encoding="utf-8").upper()


def test_each_application_belongs_to_a_candidate(statements):
    assert statements[0] == (
        "ALTER TABLE applications ADD COLUMN IF NOT EXISTS candidate_id uuid NOT NULL "
        "REFERENCES users (user_id) ON DELETE CASCADE;"
    )


def test_a_candidate_can_apply_to_each_listing_once(statements):
    index = [statement for statement in statements if statement.startswith("CREATE UNIQUE INDEX")]
    assert index == [
        "CREATE UNIQUE INDEX IF NOT EXISTS applications_candidate_id_listing_id_index "
        "ON applications (candidate_id, listing_id);"
    ]


def test_the_new_column_and_index_are_commented(statements):
    comments = [statement for statement in statements if statement.startswith("COMMENT ON ")]
    assert [comment.split(" IS ", 1)[0] for comment in comments] == [
        "COMMENT ON COLUMN applications.candidate_id",
        "COMMENT ON INDEX applications_candidate_id_listing_id_index",
    ]


def test_one_resume_per_listing_still_holds_from_the_first_migration():
    first = (FUNCTIONS_DIR / "run-database-migration" / "migrations" / "001_create_tables_and_pgvector.sql").read_text(
        encoding="utf-8"
    )
    assert "UNIQUE (listing_id, resume_id)" in first
