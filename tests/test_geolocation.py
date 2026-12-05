import math

import pytest

from sar_vision.geolocation import (
    Camera, Telemetry, ground_sample_distance, haversine_m, pixel_to_latlon,
)

# Example camera parameters (approximately a 4/3-inch sensor); replace with the real UAV camera specs
CAM = Camera(sensor_width_mm=17.3, focal_length_mm=12.29, image_width_px=5280, image_height_px=3956)
TEL = Telemetry(lat=44.8521, lon=65.5024, altitude_m=50.0, yaw_deg=0.0)


def test_gsd_positive_and_reasonable():
    gsd = ground_sample_distance(CAM, 50.0)
    assert 0.005 < gsd < 0.05  # between 0.5 and 5 cm per pixel


def test_gsd_rejects_non_positive_altitude():
    with pytest.raises(ValueError):
        ground_sample_distance(CAM, 0)


def test_center_pixel_maps_to_drone_position():
    lat, lon = pixel_to_latlon(CAM.image_width_px / 2, CAM.image_height_px / 2, CAM, TEL)
    assert haversine_m(lat, lon, TEL.lat, TEL.lon) < 0.01


def test_top_of_frame_is_north_when_yaw_zero():
    lat, lon = pixel_to_latlon(CAM.image_width_px / 2, 0, CAM, TEL)
    assert lat > TEL.lat
    assert math.isclose(lon, TEL.lon, abs_tol=1e-9)


def test_yaw_90_top_of_frame_is_east():
    tel = Telemetry(TEL.lat, TEL.lon, TEL.altitude_m, yaw_deg=90.0)
    lat, lon = pixel_to_latlon(CAM.image_width_px / 2, 0, CAM, tel)
    assert lon > TEL.lon
    assert math.isclose(lat, TEL.lat, abs_tol=1e-7)


def test_offset_distance_matches_gsd():
    gsd = ground_sample_distance(CAM, TEL.altitude_m)
    lat, lon = pixel_to_latlon(CAM.image_width_px / 2 + 1000, CAM.image_height_px / 2, CAM, TEL)
    assert math.isclose(haversine_m(lat, lon, TEL.lat, TEL.lon), 1000 * gsd, rel_tol=0.01)


# ---- v0.4: tilted camera (ray / ground intersection) and footprint --------------------
from sar_vision.geolocation import footprint, pixel_to_ground


def test_nadir_ray_model_equals_the_old_gsd_formula():
    cam = Camera(17.3, 12.29, 5472, 3648)
    tel = Telemetry(43.2, 76.9, 50.0, 30.0)                       # pitch -90 by default
    gsd = ground_sample_distance(cam, 50.0)
    e, n = pixel_to_ground(5472 / 2 + 1000, 3648 / 2, cam, tel)  # 1000 px to the right
    assert math.hypot(e, n) == pytest.approx(1000 * gsd, rel=1e-9)


def test_tilted_camera_looks_further_forward():
    cam = Camera(17.3, 12.29, 4000, 3000)
    down = Telemetry(43.2, 76.9, 50.0, 0.0, -90.0)
    tilted = Telemetry(43.2, 76.9, 50.0, 0.0, -45.0)
    e, n = pixel_to_ground(2000, 1500, cam, tilted)               # image centre
    assert e == pytest.approx(0, abs=1e-9)
    assert n == pytest.approx(50.0, rel=1e-9)                     # 45 deg: as far as high
    assert pixel_to_ground(2000, 1500, cam, down) == pytest.approx((0, 0), abs=1e-9)
    # a person lower in the image is closer to the drone
    assert pixel_to_ground(2000, 2500, cam, tilted)[1] < 50.0 < pixel_to_ground(2000, 500, cam, tilted)[1]


def test_pixel_above_the_horizon_is_rejected():
    cam = Camera(17.3, 12.29, 4000, 3000)
    tel = Telemetry(43.2, 76.9, 50.0, 0.0, -10.0)
    with pytest.raises(ValueError):
        pixel_to_ground(2000, 0, cam, tel)                         # top row looks at the sky
    with pytest.raises(ValueError):
        pixel_to_ground(2000, 1500, cam, Telemetry(43.2, 76.9, 50.0, 0.0, 10.0))


def test_footprint_of_a_nadir_camera_is_a_rectangle_around_the_drone():
    cam = Camera(17.3, 12.29, 4000, 3000)
    tel = Telemetry(43.2, 76.9, 50.0, 0.0)
    pts = footprint(cam, tel)
    w = haversine_m(*pts[0], *pts[1])
    h = haversine_m(*pts[1], *pts[2])
    assert w == pytest.approx(50 * 17.3 / 12.29, rel=5e-3)          # ~70 m wide at 50 m
    assert h == pytest.approx(w * 3 / 4, rel=5e-3)
    assert pts[0][0] > tel.lat and pts[2][0] < tel.lat             # top edge north, bottom south


def test_footprint_of_a_tilted_camera_is_limited():
    cam = Camera(17.3, 12.29, 4000, 3000)
    tel = Telemetry(43.2, 76.9, 50.0, 0.0, -20.0)                 # top of the frame is the sky
    pts = footprint(cam, tel)
    far = max(haversine_m(tel.lat, tel.lon, *p) for p in pts)
    assert far <= 10 * 50 + 1
