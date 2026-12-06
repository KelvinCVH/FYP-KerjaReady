from pathlib import Path

import pytest

from conftest import FUNCTIONS_DIR, load_function

MIGRATIONS = FUNCTIONS_DIR / "run-database-migration" / "migrations"
MIGRATION = MIGRATIONS / "016_add_application_insight_runs.sql"
REPEATABLE = (
    "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS ",
    "ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS ",
    "ALTER TABLE agent_runs ADD CONSTRAINT ",
    "CREATE UNIQUE INDEX IF NOT EXISTS ",
    "CREATE INDEX IF NOT EXISTS ",
    "DROP INDEX IF EXISTS ",
    "ALTER INDEX IF EXISTS ",
    "COMMENT ON ",
)


@pytest.fixture
def runner(monkeypatch):
    for name in ("CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME"):
        monkeypatch.setenv(name, "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-5")
    return load_function("run-database-migration")


@pytest.fixture
def statements(runner):
    return runner.split_statements(MIGRATION.read_text(encoding="utf-8"))


def flat(statement):
    return " ".join(statement.split())


def test_the_migration_runner_reads_fourteen_statements(statements):
    assert len(statements) == 14


def test_every_statement_can_run_again_on_the_next_deploy(statements):
    for statement in statements:
        assert statement.startswith(REPEATABLE), statement
    constraints = [flat(statement) for statement in statements if "CONSTRAINT" in statement]
    for added in (statement for statement in constraints if " ADD CONSTRAINT " in statement):
        name = added.split(" ADD CONSTRAINT ", 1)[1].split(" ", 1)[0]
        dropped = f"ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS {name};"
        assert dropped in constraints and constraints.index(dropped) < constraints.index(added)


def test_each_insight_run_belongs_to_one_application(statements):
    assert flat(statements[0]) == (
        "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS application_id bigint "
        "REFERENCES applications (application_id) ON DELETE CASCADE;"
    )


def test_insight_is_an_output_type_and_only_insight_runs_have_an_application(statements):
    flattened = [flat(statement) for statement in statements]
    assert (
        "ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_output_type_check "
        "CHECK (output_type IN ('smoke_test', 'roadmap', 'insight'));"
    ) in flattened
    assert (
        "ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_application_id_check "
        "CHECK ((output_type = 'insight') = (application_id IS NOT NULL));"
    ) in flattened


def test_the_roadmap_rule_keeps_its_name_and_leaves_out_insight_runs(statements):
    flattened = [flat(statement) for statement in statements]
    create = (
        "CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_guidance_idx ON agent_runs "
        "(resume_id, role_id, output_type) WHERE status = 'running' AND application_id IS NULL;"
    )
    drop = "DROP INDEX IF EXISTS agent_runs_one_running_idx;"
    rename = "ALTER INDEX IF EXISTS agent_runs_one_running_guidance_idx RENAME TO agent_runs_one_running_idx;"
    assert flattened.index(create) < flattened.index(drop) < flattened.index(rename)


def test_migration_012_creates_its_index_only_under_the_name_016_keeps(runner):
    earlier = runner.split_statements(
        (MIGRATIONS / "012_start_roadmap_runs_from_the_api.sql").read_text(encoding="utf-8")
    )
    [create] = [statement for statement in earlier if statement.startswith("CREATE UNIQUE INDEX")]
    assert create.startswith("CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_idx ON agent_runs")


def test_one_insight_run_can_run_per_application(statements):
    assert (
        "CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_insight_idx ON agent_runs (application_id) "
        "WHERE status = 'running' AND application_id IS NOT NULL;"
    ) in [flat(statement) for statement in statements]


def test_the_latest_insight_run_is_found_by_an_index(statements):
    assert (
        "CREATE INDEX IF NOT EXISTS agent_runs_application_latest_idx ON agent_runs (application_id, created_at DESC) "
        "WHERE application_id IS NOT NULL;"
    ) in [flat(statement) for statement in statements]


def test_the_new_column_and_indexes_are_commented(statements):
    comments = [statement for statement in statements if statement.startswith("COMMENT ON ")]
    assert [comment.split(" IS ", 1)[0] for comment in comments] == [
        "COMMENT ON COLUMN agent_runs.application_id",
        "COMMENT ON INDEX agent_runs_one_running_idx",
        "COMMENT ON INDEX agent_runs_one_running_insight_idx",
        "COMMENT ON INDEX agent_runs_application_latest_idx",
    ]
