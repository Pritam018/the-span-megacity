"""Single source of truth for the edit: 11 shots, 960 frames at 24 fps (40 s)."""
FPS = 24
LENGTHS = [96, 84, 84, 84, 90, 84, 90, 90, 84, 84, 90]
TOTAL = sum(LENGTHS)


def start(i):
    return sum(LENGTHS[:i])
