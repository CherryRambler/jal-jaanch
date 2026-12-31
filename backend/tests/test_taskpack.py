"""Tests for loading and checking the task pack."""
import shutil

import pytest
import yaml
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app
from app.taskpack.loader import TaskPackError, load_taskpack

DEMO_PACK = get_settings().taskpack_dir


@pytest.fixture
def pack_copy(tmp_path):
    """A throwaway copy of the demo pack that a test can break safely."""
    target = tmp_path / "pack"
    shutil.copytree(DEMO_PACK, target)
    return target


def edit_yaml(path, change):
    """Load a YAML file, let `change` modify the data, and save it again."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def rule_for(data, parameter):
    return next(r for r in data["limits"] if r["parameter"] == parameter)


# ---------- the real demo pack ----------

def test_demo_pack_loads():
    pack = load_taskpack(DEMO_PACK)

    ids = [p.id for p in pack.checklist.parameters]
    assert ids == [
        "turbidity", "ph", "total_hardness", "total_alkalinity", "chloride",
        "residual_chlorine", "iron", "nitrate", "fluoride",
    ]
    assert len(pack.rules.limits) == 8
    assert len(pack.checklist.sanitary_inspection.questions) == 10


def test_parameter_without_a_rule_gives_a_warning():
    pack = load_taskpack(DEMO_PACK)

    assert len(pack.warnings) == 1
    assert "residual_chlorine" in pack.warnings[0]


def test_no_relaxation_is_stored_as_missing_permissible():
    pack = load_taskpack(DEMO_PACK)
    nitrate = next(r for r in pack.rules.limits if r.parameter == "nitrate")

    assert nitrate.acceptable.high == 45
    assert nitrate.permissible is None


# ---------- broken packs must be rejected with a clear message ----------

def test_missing_file_is_reported(pack_copy):
    (pack_copy / "rules.yaml").unlink()

    with pytest.raises(TaskPackError, match="missing file"):
        load_taskpack(pack_copy)


def test_typo_in_a_key_is_rejected(pack_copy):
    def misspell(data):
        rule = rule_for(data, "fluoride")
        rule["acceptible"] = rule.pop("acceptable")

    edit_yaml(pack_copy / "rules.yaml", misspell)

    with pytest.raises(TaskPackError, match="rules.yaml failed validation"):
        load_taskpack(pack_copy)


def test_permissible_stricter_than_acceptable_is_rejected(pack_copy):
    edit_yaml(pack_copy / "rules.yaml", lambda d: rule_for(d, "fluoride")["permissible"].update(high=0.5))

    with pytest.raises(TaskPackError, match="stricter than acceptable"):
        load_taskpack(pack_copy)


def test_rule_for_unknown_parameter_is_rejected(pack_copy):
    edit_yaml(pack_copy / "rules.yaml", lambda d: rule_for(d, "fluoride").update(parameter="arsenic"))

    with pytest.raises(TaskPackError, match="unknown parameter 'arsenic'"):
        load_taskpack(pack_copy)


def test_unit_mismatch_is_rejected(pack_copy):
    edit_yaml(pack_copy / "rules.yaml", lambda d: rule_for(d, "fluoride").update(unit="ppm"))

    with pytest.raises(TaskPackError, match="unit 'ppm'"):
        load_taskpack(pack_copy)


def test_chart_out_of_order_is_rejected(pack_copy):
    edit_yaml(pack_copy / "checklist.yaml", lambda d: d["parameters"][0]["chart_values"].reverse())

    with pytest.raises(TaskPackError, match="increasing order"):
        load_taskpack(pack_copy)


def test_risk_bands_must_cover_every_score(pack_copy):
    edit_yaml(pack_copy / "checklist.yaml", lambda d: d["sanitary_inspection"]["risk_bands"].pop())

    with pytest.raises(TaskPackError, match="risk bands"):
        load_taskpack(pack_copy)


# ---------- the API endpoint ----------

def test_taskpack_endpoint_returns_the_pack():
    client = TestClient(create_app())

    response = client.get("/taskpack")

    assert response.status_code == 200
    body = response.json()
    assert body["checklist"]["version"] == "demo-2026-12"
    assert len(body["checklist"]["parameters"]) == 9
    assert body["warnings"] == [
        "parameter 'residual_chlorine' has no limit rule: its readings will be recorded but not judged"
    ]