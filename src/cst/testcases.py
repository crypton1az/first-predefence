"""Loading test cases from YAML files."""

from __future__ import annotations

from pathlib import Path

import yaml

from cst.models import TestCase


def load_cases(path: str | Path) -> list[TestCase]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return [TestCase.model_validate(item) for item in data["cases"]]
