"""Reusable facial acting presets for animated ChronicleX characters."""

EXPRESSIONS = {
    "neutral": {
        "eye_open": 1.0, "brow_raise": 0.0, "brow_tilt": 0.0,
        "gaze": (0.0, 0.0), "mouth": "flat",
    },
    "surprise": {
        "eye_open": 1.24, "brow_raise": 0.20, "brow_tilt": 0.0,
        "gaze": (0.0, 0.04), "mouth": "surprise",
    },
    "confusion": {
        "eye_open": 1.02, "brow_raise": 0.10, "brow_tilt": 0.24,
        "gaze": (0.10, 0.0), "mouth": "worry",
    },
    "fear": {
        "eye_open": 1.18, "brow_raise": 0.23, "brow_tilt": -0.22,
        "gaze": (0.08, 0.03), "mouth": "fear",
    },
    "curiosity": {
        "eye_open": 1.12, "brow_raise": 0.11, "brow_tilt": 0.12,
        "gaze": (0.12, 0.0), "mouth": "smile",
    },
    "excitement": {
        "eye_open": 1.10, "brow_raise": 0.18, "brow_tilt": 0.0,
        "gaze": (0.0, 0.02), "mouth": "grin",
    },
    "suspicion": {
        "eye_open": 0.82, "brow_raise": 0.04, "brow_tilt": -0.24,
        "gaze": (0.18, -0.015), "mouth": "flat",
    },
    "frustration": {
        "eye_open": 0.82, "brow_raise": -0.03, "brow_tilt": 0.28,
        "gaze": (0.0, -0.015), "mouth": "frown",
    },
    "determination": {
        "eye_open": 0.90, "brow_raise": -0.02, "brow_tilt": -0.10,
        "gaze": (0.0, 0.0), "mouth": "flat",
    },
    "relief": {
        "eye_open": 0.76, "brow_raise": 0.03, "brow_tilt": 0.06,
        "gaze": (0.0, -0.02), "mouth": "smile",
    },
    "shock": {
        "eye_open": 1.28, "brow_raise": 0.25, "brow_tilt": 0.0,
        "gaze": (0.0, 0.04), "mouth": "shock",
    },
}
