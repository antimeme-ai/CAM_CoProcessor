"""Independent, addressed experiment streams."""

from enum import IntEnum

import numpy as np


class Purpose(IntEnum):
    LAW = 1
    PIECES = 2
    CROSS = 3
    WEIGHTS = 4
    RESAMPLE = 5
    MIXTURE = 6


def stream(purpose, split, family, task, repeat=0, start=0):
    return np.random.Generator(
        np.random.PCG64(
            np.random.SeedSequence(
                [5417, int(Purpose(purpose)), split, family, task, repeat, start]
            )
        )
    )
