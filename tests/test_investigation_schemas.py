import json
from collections.abc import Callable
from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from data_quality_copilot.schemas import (
    InvestigationReport,
    InvestigationSummary,
    RuleAnalysis,
)


@pytest.mark.parametrize(
    ("total_rules", "passed_rules", "failed_rules"),
    [(2, 1, 1), (0, 0, 0)],
)
def test_valid_investigation_summary(
    total_rules: int, passed_rules: int, failed_rules: int
) -> None:
    summary = InvestigationSummary(
        total_rules=total_rules,
        passed_rules=passed_rules,
        failed_rules=failed_rules,
    )

    assert summary.total_rules == total_rules
    assert summary.passed_rules == passed_rules
    assert summary.failed_rules == failed_rules


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("total_rules", -1, "greater_than_equal"),
        ("total_rules", "1", "int_type"),
        ("total_rules", True, "int_type"),
        ("total_rules", 1.0, "int_type"),
    ],
)
def test_summary_rejects_invalid_rule_count(
    field: str, value: object, error_type: str
) -> None:
    values = {"total_rules": 1, "passed_rules": 1, "failed_rules": 0}
    values[field] = value

    with pytest.raises(ValidationError) as exc_info:
        InvestigationSummary(**values)

    error = next(error for error in exc_info.value.errors() if error["loc"] == (field,))
    assert error["type"] == error_type


@pytest.mark.parametrize("rule_name", [""])
def test_rule_analysis_rejects_invalid_rule_name(rule_name: str) -> None:
    with pytest.raises(ValidationError):
        RuleAnalysis(rule_name=rule_name, analysis="A useful explanation.")


@pytest.mark.parametrize("analysis", ["", "   "])
def test_rule_analysis_rejects_empty_analysis(
    analysis: str,
) -> None:
    with pytest.raises(ValidationError) as exc_info:
        RuleAnalysis(
            rule_name="age_validity",
            analysis=analysis,
        )

    errors = exc_info.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == ("analysis",)
    assert errors[0]["type"] == "string_too_short"


def test_rule_analysis_normalizes_analysis_whitespace() -> None:
    result = RuleAnalysis(
        rule_name="age_validity",
        analysis="  Found null values.  \n",
    )

    assert result.analysis == "Found null values."


def test_summary_rejects_inconsistent_counts() -> None:
    with pytest.raises(ValidationError):
        InvestigationSummary(total_rules=3, passed_rules=2, failed_rules=0)


@pytest.fixture
def valid_report_dict() -> dict[str, object]:
    return {
        "quality_result": {
            "dataset_name": "customers",
            "results": [
                {
                    "rule_name": "email_completeness",
                    "quality_result": {
                        "dataset_name": "customers",
                        "failed_rows": 0,
                        "total_rows": 100,
                        "threshold": 0.05,
                        "failure_rate": 0.0,
                        "passed": True,
                    },
                },
                {
                    "rule_name": "age_validity",
                    "quality_result": {
                        "dataset_name": "customers",
                        "failed_rows": 10,
                        "total_rows": 100,
                        "threshold": 0.05,
                        "failure_rate": 0.10,
                        "passed": False,
                    },
                },
            ],
            "passed": False,
        },
        "analyses": [
            {
                "rule_name": "age_validity",
                "analysis": "Ten rows have invalid ages.",
            }
        ],
        "summary": {
            "total_rules": 2,
            "passed_rules": 1,
            "failed_rules": 1,
        },
    }


def test_valid_mixed_result_report_is_accepted(
    valid_report_dict: dict[str, object],
) -> None:
    report = InvestigationReport.model_validate(valid_report_dict)

    assert report.summary.total_rules == 2
    assert report.quality_result.passed is False


def test_valid_all_passed_report_is_accepted(
    valid_report_dict: dict[str, object],
) -> None:
    import copy

    report_data = copy.deepcopy(valid_report_dict)
    quality_result = report_data["quality_result"]
    quality_result["results"][1]["quality_result"].update(
        failed_rows=0,
        failure_rate=0.0,
        passed=True,
    )
    quality_result["passed"] = True
    report_data["analyses"] = []
    report_data["summary"] = {
        "total_rules": 2,
        "passed_rules": 2,
        "failed_rules": 0,
    }

    report = InvestigationReport.model_validate(report_data)

    assert report.quality_result.passed is True
    assert report.summary.passed_rules == 2


def _duplicate_quality_rule(data: dict[str, object]) -> None:
    quality_result = data["quality_result"]
    quality_result["results"].append(quality_result["results"][0].copy())
    data["summary"].update(total_rules=3, passed_rules=2, failed_rules=1)


def _duplicate_analysis_rule(data: dict[str, object]) -> None:
    data["analyses"].append(data["analyses"][0].copy())


@pytest.mark.parametrize(
    ("mutate", "expected_message"),
    [
        (
            lambda data: data["summary"].update(
                total_rules=3,
                passed_rules=2,
                failed_rules=1,
            ),
            "summary does not match the quality results",
        ),
        (
            lambda data: data["summary"].update(
                passed_rules=2,
                failed_rules=0,
            ),
            "summary does not match the quality results",
        ),
        (
            lambda data: data["quality_result"].update(
                passed=True,
            ),
            "quality_result.passed does not match the quality results",
        ),
        (
            _duplicate_quality_rule,
            "duplicate quality rule names are not allowed",
        ),
        (
            _duplicate_analysis_rule,
            "duplicate analysis rule names are not allowed",
        ),
        (
            lambda data: data["analyses"].clear(),
            "analyses must match the failed quality rules",
        ),
        (
            lambda data: data["analyses"].append(
                {
                    "rule_name": "email_completeness",
                    "analysis": "Unexpected analysis.",
                }
            ),
            "analyses must match the failed quality rules",
        ),
    ],
    ids=[
        "incorrect-total",
        "incorrect-passed-failed-counts",
        "incorrect-overall-status",
        "duplicate-quality-rule",
        "duplicate-analysis-rule",
        "missing-failed-rule-analysis",
        "analysis-for-passed-rule",
    ],
)
def test_report_rejects_inconsistent_data(
    valid_report_dict: dict[str, Any],
    mutate: Callable[[dict[str, Any]], None],
    expected_message: str,
) -> None:
    # Arrange
    report_data = deepcopy(valid_report_dict)
    mutate(report_data)

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        InvestigationReport.model_validate(report_data)

    errors = exc_info.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == ()
    assert errors[0]["type"] == "value_error"
    assert expected_message in errors[0]["msg"]


def test_investigation_report_dictionary_round_trip(
    valid_report_dict: dict[str, object],
) -> None:
    report = InvestigationReport.model_validate(valid_report_dict)
    dumped = report.model_dump()

    restored = InvestigationReport.model_validate(dumped)

    assert restored.model_dump() == dumped


def test_investigation_report_json_round_trip(
    valid_report_dict: dict[str, object],
) -> None:
    report = InvestigationReport.model_validate(valid_report_dict)

    json_data = report.model_dump_json()
    restored = InvestigationReport.model_validate_json(json_data)

    assert restored.model_dump(mode="json") == report.model_dump(mode="json")


@pytest.mark.parametrize("serialization_format", ["dict", "json"])
def test_tampered_report_rejected_during_deserialization(
    valid_report_dict: dict[str, object],
    serialization_format: str,
) -> None:
    report = InvestigationReport.model_validate(valid_report_dict)
    tampered_report = report.model_dump()

    tampered_report["summary"]["total_rules"] = 5
    tampered_report["summary"]["passed_rules"] = 4

    with pytest.raises(ValidationError) as exc_info:
        if serialization_format == "dict":
            InvestigationReport.model_validate(tampered_report)
        else:
            InvestigationReport.model_validate_json(json.dumps(tampered_report))
    errors = exc_info.value.errors()

    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()


def test_rule_analysis_rejects_non_string() -> None:
    with pytest.raises(ValidationError) as exc_info:
        RuleAnalysis(
            rule_name="age_validity",
            analysis=123,
        )

    error = exc_info.value.errors()[0]

    assert error["loc"] == ("analysis",)
    assert error["type"] == "string_type"
