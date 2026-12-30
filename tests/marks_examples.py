"""Independent physical examples from studies 27, 29 and 34."""

import numpy as np


def patches():
    """Five development goals and their literal probe and path coordinates."""
    position = np.arange(225)
    x, y = position % 25, position // 25

    def disc(a, radius=2):
        return (x - a % 25) ** 2 + (y - a // 25) ** 2 <= radius**2

    grids, points, hits, features, caps = [], [], [], [], []
    for i, low in enumerate([166, 161, 165, 165, 165]):
        blocks = [(104, 7), (114, 5)]
        if i < 2:
            blocks.extend([(111, 2), (116, 2)])
        else:
            blocks.extend([(111, 3), (115, 3)])
        if i >= 3:
            blocks.append((89 if i == 3 else 63, 5))
        grid = np.zeros((225, 2), np.uint8)
        grid[:, 1] = np.maximum.reduce([d * disc(z) for z, d in blocks])
        if i >= 2:
            grid[117, 1] = 2
        grid[64, 0] = 5
        grid[low, 0] = 2
        corners = [
            [104],
            [89],
            [114],
            [89, 114],
            [low - 25],
            [low - 50],
            [low - 50, low - 25],
        ]
        sites = [64, low, 106] + [path[-1] for path in corners]
        support = np.array(
            [
                [np.logical_or.reduce([disc(z, r) for z in path]) for path in corners]
                for r in (1, 2)
            ]
        )
        grids.append(grid)
        points.append(sites)
        hits.append(support)
        features.append(
            [
                [[*outer[sites], *(np.all(outer[inner]) for inner in r)] for outer in r]
                for r in support
            ]
        )
        caps.append([[min(grid[inner, 1]) for inner in r] for r in support])
    return tuple(np.asarray(z, np.uint8) for z in (grids, points, hits, features, caps))


def law(h, old, request):
    return old + (3 - h // 2 % 2) * np.maximum(0, request - old - h % 2) // 3


def paid():
    """Only rows physically available from fresh contact, with explicit missingness."""
    result = np.full((8, 17, 16), 255, np.uint8)
    d = np.arange(1, 17)
    for h in range(8):
        for m in {0, *law(h, 0, d)}:
            result[h, m] = law(h, m, d)
    return result


def surfaces(footprints, points, h):
    """Literal depth arrays. No containment tests or lookup of terminal marks."""
    touched = np.repeat(footprints.astype(bool), 16, axis=0)
    d = np.tile(np.arange(1, 17), 7)
    first = (touched * law(h, 0, d)[:, None]).astype(np.uint8)
    minima = np.stack(
        [first[:, f.astype(bool)].min(axis=1) for f in footprints], axis=1
    )
    t = np.column_stack((first[:, points], minima))
    u = np.empty((112, 112, 4), np.uint8)
    for j in range(7):
        part = slice(16 * j, 16 * (j + 1))
        region = touched[j * 16]
        old = first[:, region].min(axis=1).astype(int)
        q = law(h, old[:, None], d[part]).astype(np.uint8)
        stock = np.broadcast_to(first[:, None, :], (112, 16, 225)).copy()
        stock[:, :, region] = np.maximum(stock[:, :, region], q[:, :, None])
        u[:, part, :2] = stock[:, :, points[:2]]
        u[:, part, 2] = stock[:, :, region].min(axis=2)
        u[:, part, 3] = stock[:, :, points[3 + j]]
    return t, u
