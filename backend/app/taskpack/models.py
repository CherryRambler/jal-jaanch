"""Pydantic models that describe a task pack.

A task pack is two YAML files:
- checklist.yaml: what the tester must do (sampling points, tests, inspection)
- rules.yaml: how each result is judged (limits, timing, actions)

Every model forbids unknown keys, so a typo in a YAML file is an error
instead of a silently ignored setting.
"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# What the rules engine may ask for when a result breaks a rule.
Action = Literal["lab_referral", "lab_referral_and_alert"]


class StrictModel(BaseModel):
    """Base for every task-pack model: no unknown keys, no changes after loading."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _require_unique(values: list[str], what: str) -> None:
    duplicates = sorted({v for v in values if values.count(v) > 1})
    if duplicates:
        raise ValueError(f"duplicate {what} id(s): {', '.join(duplicates)}")


# ---------- checklist.yaml ----------

class GPS(StrictModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class SamplingPoint(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    kind: Literal["hand_pump", "tap", "well", "tank", "other"]
    gps: GPS | None = None
    max_distance_m: float | None = Field(default=None, gt=0)


class Parameter(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    name: str
    unit: str
    required: bool = True
    read_window_s: tuple[int, int]
    chart_values: list[float] = Field(min_length=2)

    @model_validator(mode="after")
    def check_window_and_chart(self) -> "Parameter":
        start, end = self.read_window_s
        if not 0 <= start < end:
            raise ValueError(f"{self.id}: read_window_s must be [start, end] with 0 <= start < end")
        if self.chart_values != sorted(set(self.chart_values)):
            raise ValueError(f"{self.id}: chart_values must be in increasing order with no repeats")
        return self


class BacteriaTest(StrictModel):
    id: str
    name: str
    required: bool = True


class SanitaryQuestion(StrictModel):
    id: str
    text: str


class RiskBand(StrictModel):
    label: str
    min_yes: int = Field(ge=0)
    max_yes: int = Field(ge=0)


class SanitaryInspection(StrictModel):
    source: str
    questions: list[SanitaryQuestion] = Field(min_length=1)
    risk_bands: list[RiskBand] = Field(min_length=1)

    @model_validator(mode="after")
    def bands_cover_every_score(self) -> "SanitaryInspection":
        # Every possible score, from 0 to the number of questions,
        # must fall in exactly one band.
        for score in range(len(self.questions) + 1):
            hits = [b for b in self.risk_bands if b.min_yes <= score <= b.max_yes]
            if len(hits) != 1:
                raise ValueError(
                    f"sanitary score {score} falls in {len(hits)} risk bands; it must fall in exactly one"
                )
        return self


class Checklist(StrictModel):
    version: str
    source: str
    sampling_points: list[SamplingPoint] = Field(min_length=1)
    parameters: list[Parameter] = Field(min_length=1)
    bacteria_test: BacteriaTest
    sanitary_inspection: SanitaryInspection

    @model_validator(mode="after")
    def ids_are_unique(self) -> "Checklist":
        _require_unique([p.id for p in self.sampling_points], "sampling point")
        _require_unique([p.id for p in self.parameters], "parameter")
        _require_unique([q.id for q in self.sanitary_inspection.questions], "sanitary question")
        return self


# ---------- rules.yaml ----------

class Range(StrictModel):
    """A range of allowed values. `low` or `high` may be left out (open-ended)."""

    low: float | None = None
    high: float | None = None

    @model_validator(mode="after")
    def check_ends(self) -> "Range":
        if self.low is None and self.high is None:
            raise ValueError("a range needs a low, a high, or both")
        if self.low is not None and self.high is not None and self.low > self.high:
            raise ValueError(f"range low {self.low} is above high {self.high}")
        return self


class LimitRule(StrictModel):
    id: str
    parameter: str
    unit: str
    acceptable: Range
    permissible: Range | None = None  # None means "no relaxation"
    source: str
    effective_from: date

    @model_validator(mode="after")
    def permissible_is_not_stricter(self) -> "LimitRule":
        a, p = self.acceptable, self.permissible
        if p is None:
            return self
        if (a.low is None) != (p.low is None) or (a.high is None) != (p.high is None):
            raise ValueError(f"{self.id}: acceptable and permissible must set the same ends (low/high)")
        if a.low is not None and p.low > a.low:
            raise ValueError(f"{self.id}: permissible low {p.low} is stricter than acceptable low {a.low}")
        if a.high is not None and p.high < a.high:
            raise ValueError(f"{self.id}: permissible high {p.high} is stricter than acceptable high {a.high}")
        return self


class Policy(StrictModel):
    above_acceptable: Action
    above_permissible: Action
    conflict_chart_steps: int = Field(ge=1)


class BacteriaRule(StrictModel):
    id: str
    positive_when: Literal["black"]
    action: Action
    read_after_hours: float = Field(gt=0)
    read_before_hours: float = Field(gt=0)
    source: str

    @model_validator(mode="after")
    def window_is_ordered(self) -> "BacteriaRule":
        if self.read_after_hours >= self.read_before_hours:
            raise ValueError(f"{self.id}: read_after_hours must be less than read_before_hours")
        return self


class Rules(StrictModel):
    version: str
    policy: Policy
    limits: list[LimitRule]
    bacteria: BacteriaRule

    @model_validator(mode="after")
    def one_rule_per_parameter(self) -> "Rules":
        _require_unique([r.id for r in self.limits], "rule")
        _require_unique([r.parameter for r in self.limits], "rule parameter")
        return self


# ---------- the whole pack ----------

class TaskPack(StrictModel):
    checklist: Checklist
    rules: Rules
    warnings: list[str] = []