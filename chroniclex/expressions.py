"""Face/emotion presets for 2D stick characters (parameters consumed by characters.py)."""
EXPRESSIONS = {
    # eye_open 0..1, pupil (dx,dy) in eye units, brow_l/brow_r = (raise, tilt), mouth = (width, curve, open)
    "neutral":  dict(eye_open=1.0, pupil=(0, 0),   brow_l=(0.0, 0.0),  brow_r=(0.0, 0.0),   mouth=(0.5, 0.0, 0.0)),
    "awe":      dict(eye_open=1.3, pupil=(0, 0.2), brow_l=(0.5, 0.2),  brow_r=(0.5, -0.2),  mouth=(0.35, 0.0, 0.5)),
    "surprise": dict(eye_open=1.4, pupil=(0, 0),   brow_l=(0.7, 0.0),  brow_r=(0.7, 0.0),   mouth=(0.3, 0.0, 0.8)),
    "concern":  dict(eye_open=0.9, pupil=(0, -0.1),brow_l=(0.2, 0.5),  brow_r=(0.2, -0.5),  mouth=(0.45, -0.3, 0.0)),
    "curious":  dict(eye_open=1.1, pupil=(0.3, 0), brow_l=(0.6, 0.0),  brow_r=(0.1, -0.2),  mouth=(0.4, 0.1, 0.0)),
    "joy":      dict(eye_open=0.8, pupil=(0, 0),   brow_l=(0.3, 0.0),  brow_r=(0.3, 0.0),   mouth=(0.7, 0.8, 0.3)),
}
