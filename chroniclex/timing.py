"""Provisional timing from the narration WAV (46.55 s). Split by word count, NOT forced-aligned."""
NARRATION_SECONDS = 46.55
FPS = 30
TOTAL_FRAMES = round(NARRATION_SECONDS * FPS)   # 1397

# (id, title, first-words, word_count)  -> provisional, to be replaced with aligned word times
_BEATS = [
    ("antikythera_01", "Shipwreck underwater",        "This machine was calculating the future... In 1901, divers recovered...", 25),
    ("antikythera_02", "Diver finds bronze object",   "At first, nobody thought much of it.", 8),
    ("antikythera_03", "Researchers examine fragments", "But when researchers examined the object... hidden inside.", 14),
    ("antikythera_04", "Extreme close-up of gears",   "Dozens of tiny gears... impossibly advanced...", 16),
    ("antikythera_05", "Working reconstruction",      "And these gears weren't decorative... predict eclipses.", 30),
    ("antikythera_06", "Predicting astronomical cycles", "But here's what made it stranger... astronomical computer.", 40),
]

def provisional_ranges():
    total = sum(b[3] for b in _BEATS); t = 0.0; out = []
    for sid, title, words, n in _BEATS:
        d = NARRATION_SECONDS * n / total
        out.append(dict(id=sid, title=title, start_s=round(t, 2), end_s=round(t + d, 2),
                        start_f=round(t * FPS), end_f=round((t + d) * FPS), narration=words, provisional=True))
        t += d
    return out

def scene_range(scene_id):
    return next(r for r in provisional_ranges() if r["id"] == scene_id)
