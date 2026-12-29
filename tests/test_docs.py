"""Toast shown in the documentation must be real Toast."""
import re
from pathlib import Path

import pytest

from toasted_traveller.checker import check
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.policy import Policy

ROOT = Path(__file__).parent.parent
BLOCKS = [(f"{path.name}-{i}", block) for path in (ROOT / "README.md", ROOT / "docs/LANGUAGE_SPEC.md")
          for i, block in enumerate(re.findall(r"```toast\n(.*?)```", path.read_text(encoding="utf-8"), re.S))]


@pytest.mark.parametrize("block", [b for _, b in BLOCKS], ids=[n for n, _ in BLOCKS])
def test_documentation_examples(block, tmp_path, monkeypatch):
    monkeypatch.setenv("TOAST_HOME", str(tmp_path))
    assert check(block) == []
    if "web.fetch" not in block:
        Interpreter(output=lambda text: None, policy=Policy(network=False)).run_source(block)
