import re
from typing import Any


SUPPORTED_CHECKS = {
    "NOT_NULL",
    "NULL_PERCENTAGE",
    "UNIQUE",
    "COMPOSITE_UNIQUE",
    "ACCEPTED_VALUES",
    "NUMERIC_RANGE",
    "REGEX",
    "FRESHNESS",
    "ROW_COUNT",
    "EXPECTED_SCHEMA",
}


def evaluate_profile(
    check_type: str,
    config: dict[str, Any],
    profile: dict[str, Any],
    duplicate_count: int | None = None,
) -> dict[str, Any]:
    kind = check_type.upper()
    if kind not in SUPPORTED_CHECKS:
        raise ValueError(f"Unsupported check type: {check_type}")
    columns = profile.get("columns", {})
    column = config.get("column")
    stats = columns.get(column, {}) if column else {}
    if kind in {"NOT_NULL", "NULL_PERCENTAGE"}:
        if not stats:
            raise ValueError("A valid column is required")
        observed = stats["null_pct"]
        allowed = 0 if kind == "NOT_NULL" else float(config.get("max_pct", 0))
        passed = observed <= allowed
        return result(
            passed,
            {"null_pct": observed},
            {"max_pct": allowed},
            f"{column} contains {observed:.2f}% null values (limit {allowed:.2f}%).",
        )
    if kind in {"UNIQUE", "COMPOSITE_UNIQUE"}:
        if duplicate_count is None:
            raise ValueError("Uniqueness checks require a database duplicate count")
        return result(
            duplicate_count == 0,
            {"duplicate_groups": duplicate_count},
            {"duplicate_groups": 0},
            f"Found {duplicate_count} duplicate groups.",
        )
    if kind == "ACCEPTED_VALUES":
        observed = config.get("values", [])
        if not isinstance(observed, list) or not observed:
            raise ValueError("Accepted values must be a non-empty list")
        return {
            "status": "SKIPPED",
            "observed": {},
            "expected": {},
            "message": "Accepted-value scan requires database-side value comparison.",
        }
    if kind == "NUMERIC_RANGE":
        if not stats or stats.get("min") is None:
            raise ValueError("A numeric column with values is required")
        low, high = config.get("min"), config.get("max")
        actual_low, actual_high = float(stats["min"]), float(stats["max"])
        passed = (low is None or actual_low >= float(low)) and (
            high is None or actual_high <= float(high)
        )
        return result(
            passed,
            {"min": actual_low, "max": actual_high},
            {"min": low, "max": high},
            f"Observed range [{actual_low}, {actual_high}].",
        )
    if kind == "REGEX":
        pattern = config.get("pattern", "")
        if len(pattern) > 256 or re.search(r"\([^)]*[+*][^)]*\)[+*{]", pattern):
            raise ValueError("Regex is too complex or unsafe")
        re.compile(pattern)
        return {
            "status": "SKIPPED",
            "observed": {},
            "expected": {"pattern": pattern},
            "message": "Regex checks require database-side sample evaluation and are not enabled.",
        }
    if kind == "FRESHNESS":
        return {
            "status": "SKIPPED",
            "observed": {"latest": stats.get("max")},
            "expected": {"max_age_minutes": config.get("max_age_minutes")},
            "message": "Freshness evaluation is not enabled in this release.",
        }
    if kind == "ROW_COUNT":
        count = int(profile["row_count"])
        minimum, maximum = config.get("min"), config.get("max")
        passed = (minimum is None or count >= int(minimum)) and (
            maximum is None or count <= int(maximum)
        )
        return result(
            passed,
            {"row_count": count},
            {"min": minimum, "max": maximum},
            f"Observed {count} rows.",
        )
    if kind == "EXPECTED_SCHEMA":
        expected = config.get("columns", {})
        actual = {name: item["type"] for name, item in columns.items()}
        return result(
            actual == expected,
            {"columns": actual},
            {"columns": expected},
            "Dataset schema matches configured expectation."
            if actual == expected
            else "Dataset schema differs from configured expectation.",
        )
    raise ValueError(f"Unsupported check type: {kind}")


def result(
    passed: bool, observed: dict[str, Any], expected: dict[str, Any], message: str
) -> dict[str, Any]:
    return {
        "status": "PASSED" if passed else "FAILED",
        "observed": observed,
        "expected": expected,
        "message": message,
    }


def quality_score(statuses: list[str]) -> float | None:
    applicable = [s for s in statuses if s in {"PASSED", "FAILED"}]
    return 100 * applicable.count("PASSED") / len(applicable) if applicable else None
