from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "backend" / "layers" / "shared" / "python" / "kerjaready_shared"


@pytest.mark.parametrize(
    ("original", "copy"),
    [
        (ROOT / "backend" / "functions" / "assess-resume" / "skill_matching.py", SHARED / "skill_matching.py"),
        (ROOT / "knowledge-base-pipeline" / "skill_vocabulary.csv", SHARED / "skill_vocabulary.csv"),
    ],
    ids=["skill_matching.py", "skill_vocabulary.csv"],
)
def test_the_shared_layer_copy_is_byte_identical(original, copy):
    assert copy.read_bytes() == original.read_bytes(), f"Copy {original.name} to {copy} again"
