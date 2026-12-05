import numpy as np
import pytest

from smartbio.roi import ROIBox, crop, validate_roi_geometry, validate_roi_type


def test_roi_type_is_target_specific():
    validate_roi_type("hemoglobin", "conjunctiva")
    validate_roi_type("bilirubin", "forehead")
    with pytest.raises(ValueError):
        validate_roi_type("hemoglobin", "forehead")


def test_roi_geometry_accepts_valid_box():
    box = ROIBox(10, 10, 50, 50)
    validate_roi_geometry(
        box,
        image_width=100,
        image_height=100,
        min_width=8,
        min_height=8,
        min_area_fraction=0.01,
        max_area_fraction=0.95,
    )


def test_roi_geometry_rejects_tiny_box():
    with pytest.raises(ValueError, match="minimum"):
        validate_roi_geometry(
            ROIBox(1, 1, 5, 5),
            image_width=100,
            image_height=100,
        )


def test_roi_geometry_rejects_dominant_box():
    with pytest.raises(ValueError, match="area fraction"):
        validate_roi_geometry(
            ROIBox(0, 0, 100, 100),
            image_width=100,
            image_height=100,
            max_area_fraction=0.95,
        )


def test_roi_coordinates_must_be_integer_pixel_indices():
    with pytest.raises(ValueError, match="coordinates must be integers"):
        ROIBox(10.5, 10, 50, 50).validate(100, 100)


@pytest.mark.parametrize(
    ("width", "height"),
    [(100.5, 100), (100, 100.5), (True, 100)],
)
def test_image_dimensions_must_be_integers(width, height):
    with pytest.raises(ValueError, match="Image width and height must be integers"):
        ROIBox(10, 10, 50, 50).validate(width, height)


def test_image_dimensions_must_be_positive():
    with pytest.raises(ValueError, match="must be positive"):
        ROIBox(0, 0, 8, 8).validate(0, 100)


def test_crop_preserves_shape_and_values():
    image = np.arange(100 * 100 * 3, dtype=np.uint16).reshape(100, 100, 3)
    result = crop(image, ROIBox(10, 20, 30, 40))
    assert result.shape == (20, 20, 3)
    assert np.array_equal(result, image[20:40, 10:30])


@pytest.mark.parametrize(
    "value",
    [10.5, float("nan"), float("inf"), -float("inf"), True],
)
def test_roi_metadata_conversion_rejects_non_integer_values(value):
    from smartbio.roi import roi_box_from_values

    with pytest.raises(ValueError):
        roi_box_from_values(value, 10, 50, 50)


def test_roi_metadata_conversion_accepts_integral_numeric_values():
    from smartbio.roi import roi_box_from_values

    box = roi_box_from_values(10.0, 10, "50", 50)
    assert (box.x0, box.y0, box.x1, box.y1) == (10, 10, 50, 50)


@pytest.mark.parametrize(
    "value",
    [200.5, float("nan"), float("inf"), True],
)
def test_image_dimension_metadata_conversion_rejects_invalid_values(value):
    from smartbio.roi import image_dimensions_from_values

    with pytest.raises(ValueError):
        image_dimensions_from_values(value, 200)
