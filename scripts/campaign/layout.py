"""Small numeric spaces shared with the Rust campaign tool."""

from itertools import combinations_with_replacement

import numpy as np

# h describes a multiset of replies on distinct earlier high pieces.
H = tuple(t for d in range(5) for t in combinations_with_replacement(range(6), d))
INDEX = {t: i for i, t in enumerate(H)}
COUNTS = np.array([np.bincount(h, minlength=6) for h in H], np.int16)
NEXT = np.array(
    [[INDEX[tuple(sorted((*h, j)))] for j in range(6)] for h in H[:84]], np.int16
)
PAIRS = np.array(H[7:28], np.int16)
STATES = np.array(
    [
        (i, a, k - a)
        for i, h in enumerate(H[:84])
        for k in range(1, 5 - len(h))
        for a in range(k + 1)
    ],
    np.int16,
)
ROW = np.full((84, 5, 5), -1, np.int16)
ROW[tuple(STATES.T)] = np.arange(len(STATES))
LEFT = STATES[:, 1:].sum(axis=1)
ACTIVE = (STATES[:, 0] == 0) | (LEFT != 1)


def validate_policy(data):
    data = np.asarray(data)
    if data.shape[-1:] != (285,) or data.dtype != np.uint8 or not data.size:
        raise ValueError("expected 285 action bytes per policy")
    action = data & 3
    valid = ((action == 2) & (STATES[:, 1] > 0)) | ((action == 3) & (STATES[:, 2] > 0))
    allowed = (data == 0) | (valid & (data <= np.where(LEFT == 2, 31, 3)))
    if not np.all(allowed):
        raise ValueError("action or continuation is unavailable in this state")
