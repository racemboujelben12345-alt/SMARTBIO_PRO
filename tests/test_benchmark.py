import json
import numpy as np

from smartbio.benchmark import build_benchmark_report


def test_benchmark_report_is_reproducible_and_serializable():
    # One reference target per patient: images of a patient share it.
    y = np.repeat(np.arange(10.0, 90.0, 10.0), 2)
    p = y + np.array([1, -1, -1, 2, -1, 2, 1, 0, -2, 1, 0, 3, 2, -2, 1, 1], dtype=float)
    groups = [f"p{i}" for i in range(1, 9) for _ in range(2)]

    a = build_benchmark_report(
        y, p, groups,
        manifest_hash="abc123",
        n_bootstrap=250,
        n_permutations=250,
        random_state=8,
    )
    b = build_benchmark_report(
        y, p, groups,
        manifest_hash="abc123",
        n_bootstrap=250,
        n_permutations=250,
        random_state=8,
    )

    assert a == b
    payload = json.loads(a.to_json())
    assert payload["n_patients"] == 8
    assert payload["n_rows"] == 16
    assert payload["analysis_unit"] == "patient"
    assert set(payload["cluster_ci"]) == {"mae", "rmse", "r2", "pearson_r"}
    assert set(payload["permutation"]) == {"mae", "rmse"}


def test_benchmark_rejects_alignment_error():
    import pytest
    with pytest.raises(ValueError, match="align"):
        build_benchmark_report(
            [1, 2], [1], ["p1", "p2"], manifest_hash="x",
            n_bootstrap=250, n_permutations=250,
        )
