import typing as tp

from pydantic import BaseModel, model_validator, AllowInfNan, NonNegativeFloat

from ..util import check_same_keys


type NonNegativeFiniteFloat = tp.Annotated[NonNegativeFloat, AllowInfNan(False)]


class EpsilonDelta(BaseModel):
    epsilon: NonNegativeFiniteFloat
    delta: NonNegativeFiniteFloat


type TestResults = dict[str, dict[str, EpsilonDelta]]


class AccuracyBenchmarkOutput(BaseModel):
    results: dict[int, TestResults]
    baseline_algo: str

    @model_validator(mode="after")
    def validate_results(self) -> tp.Self:
        check_same_keys(self.results)
        results_by_numeric = list(self.results.values())
        first_tests = results_by_numeric[0]
        if not first_tests:
            raise ValueError("No accuracy tests")
        for name, algorithms in first_tests.items():
            if self.baseline_algo not in algorithms:
                raise ValueError(f"Missing baseline algorithm in test {name}")
            if any(tests[name].keys() != algorithms.keys() for tests in results_by_numeric):
                raise ValueError(f"Algorithm mismatch across numeric values in test {name}")
        return self
