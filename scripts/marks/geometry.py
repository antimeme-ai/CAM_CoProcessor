"""Compile a seven-path menu from the two required sites of a band map."""

from dataclasses import dataclass, fields

import numpy as np

from scripts.advance.shape import _FOOT, END, HIT, features

# Dwell supports are shared by E and the wide-only contact test in Study 29.
DWELLS = np.flatnonzero(END[:, 0] == END[:, 1])
_DISC = HIT[DWELLS].reshape(-1, 225)
# The extra all-zero column of caps is the maximum over an empty cover.
_COVER = np.full((225, _DISC.sum(axis=0).max()), len(_DISC), dtype=int)
for site, mask in enumerate(_DISC.T):
    _COVER[site, : mask.sum()] = np.flatnonzero(mask)

_x, _y = END[DWELLS, 0] % 25, END[DWELLS, 0] // 25
_sep = (_x[:, None] - _x) ** 2 + (_y[:, None] - _y) ** 2
_FIRST, _LAST = np.where((_sep == 2) | (_sep == 4))
_INDEX = np.full((225, 225), -1, dtype=int)
_INDEX[tuple(END.T)] = np.arange(len(END))
# Equal radii, no clipping. Contained footprints have contained bounding
# boxes, which after removing the common radius give the centerline boxes.
_CONTAINS = np.ones((len(END), len(END)), bool)
for axis in (END % 25, END // 25):
    a, b = axis.T
    _CONTAINS &= (a[:, None] <= a) & (b[:, None] >= b)


class Rows:
    def take(self, index):
        """Keep all columns aligned, preserving order and repeated rows."""
        if np.isscalar(index):
            index = [index]
        return type(self)(*(getattr(self, f.name)[index] for f in fields(self)))


@dataclass
class Compiled(Rows):
    sites: np.ndarray
    paths: np.ndarray
    bits: np.ndarray
    caps: np.ndarray
    needs: np.ndarray
    reduced: np.ndarray
    features: np.ndarray
    effective: np.ndarray
    wide_only: np.ndarray


def outward(site):
    """Signed row-major step from a center toward its marker."""
    x, y = site % 25, site // 25
    return np.where(y < 4, -25, np.where(y > 4, 25, np.where(x < 14, -1, 1)))


def menu(sites):
    """Return seven path indices per (high, low) pair, or −1 on illegal centers."""
    delta = outward(sites)
    m = sites - delta
    c = m - delta
    out = np.empty((len(sites), 7), dtype=int)
    out[:, 0] = _INDEX[104, 104]
    out[:, 1::3] = _INDEX[m, m]
    out[:, 2::3] = _INDEX[c, c]
    out[:, 3::3] = _INDEX[np.minimum(m, c), np.maximum(m, c)]
    return out


def relations(sites, paths):
    """For each radius and first path return 3 probe, 7 endpoint and 7 inclusion bits."""
    samples = np.column_stack((sites, np.full(len(sites), 106), END[paths, 1]))
    out = np.empty((len(sites), 2, 7, 17), np.uint8)
    out[:, :, :, :10] = HIT[paths[:, :, None], :, samples[:, None, :]].transpose(
        0, 3, 1, 2
    )
    out[:, :, :, 10:] = _CONTAINS[paths[:, :, None], paths[:, None, :]][:, None, :, :]
    return out


def _limits(u, sites, needs):
    e = np.empty_like(u)
    flag = np.empty(len(u), bool)
    # Bound temporary gathers even when compiling the entire catalogue.
    for a in range(0, len(u), 256):
        sl = slice(a, a + 256)
        cap = u[sl][:, _FOOT[DWELLS]].min(axis=-1)
        flat = cap.reshape(len(cap), -1)
        e[sl] = np.pad(flat, ((0, 0), (0, 1)))[:, _COVER].max(axis=-1)
        touches = HIT[DWELLS, 1][:, sites[sl]].transpose(1, 2, 0)
        enough = touches & (cap[:, None, :, 1] >= needs[sl, :, None])
        flag[sl] = (enough[:, 0, _FIRST] & enough[:, 1, _LAST]).any(axis=1)
    return e, flag


def compile_grid(grids):
    """Read only integer L,U bands [n,225,2]. Retain even impossible demands."""
    g = np.asarray(grids)
    if (
        g.ndim != 3
        or not len(g)
        or g.shape[1:] != (225, 2)
        or g.dtype.kind not in "iu"
        or g.min() < 0
        or g.max() > 16
        or (g[:, :, 0] > g[:, :, 1]).any()
    ):
        raise ValueError("invalid band arrays")
    g = g.astype(np.uint8, copy=False)
    lo = g[:, :, 0]
    if (np.count_nonzero(lo, axis=1) != 2).any():
        raise ValueError("two required sites")
    sites = np.nonzero(lo)[1].reshape(-1, 2)
    needs = np.take_along_axis(lo, sites, axis=1)
    if (needs[:, 0] == needs[:, 1]).any():
        raise ValueError("distinct demands")
    reverse = needs[:, 0] < needs[:, 1]
    sites[reverse] = sites[reverse, ::-1]
    needs[reverse] = needs[reverse, ::-1]
    paths = menu(sites)
    if (paths < 0).any() or (np.diff(np.sort(paths), axis=1) == 0).any():
        raise ValueError("seven distinct legal paths")
    bits = relations(sites, paths)
    effective, wide_only = _limits(g[:, :, 1], sites, needs)
    reduced = g.copy()
    reduced[:, :, 1] = np.maximum(effective, lo)
    u = reduced[:, :, 1]
    cap = u[np.arange(len(g))[:, None, None, None], _FOOT[paths]].min(axis=-1)
    caps = cap.transpose(0, 2, 1).copy()
    return Compiled(
        sites,
        paths,
        bits,
        caps,
        needs,
        reduced,
        features(reduced),
        effective,
        wide_only,
    )


def orientations(sites):
    """Eight orientations, translated to the two coordinate minima."""
    s = np.asarray(sites, dtype=int)
    x, y = s % 25, s // 25
    a = np.stack((x, x, -x, -x, y, y, -y, -y))
    b = np.stack((y, -y, y, -y, x, -x, x, -x))
    # A pitch larger than twice the maximum span also indexes translations.
    return a - a.min(axis=1, keepdims=True) + 64 * (b - b.min(axis=1, keepdims=True))


def canonical(sites, markers=()):
    """Ignore height. Preserve the order of any supplied marker roles."""
    labels = np.zeros(225, int)
    for i, site in enumerate(markers, 1):
        labels[site] = i
    rows = orientations(sites) * (1 + len(markers)) + labels[sites]
    return min(map(tuple, np.sort(rows, axis=1)))


def close(a, b):
    """Some aligned binary shapes differ in at most two occupied sites."""
    if abs(a.shape[1] - b.shape[1]) > 2:
        return False
    # Each difference is the translation aligning a particular point pair.
    # Its multiplicity is exactly the resulting intersection size.
    for row in b:
        counts = np.bincount((a[0, :, None] - row + 2048).ravel())
        if a.shape[1] + b.shape[1] - 2 * counts.max() <= 2:
            return True
    return False
