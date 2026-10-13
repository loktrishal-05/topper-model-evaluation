from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class LoginInput(Strict):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class CaseInput(Strict):
    id: str = Field(min_length=1, max_length=100)
    input: str = Field(min_length=1, max_length=20000)
    reference: str = Field(default='', max_length=20000)
    baseline: str | None = Field(default=None, max_length=20000)
    candidate: str | None = Field(default=None, max_length=20000)
    tags: list[str] = Field(default_factory=list, max_length=20)
    reference_artifacts: list[str] = Field(default_factory=list, max_length=2000)
    baseline_artifact: str | None = None
    candidate_artifact: str | None = None

    @model_validator(mode='after')
    def validate_tags(self):
        if any(not tag.strip() or len(tag) > 80 for tag in self.tags):
            raise ValueError('Tags must contain 1–80 characters.')
        self.tags = list(dict.fromkeys(tag.strip() for tag in self.tags))
        return self


class ReferenceCollectionInput(Strict):
    real_images: bool
    suitability: str = Field(min_length=20, max_length=3000)


class DatasetInput(Strict):
    name: str = Field(min_length=2, max_length=150)
    task: Literal['summarization', 'translation', 'text-to-image'] = 'summarization'
    cases: list[CaseInput] = Field(min_length=2, max_length=10000)
    reference_collection: ReferenceCollectionInput | None = None
    synthetic: bool = False

    @model_validator(mode='after')
    def unique_ids(self):
        if len({c.id for c in self.cases}) != len(self.cases):
            raise ValueError('Case IDs must be unique.')
        if self.task != 'text-to-image' and any(not c.reference for c in self.cases):
            raise ValueError('Text datasets require a nonempty reference for each case.')
        if self.task != 'text-to-image' and len(self.cases) > 2000:
            raise ValueError('Text benchmarks support at most 2000 cases.')
        return self


class ModelInput(Strict):
    name: str = Field(min_length=2, max_length=120)
    provider: str = Field(default='Imported', min_length=1, max_length=100)
    revision: str = Field(min_length=1, max_length=200)
    config: dict = Field(default_factory=dict)


class GateInput(Strict):
    min_cases: int = Field(default=30, ge=2, le=10000)
    quality_metric: Literal['bleu', 'rouge1', 'rouge2', 'rougeL', 'bertscore', 'clipscore', 'fid', 'inception'] = 'rougeL'
    min_delta: float = Field(default=0, ge=-100, le=100, allow_inf_nan=False)
    require_ci: bool = False
    min_reviewers: int = Field(default=2, ge=0, le=100)
    min_review_cases: int = Field(default=5, ge=0, le=2000)
    protected_slices: list[str] = Field(default_factory=list, max_length=20)


class OutputInput(Strict):
    id: str = Field(min_length=1, max_length=100)
    output: str = Field(max_length=20000)


class ExperimentInput(Strict):
    name: str = Field(min_length=2, max_length=150)
    dataset_id: str
    baseline_id: str
    candidate_id: str
    metrics: list[Literal['bleu', 'rouge1', 'rouge2', 'rougeL', 'bertscore', 'clipscore', 'fid', 'inception']] = Field(default=['bleu', 'rouge1', 'rouge2', 'rougeL'], min_length=1, max_length=5)
    seed: int = Field(default=42, ge=0, le=2147483647)
    gates: GateInput = Field(default_factory=GateInput)
    baseline_outputs: list[OutputInput] | None = Field(default=None, max_length=10000)
    candidate_outputs: list[OutputInput] | None = Field(default=None, max_length=10000)
    output_source: Literal['import', 'generate'] = 'import'

    @model_validator(mode='after')
    def verify(self):
        if self.baseline_id == self.candidate_id:
            raise ValueError('Choose different registered model versions.')
        if self.gates.quality_metric not in self.metrics:
            raise ValueError('The quality-gate metric must be included in the evaluation.')
        if len(set(self.metrics)) != len(self.metrics):
            raise ValueError('Metrics must be unique.')
        return self


class RatingInput(Strict):
    assignment_id: str
    choice: Literal['A', 'B', 'tie', 'cannot_determine']
    scores: dict[str, int]
    note: str = Field(default='', max_length=3000)

    @model_validator(mode='after')
    def rubric(self):
        expected = {'A_faithfulness', 'A_clarity', 'B_faithfulness', 'B_clarity'}
        if set(self.scores) != expected or any(not 1 <= value <= 5 for value in self.scores.values()):
            raise ValueError('Rate faithfulness and clarity for both outputs on the 1–5 scale.')
        return self


class FailureInput(Strict):
    case_id: str
    category: Literal['hallucination', 'omission', 'bias', 'unsafe', 'format', 'other']
    severity: Literal['low', 'medium', 'high', 'critical']
    evidence: str = Field(min_length=5, max_length=3000)


class MemberInput(Strict):
    email: str = Field(min_length=3, max_length=254)
    name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=12, max_length=256)
    role: Literal['owner', 'reviewer'] = 'reviewer'


class StudyInput(Strict):
    sample_size: int = Field(ge=2, le=2000)
    seed: int = Field(default=42, ge=0, le=2147483647)
    rubric_version: Literal['faithfulness-clarity-v1', 'image-alignment-quality-v1'] | None = None


class CorrectionInput(Strict):
    rating_id: str
    expected_revision: int = Field(default=0, ge=0)
    choice: Literal['A', 'B', 'tie', 'cannot_determine']
    scores: dict[str, int]
    note: str = Field(default='', max_length=3000)
    reason: str = Field(min_length=10, max_length=3000)

    @model_validator(mode='after')
    def rubric(self):
        RatingInput(assignment_id=self.rating_id, choice=self.choice, scores=self.scores, note=self.note)
        return self


class AdjudicationInput(Strict):
    case_id: str
    evidence_checksum: str
    choice: Literal['baseline', 'candidate', 'tie', 'cannot_determine']
    reason: str = Field(min_length=10, max_length=3000)


class ExceptionInput(Strict):
    check_name: str = Field(min_length=2, max_length=160)
    reason: str = Field(min_length=20, max_length=3000)


class ProjectInput(Strict):
    name: str = Field(min_length=2, max_length=150)


class MembershipInput(Strict):
    email: str = Field(min_length=3, max_length=254)
    role: Literal['owner', 'reviewer'] = 'reviewer'


class PasswordInput(Strict):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)
