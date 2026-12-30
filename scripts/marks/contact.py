"""Virtual marks learned from point samples. No observer or controller here."""

import numpy as np

from scripts.advance.data import require

RADIUS_INDEX = np.arange(8) // 4
ABSENT = 255
_FLOORS = np.arange(17)[None, :, None]


def _bits(bits):
    require(
        bits.ndim == 4
        and len(bits) > 0
        and bits.shape[1:] == (2, 7, 17)
        and bits.dtype == np.uint8
        and bits.max() <= 1,
        "two matrices of contact bits",
    )


def _response(table):
    require(
        table.shape == (8, 17, 16)
        and table.dtype == np.uint8
        and np.all(table[:, 0] <= 16)
        and np.all((table == ABSENT) | ((table >= _FLOORS) & (table <= 16))),
        "response at a measured minimum",
    )


def _first(bits, t):
    require(
        t.shape == (len(bits), 8, 112, 17) and t.dtype == np.uint8 and t.max() <= 16,
        "first mark",
    )


def fresh(bits, table):
    """Achieved depth on a blank times the first path's incidence bits."""
    _bits(bits)
    _response(table)
    return (
        bits[:, RADIUS_INDEX, :, None, :] * table[None, :, 0, None, :, None]
    ).reshape(-1, 8, 112, 17)


def after(
    bits, t, table, extrapolation=None, *, forget_endpoint=False, forget_minimum=False
):
    """Preserve both the missing-query flag and the separately supplied fallback."""
    _bits(bits)
    _response(table)
    _first(bits, t)
    if extrapolation is not None:
        _response(extrapolation)
    m = t[..., 10:17]
    if forget_minimum:
        m = np.zeros_like(m)
    address = (np.arange(8)[None, :, None, None], m)
    q = table[address]
    holes = q == ABSENT
    if extrapolation is not None and holes.any():
        q[holes] = extrapolation[address][holes]
        require(not np.any(q == ABSENT), "missing extrapolated response")
    u = np.empty((*q.shape, 4), np.uint8)
    for k in (0, 1):
        inside = bits[..., k][:, RADIUS_INDEX, None, :, None]
        u[..., k] = np.maximum(t[..., k, None, None], q * inside)
    u[..., 2] = q
    u[..., 3] = q if forget_endpoint else np.maximum(q, t[..., 3:10, None])
    if extrapolation is None and holes.any():
        u[holes] = ABSENT
    return u.reshape(-1, 8, 112, 112, 4), holes.reshape(-1, 8, 112, 112)


def calibrated(bits, table, **options):
    t = fresh(bits, table)
    u, holes = after(bits, t, table, **options)
    require(not holes.any(), "incomplete calibration for true first marks")
    return t, u


def patterns(bits):
    """Local query in Study 35 order, first field most significant."""
    _bits(bits)
    f = 2 * bits[..., 0] + bits[..., 1]
    return (
        16 * f[..., None]
        + 4 * f[:, :, None, :]
        + 2 * bits[..., 3:10]
        + bits[..., 10:17]
    )
