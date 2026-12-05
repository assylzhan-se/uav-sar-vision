"""Geolocation of detections: image pixel -> latitude/longitude.

v0.4: a ray from the camera through the pixel is intersected with the ground (pinhole camera,
flat terrain). The gimbal pitch is taken into account: -90 = camera looks straight down
(the old nadir formula is the special case), 0 = camera looks at the horizon.
Terrain elevation is not handled (the drone height is above the take-off point).
Consistency on real DJI photos: docs/geolocation-check.md.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

METERS_PER_DEG_LAT = 111_320.0


@dataclass(frozen=True)
class Camera:
    sensor_width_mm: float   # sensor width
    focal_length_mm: float   # focal length
    image_width_px: int
    image_height_px: int


@dataclass(frozen=True)
class Telemetry:
    lat: float          # UAV latitude, degrees
    lon: float          # UAV longitude, degrees
    altitude_m: float   # height above ground, m (DJI reports height above take-off point)
    yaw_deg: float      # camera heading, 0 = north, clockwise
    pitch_deg: float = -90.0   # gimbal pitch: -90 straight down ... 0 horizon (DJI GimbalPitchDegree)


def ground_sample_distance(cam: Camera, altitude_m: float) -> float:
    """Ground sample distance in metres per pixel."""
    if altitude_m <= 0:
        raise ValueError("altitude_m must be positive")
    return (altitude_m * cam.sensor_width_mm) / (cam.focal_length_mm * cam.image_width_px)


def focal_px(cam: Camera) -> float:
    """Focal length in pixels (square pixels)."""
    return cam.focal_length_mm * cam.image_width_px / cam.sensor_width_mm


def pixel_to_ground(u: float, v: float, cam: Camera, tel: Telemetry) -> tuple[float, float]:
    """Point on the ground seen in pixel (u, v), in metres from the drone: (east, north).

    Raises ValueError when the pixel looks above the horizon (the ray never hits the ground).
    """
    if tel.altitude_m <= 0:
        raise ValueError("altitude_m must be positive")
    if not -90.0 <= tel.pitch_deg <= 0.0:
        raise ValueError("pitch_deg must be between -90 (down) and 0 (horizon)")
    f = focal_px(cam)
    x = (u - cam.image_width_px / 2) / f        # camera frame: x right, y down, z forward
    y = (v - cam.image_height_px / 2) / f
    t = math.radians(90.0 + tel.pitch_deg)      # tilt from straight down
    # ray in a frame tied to the heading: X right, Y forward, Z up
    dx, dy, dz = x, -y * math.cos(t) + math.sin(t), -y * math.sin(t) - math.cos(t)
    if dz >= -1e-9:
        raise ValueError("pixel is above the horizon")
    s = tel.altitude_m / -dz
    right, forward = s * dx, s * dy
    yaw = math.radians(tel.yaw_deg)
    east = right * math.cos(yaw) + forward * math.sin(yaw)
    north = -right * math.sin(yaw) + forward * math.cos(yaw)
    return east, north


def offset_to_latlon(lat: float, lon: float, east: float, north: float) -> tuple[float, float]:
    return (lat + north / METERS_PER_DEG_LAT,
            lon + east / (METERS_PER_DEG_LAT * math.cos(math.radians(lat))))


def pixel_to_latlon(u: float, v: float, cam: Camera, tel: Telemetry) -> tuple[float, float]:
    """Convert pixel (u, v) to geographic coordinates.

    u is the column (to the right), v is the row (downwards); origin at the top-left corner.
    """
    east, north = pixel_to_ground(u, v, cam, tel)
    return offset_to_latlon(tel.lat, tel.lon, east, north)


def footprint(cam: Camera, tel: Telemetry, max_range_m: float | None = None) -> list[tuple[float, float]]:
    """Ground area seen by the camera: corners (lat, lon) clockwise from top-left.

    For a tilted camera the upper corners may look above the horizon or very far away; they are
    moved down the image until the ground point is within max_range_m (default 10 x altitude).
    """
    limit = max_range_m or 10.0 * tel.altitude_m
    W, H = cam.image_width_px, cam.image_height_px

    def ground(u: float, v: float):
        try:
            e, n = pixel_to_ground(u, v, cam, tel)
        except ValueError:
            return None
        return (e, n) if math.hypot(e, n) <= limit else None

    corners = []
    for u, v in ((0, 0), (W, 0), (W, H), (0, H)):
        p = ground(u, v)
        k = 0
        while p is None and v < H and k < 400:    # upper corners: move down until on the ground
            v, k = v + H / 400, k + 1
            p = ground(u, v)
        if p is None:
            raise ValueError("no ground in the image")
        corners.append(offset_to_latlon(tel.lat, tel.lon, *p))
    return corners


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points in metres (used to measure geolocation error)."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
