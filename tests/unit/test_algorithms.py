import pytest

from datapulse.anomaly.volume import detect_volume_anomaly
from datapulse.core.security import CredentialCipher
from datapulse.quality.engine import evaluate_profile, quality_score


def test_volume_anomaly_waits_for_baseline():
    assert detect_volume_anomaly(4, [1, 2])["status"] == "LEARNING"


def test_volume_anomaly_detects_drop_against_median_and_mad():
    result = detect_volume_anomaly(700, [10_000, 10_200, 9_950, 10_100, 10_050])
    assert result["status"] == "ANOMALOUS"
    assert result["baseline"] == 10_050
    assert result["absolute_change"] == -9_350


def test_constant_baseline_uses_fallback_without_zero_division():
    assert detect_volume_anomaly(0, [0, 0, 0])["status"] == "NORMAL"
    assert detect_volume_anomaly(100, [0, 0, 0])["status"] == "ANOMALOUS"


def test_normal_observation_is_not_anomalous():
    assert (
        detect_volume_anomaly(10_110, [10_000, 10_200, 9_950, 10_100, 10_050])["status"] == "NORMAL"
    )


def test_empty_history_is_learning():
    result = detect_volume_anomaly(0, [])
    assert result["status"] == "LEARNING"
    assert result["baseline"] is None


def test_null_percentage_pass_and_fail():
    profile = {"columns": {"email": {"null_pct": 2.5}}}
    assert (
        evaluate_profile("NULL_PERCENTAGE", {"column": "email", "max_pct": 3}, profile)["status"]
        == "PASSED"
    )
    assert evaluate_profile("NOT_NULL", {"column": "email"}, profile)["status"] == "FAILED"


def test_unique_and_composite_check_use_database_duplicate_count():
    assert evaluate_profile("UNIQUE", {"column": "id"}, {}, 0)["status"] == "PASSED"
    assert (
        evaluate_profile("COMPOSITE_UNIQUE", {"columns": ["a", "b"]}, {}, 2)["status"] == "FAILED"
    )


def test_numeric_range_and_row_count():
    profile = {"row_count": 5, "columns": {"amount": {"min": "2", "max": "8"}}}
    assert (
        evaluate_profile("NUMERIC_RANGE", {"column": "amount", "min": 1, "max": 9}, profile)[
            "status"
        ]
        == "PASSED"
    )
    assert evaluate_profile("ROW_COUNT", {"min": 10}, profile)["status"] == "FAILED"


def test_schema_comparison_and_unsupported_kind():
    profile = {"columns": {"id": {"type": "integer"}}}
    assert (
        evaluate_profile("EXPECTED_SCHEMA", {"columns": {"id": "integer"}}, profile)["status"]
        == "PASSED"
    )
    with pytest.raises(ValueError, match="Unsupported"):
        evaluate_profile("USER_SQL", {}, profile)


def test_regex_rejects_nested_quantifier():
    with pytest.raises(ValueError, match="unsafe"):
        evaluate_profile("REGEX", {"pattern": "(a+)+"}, {"columns": {"v": {}}})


def test_deferred_freshness_is_skipped_not_passed():
    result = evaluate_profile("FRESHNESS", {"column": "created_at"}, {"columns": {}})
    assert result["status"] == "SKIPPED"


def test_quality_score_excludes_skipped_errors_and_warnings():
    assert quality_score(["PASSED", "FAILED", "SKIPPED", "ERROR", "WARNING"]) == 50
    assert quality_score(["SKIPPED"]) is None


def test_credential_encryption_roundtrip_and_wrong_key():
    cipher = CredentialCipher("MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
    encrypted = cipher.encrypt("source-secret")
    assert encrypted != "source-secret"
    assert cipher.decrypt(encrypted) == "source-secret"
    with pytest.raises(ValueError, match="cannot be decrypted"):
        CredentialCipher("MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=").decrypt(encrypted)


def test_invalid_fernet_key_is_rejected():
    with pytest.raises(ValueError, match="valid Fernet"):
        CredentialCipher("not-a-key")
