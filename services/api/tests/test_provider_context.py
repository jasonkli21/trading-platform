"""Check the actual runtime layout against the Docker deny-by-default context."""

from pathlib import Path


def test_runtime_context():
    root = Path(__file__).resolve().parents[3]
    rules = (root / ".dockerignore").read_text().splitlines()
    assert rules[0] == "**"
    for file in (root / "services/api/app").rglob("*.py"):
        assert f"!{file.parent.relative_to(root)}/*.py" in rules
    assert all(line.endswith(".py") for line in rules if line.startswith("!services/api/app"))
    assert "COPY services/api/app/ ./app/" in (root / "Dockerfile").read_text()
    assert {line for line in rules if line.startswith("!apps/web/src")} == {
        "!apps/web/src/*.ts",
        "!apps/web/src/*.tsx",
        "!apps/web/src/*.css",
    }
