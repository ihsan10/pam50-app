from typing import Literal
from pydantic import BaseModel, Field

MAX_SAMPLES = 1000


class Sample(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    genes: dict[str, float | str | None]


class SamplesRequest(BaseModel):
    input_scale: str
    samples: list[Sample] = Field(min_length=1, max_length=MAX_SAMPLES)


class Issue(BaseModel):
    level: Literal["error", "warning"]
    code: str
    message: str
    gene: str | None = None


class ValidationReport(BaseModel):
    sample_id: str
    ok: bool
    issues: list[Issue]
    genes_present: int
    genes_expected: int
    z_sample_mean: float | None = None


class Prediction(BaseModel):
    sample_id: str
    subtype: str | None
    probabilities: dict[str, float] | None
    confidence: float | None
    uncertain: bool | None
    runner_up: str | None
    validation: ValidationReport


class ExplainRequest(BaseModel):
    input_scale: str
    sample: Sample
    target: str | None = None  # class to explain; default = predicted


class Contribution(BaseModel):
    gene: str
    value: float
    contribution: float
    group: str
    cohort_median: float


class ExplainResponse(BaseModel):
    sample_id: str
    target: str
    base_value: float
    contributions: list[Contribution]


class ProjectResponse(BaseModel):
    sample_id: str
    x: float
    y: float
