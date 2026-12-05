from pathlib import Path

import yaml


CONFIG = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "frozen_benchmark_lock_v1.yaml"
)


def test_frozen_benchmark_protocol_stays_disabled_until_explicit_data_review():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    protocol = config["protocol"]
    assert protocol["status"] == "protocol_only"
    assert protocol["execution_enabled"] is False
    assert protocol["benchmark_status"] == "NOT_RUN"
    assert protocol["requires_explicit_user_review_before_execution"] is True


def test_hb_and_bilirubin_are_independent_target_specific_branches():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    branches = config["target_branches"]
    assert branches["hemoglobin"]["unit"] == "g/dL"
    assert branches["bilirubin"]["unit"] == "explicit_per_dataset"
    assert branches["hemoglobin"]["independent_experiment"] is True
    assert branches["bilirubin"]["independent_experiment"] is True
    assert set(branches["hemoglobin"]["allowed_roi_types"]) == {
        "conjunctiva", "nailbed"
    }
    assert set(branches["bilirubin"]["allowed_roi_types"]) == {
        "forehead", "sternum", "abdomen"
    }


def test_partition_and_freeze_contract_blocks_common_leakage_paths():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    partitions = config["partitions"]
    assert partitions["split_unit"] == "patient_id"
    assert set(partitions["overlap_checks"]) == {
        "patient_id", "acquisition_id", "image_id"
    }
    assert partitions["image_level_random_split_allowed"] is False
    assert partitions["test_reuse_for_model_selection_allowed"] is False
    assert config["execution_boundaries"]["evaluate_frozen_test_once"] is True
    assert config["execution_boundaries"]["missing_metadata_imputation_allowed"] is False


def test_protocol_claim_boundaries_remain_non_diagnostic():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    claims = config["claims"]
    assert claims["diagnostic_claims_allowed"] is False
    assert claims["clinical_validity_claimed_by_software_gate"] is False
    assert claims["benchmark_claimed_before_execution"] is False
