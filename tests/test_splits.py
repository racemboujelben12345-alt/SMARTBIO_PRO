import hashlib

import pandas as pd
import pytest

from smartbio.splits import (
    assert_no_content_overlap,
    assert_no_patient_overlap,
    content_aware_split,
    patient_split,
    unseen_device_split,
)


def _frame(n_patients=20):
    return pd.DataFrame({
        "patient_id": [f"P{i:03d}" for i in range(n_patients) for _ in range(2)],
        "image_id": [f"I{i:03d}_{j}" for i in range(n_patients) for j in range(2)],
        "device_model": ["Phone A" if i % 2 == 0 else "Phone B" for i in range(n_patients) for _ in range(2)],
    })


def test_patient_split_is_deterministic_and_disjoint():
    frame = _frame()
    first = patient_split(frame, seed=17)
    second = patient_split(frame, seed=17)
    assert [x["image_id"].tolist() for x in first] == [x["image_id"].tolist() for x in second]
    assert all(not x.empty for x in first)
    assert_no_patient_overlap(*first)


@pytest.mark.parametrize("missing_id", [None, ""])
def test_patient_split_rejects_missing_or_empty_patient_ids(missing_id):
    frame = _frame()
    frame.loc[frame.index[0], "patient_id"] = missing_id
    with pytest.raises(ValueError, match="patient_id contains"):
        patient_split(frame)


def test_patient_split_rejects_missing_patient_column():
    with pytest.raises(ValueError, match="Missing required column"):
        patient_split(pd.DataFrame({"image_id": ["I1", "I2", "I3", "I4"]}))


def test_patient_split_rejects_too_few_patients():
    with pytest.raises(ValueError, match="At least 4 distinct patients"):
        patient_split(_frame(3))


def test_patient_split_rejects_fractions_that_produce_empty_partition():
    with pytest.raises(ValueError, match="Not enough patient groups|empty partition"):
        patient_split(_frame(4), train_size=0.9, val_size=0.05)


def test_assert_no_patient_overlap_fails_on_overlap():
    frame = _frame()
    train = frame[frame["patient_id"].isin(["P000", "P001"])]
    val = frame[frame["patient_id"].isin(["P001", "P002"])]
    test = frame[frame["patient_id"].isin(["P003", "P004"])]
    with pytest.raises(AssertionError, match="leakage"):
        assert_no_patient_overlap(train, val, test)


def test_unseen_device_split_removes_all_held_out_patients_from_train():
    frame = pd.DataFrame([
        {"patient_id": "P1", "image_id": "a", "device_model": "A"},
        {"patient_id": "P1", "image_id": "b", "device_model": "B"},
        {"patient_id": "P2", "image_id": "c", "device_model": "A"},
        {"patient_id": "P3", "image_id": "d", "device_model": "B"},
    ])
    train, test = unseen_device_split(frame, "A")
    assert set(test["patient_id"]) == {"P1", "P2"}
    assert set(train["patient_id"]) == {"P3"}
    assert not (set(train["patient_id"]) & set(test["patient_id"]))


def test_unseen_device_split_rejects_unknown_patient_identity():
    frame = _frame()
    frame.loc[frame.index[0], "patient_id"] = None
    with pytest.raises(ValueError, match="patient_id contains missing"):
        unseen_device_split(frame, "Phone A")


def test_unseen_device_split_rejects_unknown_device_metadata():
    frame = _frame()
    frame.loc[frame.index[0], "device_model"] = None
    with pytest.raises(ValueError, match="device_model contains"):
        unseen_device_split(frame, "Phone A")


# Content-aware split regression tests


def _content_frame():
    rows = []
    shared_hash = hashlib.sha256(b"shared-image").hexdigest()

    for i in range(12):
        digest = (
            shared_hash
            if i in (0, 1)
            else hashlib.sha256(f"image-{i}".encode()).hexdigest()
        )
        rows.append({
            "patient_id": f"P{i:03d}",
            "image_id": f"I{i:03d}",
            "sha256": digest,
        })

    return pd.DataFrame(rows)


def test_content_aware_split_is_deterministic_and_preserves_all_rows():
    frame = _content_frame()
    original = frame.copy(deep=True)

    first = content_aware_split(frame, seed=42)
    second = content_aware_split(frame, seed=42)

    first_ids = [part["image_id"].tolist() for part in first]
    second_ids = [part["image_id"].tolist() for part in second]

    assert first_ids == second_ids
    assert all(not part.empty for part in first)
    assert sum(len(part) for part in first) == len(frame)

    retained_ids = [
        image_id
        for part in first
        for image_id in part["image_id"]
    ]
    assert sorted(retained_ids) == sorted(frame["image_id"].tolist())

    # The two patients sharing identical image content must stay together.
    locations = [
        index
        for index, part in enumerate(first)
        if {"P000", "P001"}.issubset(set(part["patient_id"]))
    ]
    assert len(locations) == 1

    pd.testing.assert_frame_equal(frame, original)
    assert_no_content_overlap(*first)


def test_content_aware_split_rejects_invalid_sha256():
    frame = _content_frame()
    frame.loc[0, "sha256"] = "not-a-valid-sha256"

    with pytest.raises(ValueError, match="valid SHA-256"):
        content_aware_split(frame)


def test_assert_no_content_overlap_rejects_duplicate_hashes():
    digest = hashlib.sha256(b"duplicate").hexdigest()

    train = pd.DataFrame([{"patient_id": "P1", "sha256": digest}])
    val = pd.DataFrame([{"patient_id": "P2", "sha256": digest}])
    test = pd.DataFrame([{
        "patient_id": "P3",
        "sha256": hashlib.sha256(b"other").hexdigest(),
    }])

    with pytest.raises(AssertionError, match="Exact image content leakage"):
        assert_no_content_overlap(train, val, test)


def test_assert_no_content_overlap_rejects_invalid_sha256():
    train = pd.DataFrame([{"patient_id": "P1", "sha256": "invalid"}])
    val = pd.DataFrame([{
        "patient_id": "P2",
        "sha256": hashlib.sha256(b"valid").hexdigest(),
    }])
    test = pd.DataFrame([{
        "patient_id": "P3",
        "sha256": hashlib.sha256(b"other").hexdigest(),
    }])

    with pytest.raises(ValueError, match="valid SHA-256"):
        assert_no_content_overlap(train, val, test)


def test_content_aware_split_prevents_patient_and_hash_overlap():

    rows = []
    for patient_number in range(20):
        patient = f"P{patient_number:03d}"
        for image_number in range(2):
            rows.append({
                "patient_id": patient,
                "image_id": f"{patient}_{image_number}",
                "sha256": f"{patient_number:02x}{image_number:02x}" + "a" * 60,
            })

    frame = pd.DataFrame(rows)
    original = frame.copy(deep=True)
    train, val, test = content_aware_split(frame, seed=42)

    assert_no_content_overlap(train, val, test)
    assert len(train) + len(val) + len(test) == len(frame)
    assert frame.equals(original)


def test_content_aware_split_keeps_transitively_linked_patients_together():

    rows = []
    for patient_number in range(20):
        patient = f"P{patient_number:03d}"
        for image_number in range(2):
            rows.append({
                "patient_id": patient,
                "image_id": f"{patient}_{image_number}",
                "sha256": f"{patient_number * 2 + image_number + 1:064x}",
            })

    # A-B share one image; B-C share another image.
    rows[1]["sha256"] = "a" * 64
    rows[2]["sha256"] = "a" * 64
    rows[3]["sha256"] = "b" * 64
    rows[4]["sha256"] = "b" * 64

    frame = pd.DataFrame(rows)
    train, val, test = content_aware_split(frame, seed=42)

    linked = {"P000", "P001", "P002"}
    memberships = [set(part["patient_id"]) & linked for part in (train, val, test)]
    non_empty = [members for members in memberships if members]

    assert len(non_empty) == 1
    assert non_empty[0] == linked


def test_content_aware_split_rejects_missing_or_invalid_hashes():

    frame = pd.DataFrame({
        "patient_id": [f"P{i:03d}" for i in range(20)],
        "sha256": ["a" * 64] * 19 + [None],
    })

    with pytest.raises(ValueError, match="valid SHA-256"):
        content_aware_split(frame)


def test_content_aware_split_rejects_too_few_patients():

    frame = pd.DataFrame({
        "patient_id": ["P1", "P2", "P3"],
        "sha256": ["a" * 64, "b" * 64, "c" * 64],
    })

    with pytest.raises(ValueError, match="At least 4 distinct patients"):
        content_aware_split(frame)
