"""Every template placeholder has a value computed from result files."""
import importlib.util
import re

import pytest

from bgllog.io import REPO_ROOT


@pytest.fixture(scope="module")
def builder():
    spec = importlib.util.spec_from_file_location("s09", REPO_ROOT / "scripts" / "s09_build_report_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_templates_render_completely(builder):
    values = builder.collect()
    for name in builder.DOCUMENTS:
        text = builder.render((REPO_ROOT / "docs" / "templates" / name).read_text(encoding="utf-8"), values)
        assert not re.search(r"\{\{[a-z0-9_]+\}\}", text), name


def test_unknown_placeholder_fails(builder):
    with pytest.raises(KeyError):
        builder.render("{{not_a_number}}", {})
