"""Load a task pack from disk, validate both files, and cross-check them."""
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from app.taskpack.models import Checklist, Rules, TaskPack


class TaskPackError(Exception):
    """The task pack is missing, unreadable, invalid or inconsistent."""


def _read_yaml(path: Path) -> dict:
    if not path.is_file():
        raise TaskPackError(f"missing file: {path}")
    try:
        # safe_load builds only plain data (dicts, lists, text, numbers, dates).
        # Plain yaml.load can run code hidden in a file, so never use it.
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise TaskPackError(f"{path.name} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise TaskPackError(f"{path.name} must start with key: value lines")
    return data


def _validate(model: type[BaseModel], path: Path) -> BaseModel:
    try:
        return model.model_validate(_read_yaml(path))
    except ValidationError as exc:
        raise TaskPackError(f"{path.name} failed validation:\n{exc}") from exc


def _cross_check(checklist: Checklist, rules: Rules) -> list[str]:
    """Errors stop loading; warnings are returned for people to read."""
    parameters = {p.id: p for p in checklist.parameters}
    errors = []
    for rule in rules.limits:
        parameter = parameters.get(rule.parameter)
        if parameter is None:
            errors.append(f"rule {rule.id} refers to unknown parameter '{rule.parameter}'")
        elif rule.unit != parameter.unit:
            errors.append(
                f"rule {rule.id} uses unit '{rule.unit}' but parameter "
                f"'{parameter.id}' uses '{parameter.unit}'"
            )
    if errors:
        raise TaskPackError("checklist.yaml and rules.yaml disagree:\n- " + "\n- ".join(errors))

    judged = {rule.parameter for rule in rules.limits}
    return [
        f"parameter '{pid}' has no limit rule: its readings will be recorded but not judged"
        for pid in parameters
        if pid not in judged
    ]


def load_taskpack(folder: Path) -> TaskPack:
    """Read checklist.yaml and rules.yaml from `folder` and return a checked TaskPack."""
    folder = Path(folder)
    checklist = _validate(Checklist, folder / "checklist.yaml")
    rules = _validate(Rules, folder / "rules.yaml")
    warnings = _cross_check(checklist, rules)
    return TaskPack(checklist=checklist, rules=rules, warnings=warnings)


@lru_cache
def load_taskpack_cached(folder: str) -> TaskPack:
    """Same as load_taskpack, but reads the files only once per folder."""
    return load_taskpack(Path(folder))