"""CV module: person detection in UAV images and video (owner: Shalmanov Assylzhan)."""
from .detector import (DEFAULT_MODE, MODES, PersonDetector, draw_detections, load_image,
                       merge_detections)
from .models import (DEFAULT_MODEL, MODELS, build_detector, choose_model, effective_mode, is_available, is_thermal,
                     weights_path)
from .schema import Detection
from .tracking import SimpleTracker, Track
from .video import VideoFinding, iter_frames, process_video

__all__ = ["DEFAULT_MODE", "DEFAULT_MODEL", "MODES", "MODELS", "Detection", "PersonDetector",
           "SimpleTracker", "Track", "VideoFinding", "build_detector", "choose_model", "draw_detections", "effective_mode",
           "is_available", "is_thermal", "iter_frames", "load_image", "merge_detections", "process_video",
           "weights_path"]
