"""Portable numerical core for Marks. All training evidence comes from caller arrays."""

import os
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from enum import IntEnum
from functools import cache
from pathlib import Path
from time import perf_counter
from zipfile import BadZipFile

import numpy as np
import torch

from .networks import Arm, Direct, Dynamics, Encoder, Head


class Mode(IntEnum):
    FREE = 0
    TEACHER = 1
    RECONSTRUCT = 2
    REENCODE = 3
    ROTATE = 4
    EQUAL = 5


@dataclass(frozen=True)
class Stats:
    """Raw loss terms before each update. Finish includes encoder scale calculation."""

    steps: int
    setup_seconds: float
    train_seconds: float
    finish_seconds: float
    first: tuple[float, ...]
    last: tuple[float, ...]
    mean: tuple[float, ...]
    constants: tuple[int, int]
    graph_seconds: float  # included in setup_seconds

    @property
    def seconds(self):
        return self.setup_seconds + self.train_seconds + self.finish_seconds


def _device(device):
    device = torch.device(device)
    if device.type not in ("cpu", "cuda"):
        raise ValueError("use CPU or CUDA")
    if device.type == "cuda":
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cudnn.allow_tf32 = False
    return device


def _clock(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    return perf_counter()


def _integer(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError("invalid integer")
    return int(value)


def _array(a, shape, dtype, maximum=None):
    a = np.asarray(a)
    if a.dtype != dtype or a.shape != shape or not a.size:
        raise ValueError(f"expected nonempty {dtype} array of shape {shape}")
    if maximum is not None and a.max() > maximum:
        raise ValueError("out of range")
    if a.dtype.kind == "f" and not np.isfinite(a).all():
        raise FloatingPointError("nonfinite data")
    return np.ascontiguousarray(a)


def _rows(a, trailing, dtype, maximum=None):
    a = np.asarray(a)
    if a.ndim == 0:
        raise ValueError("missing row dimension")
    return _array(a, (len(a), *trailing), dtype, maximum)


def _bits(bits):
    return _rows(bits, (2, 7, 17), np.uint8, 1)


def _records(t, u, n, device):
    t = _array(t, (n, 8, 112, 17), np.uint8, 16)
    u = _array(u, (n, 8, 112, 112, 4), np.uint8, 16)
    return (
        torch.tensor(t.reshape(-1, 17), device=device),
        torch.tensor(u.reshape(-1, 4), device=device),
    )


def _actions(bits, device):
    # Registration order groups the four narrow, then the four wide sessions.
    a = np.empty((len(bits), 8, 7, 16, 49), dtype=np.float32)
    a[..., :7] = np.eye(7)[:, None, :]
    a[..., 7:24] = bits[:, np.arange(8) // 4, :, None, :]
    a[..., 24] = np.arange(1, 17) / 16
    a[..., 25:41] = np.eye(16)
    a[..., 41:] = np.eye(8)[:, None, None, :]
    return torch.tensor(a.reshape(-1, 49), device=device)


def _positions(i):
    # Terminal order is matrix, hypothesis, first cut, second cut.
    return i // 112, (i // (112 * 112)) * 112 + i % 112


def _pairs(count, seed, stream, steps, device):
    rng = np.random.Generator(np.random.PCG64([seed, stream]))
    while steps:
        epoch = rng.permutation(count).reshape(-1, 1024)
        batches = epoch[:steps]
        yield from torch.tensor(batches, device=device)
        steps -= len(batches)


def _draws(weights, seed, steps, device):
    rng = np.random.Generator(np.random.PCG64([seed, 2]))
    limits = np.cumsum(weights, dtype=np.int64)
    while steps:
        batches = min(steps, 1024)
        tickets = rng.integers(limits[-1], size=(batches, 256))
        yield from torch.tensor(np.searchsorted(limits, tickets, side="right"), device=device)
        steps -= batches


@torch.no_grad()
def _encoded(fn, records, block):
    return torch.cat([fn(batch) for batch in records.split(block)])


@torch.no_grad()
def _scale(codec, records, block):
    # Every first record occurs exactly 112 times. Synthetic blanks are excluded.
    z = _encoded(codec.encode, records, block)
    sd, center = torch.std_mean(z, dim=0, correction=0)
    codec.center.copy_(center)
    codec.scale.copy_(torch.where(sd == 0, 1.0, sd))
    return int((sd == 0).sum().item())


def _check_model(model):
    for value in model.state_dict().values():
        if value.dtype != torch.float32:
            raise ValueError("expected float32 model")
        if not torch.isfinite(value).all().item():
            raise FloatingPointError("nonfinite parameters")
    for layer in model.modules():
        if isinstance(layer, Encoder):
            for codec in (layer.t, layer.u):
                if not (codec.scale > 0).all().item():
                    raise ValueError("nonpositive latent scale")


@cache
def _training_stream(index):
    # cuBLAS retains a workspace per stream. Fit one model per device at a time.
    return torch.cuda.Stream(device=index)


@contextmanager
def _stream(device, graph):
    if not graph:
        yield None
        return
    if device.type != "cuda":
        raise ValueError("graph replay requires CUDA")
    # Warmup, capture and replay all use this nondefault stream.
    with torch.cuda.device(device):
        stream = _training_stream(torch.cuda.current_device())
        stream.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(stream):
            yield stream


@torch.no_grad()
def _pack(parameters):
    # All trainable tensors take the same Adam step. Preserve the 512-byte
    # alignment of individual CUDA allocations to avoid changing GEMM kernels.
    lengths = [((p.numel() + 127) // 128) * 128 for p in parameters]
    vector = torch.nn.Parameter(parameters[0].new_zeros(sum(lengths)))
    vector.grad = torch.zeros_like(vector)
    offset = 0
    for p, length in zip(parameters, lengths, strict=True):
        slot = vector[offset : offset + p.numel()].view_as(p)
        slot.copy_(p)
        p.set_(slot)
        p.grad = vector.grad[offset : offset + p.numel()].view_as(p)
        offset += length
    return vector


def _capture(backward, size, device, stream):
    batch = torch.zeros(size, device=device, dtype=torch.long)
    # Exercise row zero without touching model or optimizer state. Every replay
    # begins by clearing the gradient buffer and reads a new batch of indices.
    for _ in range(3):
        backward(batch)
    graph = torch.cuda.CUDAGraph()
    with torch.cuda.graph(graph, stream=stream):
        values = backward(batch)

    def replay(indices):
        batch.copy_(indices)
        graph.replay()
        return values

    return replay


def _optimize(model, batches, terms, loss, steps, rate, device, start, graph, finish=None):
    if not np.isfinite(rate) or rate <= 0:
        raise ValueError("invalid learning rate")
    with _stream(device, graph) as stream:
        params = [p for p in model.parameters() if p.requires_grad]
        if graph:
            params = [_pack(params)]
        optimizer = torch.optim.Adam(
            params,
            lr=float(rate),
            betas=(0.9, 0.999),
            eps=1e-8,
            weight_decay=0,
            foreach=False,
            fused=False,
        )

        def backward(batch):
            optimizer.zero_grad(set_to_none=not graph)
            values = loss(batch)
            # Independent codec losses add. The three predictive losses share
            # F₁ and F₂ and contribute a third each.
            objective = values.sum() if terms == 2 else values.mean()
            objective.backward()
            return values.detach()

        log = torch.empty((steps, terms), device=device, dtype=torch.float32)
        compute = backward
        graph_seconds = 0.0
        if graph:
            before = _clock(device)
            compute = _capture(backward, 256 if terms == 1 else 1024, device, stream)
            graph_seconds = _clock(device) - before
        begin = _clock(device)
        for i, batch in enumerate(batches):
            log[i] = compute(batch)
            # Keep bias correction and the Adam update outside capture.
            optimizer.step()
        end = _clock(device)
    history = log.cpu().numpy()
    if not np.isfinite(history).all():
        raise FloatingPointError("nonfinite fitting loss")
    for state in optimizer.state.values():
        for key in ("exp_avg", "exp_avg_sq"):
            if not torch.isfinite(state[key]).all().item():
                raise FloatingPointError("nonfinite Adam state")
    constants = finish() if finish is not None else (0, 0)
    model.zero_grad(set_to_none=True)
    model.cpu().eval()
    _check_model(model)
    stats = Stats(
        steps,
        begin - start,
        end - begin,
        _clock(device) - end,
        tuple(map(float, history[0])),
        tuple(map(float, history[-1])),
        tuple(map(float, history.mean(axis=0, dtype=np.float64))),
        constants,
        graph_seconds,
    )
    return model, stats


def fit_encoder(bits, t, u, seed, device="cpu", steps=4900, *, graph=False):
    """Fit the two record codecs on paired rows, with one extra blank per batch."""
    device = _device(device)
    start = _clock(device)
    seed, steps = _integer(seed), _integer(steps, 1)
    t, u = _records(t, u, len(_bits(bits)), device)
    encoder = Encoder(seed).to(device)
    batches = _pairs(len(u), seed, 0, steps, device)

    def loss(i):
        return encoder.losses(t[i // 112], u[i])

    def finish():
        return _scale(encoder.t, t, 896), _scale(encoder.u, u, 112 * 112)

    return _optimize(encoder, batches, 2, loss, steps, 0.003, device, start, graph, finish)


def fit_dynamics(arm, bits, t, u, seed, rate, encoder, device="cpu", steps=9800, *, graph=False):
    """Predict first and terminal physical records from synthetic calibrated targets."""
    device = _device(device)
    start = _clock(device)
    arm, seed, steps = Arm(_integer(arm)), _integer(seed), _integer(steps, 1)
    bits = _bits(bits)
    t, u = _records(t, u, len(bits), device)
    x = _actions(bits, device)
    model = Dynamics(arm, encoder, seed)
    _check_model(model)
    model.to(device)
    with torch.no_grad():
        blank = model.teacher(t.new_zeros((1, 17)))
        et = _encoded(model.teacher, t, 896)
        eu = _encoded(model.encoder.u.encode, u, 112 * 112) if arm == Arm.JEPA else None
    batches = _pairs(len(u), seed, 1, steps, device)

    def loss(i):
        j, k = _positions(i)
        return model.losses(x[j], x[k], t[j], u[i], blank, et[j], None if eu is None else eu[i])

    return _optimize(model, batches, 3, loss, steps, rate, device, start, graph)


def fit_direct(head, x, target, weights, seed, rate, device="cpu", steps=4900, *, graph=False):
    """Sample by integer fitting weights. Input targets are already normalized."""
    device = _device(device)
    start = _clock(device)
    head, seed, steps = Head(_integer(head)), _integer(seed), _integer(steps, 1)
    x = _rows(x, (254,), np.float32)
    width = 21 if head == Head.FRACTIONS else 7
    target = _array(target, (len(x), width), np.float32)
    if head == Head.FRACTIONS and (target.min() < 0 or target.max() > 1):
        raise ValueError("support target outside [0,1]")
    weights = np.asarray(weights)
    if (
        weights.shape != (len(x),)
        or weights.dtype.kind not in "iu"
        or weights.min() < 1
        or sum(map(int, weights)) >= 2**63
    ):
        raise ValueError("invalid integer weights")
    x = torch.tensor(x, device=device)
    target = torch.tensor(target, device=device)
    batches = _draws(weights, seed, steps, device)
    model = Direct(head, seed).to(device)

    def loss(i):
        return model.losses(x[i], target[i])

    return _optimize(model, batches, 1, loss, steps, rate, device, start, graph)


def _inference_model(model, device):
    _check_model(model)
    if device.type == "cpu" and next(model.parameters()).device.type == "cpu":
        return model
    return deepcopy(model).to(device)


@torch.no_grad()
def predict_direct(model, x, device="cpu"):
    """Return raw float32 outputs. Projection and clipping belong to the caller."""
    if not isinstance(model, Direct):
        raise TypeError("expected Direct")
    device = _device(device)
    model = _inference_model(model, device)
    x = _rows(x, (254,), np.float32)
    batch = torch.zeros((256, 254), device=device, dtype=torch.float32)
    scores = []
    for i in range(0, len(x), 256):
        rows = x[i : i + 256]
        batch.zero_()
        batch[: len(rows)].copy_(torch.tensor(rows, device=device))
        scores.append(model(batch)[: len(rows)])
    result = torch.cat(scores).cpu().numpy()
    if not np.isfinite(result).all():
        raise FloatingPointError("nonfinite Direct output")
    return result


def _donors(mode, n, measured_t):
    if mode == Mode.ROTATE:
        return np.broadcast_to((np.arange(112) + 16) % 112, (n, 8, 112))
    if mode != Mode.EQUAL:
        raise ValueError("no donor in this mode")
    # Within one opening slot rotate in ascending request order. The original
    # row comes last, so a mark without any distinct alias maps to itself.
    row = measured_t.reshape(-1, 16, 17)
    cases = (np.arange(16)[:, None] + np.arange(1, 17)) % 16
    match = (row[:, :, None, :] == row[:, cases, :]).all(axis=-1)
    donor = cases[np.arange(16), match.argmax(axis=-1)].reshape(n, 8, 7, 16)
    return (donor + 16 * np.arange(7)[:, None]).reshape(n, 8, 112)


def sources(mode, measured_t):
    """Return a local donor cut index 0..111 per matrix, registration and opening."""
    t = _rows(measured_t, (8, 112, 17), np.uint8, 16)
    return _donors(Mode(_integer(mode)), len(t), t)


@torch.no_grad()
def predict(model, bits, device="cpu", *, mode=Mode.FREE, measured_t=None, measured_u=None):
    """Return uint8 T,U. Only diagnostic modes may receive measured records.

    TEACHER returns measured T and the continuation from its encoding.
    RECONSTRUCT returns both autoencoder reconstructions. REENCODE uses a
    decoded first state. ROTATE and EQUAL change only the memory entering F₂.
    """
    mode = Mode(_integer(mode))
    if not isinstance(model, Dynamics) and not (
        mode == Mode.RECONSTRUCT and isinstance(model, Encoder)
    ):
        raise TypeError("expected dynamics or a reconstruction model")
    need_t = mode in (Mode.TEACHER, Mode.RECONSTRUCT, Mode.EQUAL)
    if (measured_t is not None) != need_t or (measured_u is not None) != (mode == Mode.RECONSTRUCT):
        raise ValueError("unexpected or missing measured records")
    bits = _bits(bits)
    count = len(bits)
    device = _device(device)
    model = _inference_model(model, device)
    t_shape = count, 8, 112, 17
    u_shape = count, 8, 112, 112, 4
    if need_t:
        measured_t = _array(measured_t, t_shape, np.uint8, 16)
    if mode == Mode.RECONSTRUCT:
        codec = model if isinstance(model, Encoder) else model.encoder
        if codec is None:
            raise ValueError("Wide has no record autoencoder")
        measured_u = _array(measured_u, u_shape, np.uint8, 16)
    else:
        actions = _actions(bits, device).reshape(count, 8, 112, 49)
    if mode in (Mode.ROTATE, Mode.EQUAL):
        donors = torch.tensor(_donors(mode, count, measured_t), device=device)
        members = torch.arange(8, device=device)[:, None]
    if mode not in (Mode.RECONSTRUCT, Mode.TEACHER):
        blank = model.teacher(torch.zeros((1, 17), device=device, dtype=torch.uint8))
    t = torch.empty(t_shape, device=device, dtype=torch.uint8)
    u = torch.empty(u_shape, device=device, dtype=torch.uint8)
    valid = torch.tensor(True, device=device)

    def decode(logits):
        valid.logical_and_(torch.isfinite(logits).all())
        return logits.unflatten(-1, (-1, 17)).argmax(-1).to(torch.uint8)

    # A matrix always gets one 896-row first call and eight 112²-row second
    # calls. Changing the number of submitted drawings cannot change those shapes.
    for i in range(count):
        if mode == Mode.RECONSTRUCT:
            raw = torch.tensor(measured_t[i], device=device)
            t[i] = decode(codec.t.decoder(codec.t.encode(raw)))
            for h in range(8):
                raw = torch.tensor(measured_u[i, h], device=device)
                u[i, h] = decode(codec.u.decoder(codec.u.encode(raw)))
            continue
        if mode == Mode.TEACHER:
            t[i] = torch.tensor(measured_t[i], device=device)
            memory = model.teacher(t[i])
        else:
            inputs = torch.cat((actions[i], blank.expand(8, 112, -1)), dim=-1)
            z = model.first(inputs)
            t[i] = decode(model.first_logits(z))
            memory = model.teacher(t[i]) if mode == Mode.REENCODE else model.memory(z)
        if mode in (Mode.ROTATE, Mode.EQUAL):
            memory = memory[members, donors[i]]
        for h in range(8):
            x = actions[i, h].expand(112, -1, -1)
            state = memory[h, :, None, :].expand(-1, 112, -1)
            z = model.second(torch.cat((x, state), dim=-1))
            u[i, h] = decode(model.second_logits(z))
    if not valid.item():
        raise FloatingPointError("nonfinite predicted logits")
    return t.cpu().numpy(), u.cpu().numpy()


def save(path, model):
    """Write format 1, numeric model kind, variant and ordered float32 arrays."""
    if isinstance(model, Encoder):
        kind, variant = 1, 0
    elif isinstance(model, Dynamics):
        kind, variant = 2, model.arm
    elif isinstance(model, Direct):
        kind, variant = 3, model.head
    else:
        raise TypeError("unknown model")
    _check_model(model)
    header = np.array([1, kind, variant], dtype=np.uint32)
    arrays = [p.cpu().numpy() for p in model.state_dict().values()]
    with Path(path).open("wb") as file:
        np.savez(file, header, *arrays)


def load(path):
    """Rebuild from a versioned numeric archive without loading executable objects."""
    try:
        data = np.load(path, allow_pickle=False)
        if not isinstance(data, np.lib.npyio.NpzFile):
            raise ValueError("expected model archive")  # noqa: TRY004 - invalid file content
        with data:
            if not data.files or data.files[0] != "arr_0":
                raise ValueError("missing model header")
            version, kind, variant = _array(data["arr_0"], (3,), np.uint32)
            if version != 1:
                raise ValueError("unsupported archive version")
            if kind == 1 and variant == 0:
                model = Encoder(0)
            elif kind == 2:
                arm = Arm(int(variant))
                model = Dynamics(arm, None if arm == Arm.WIDE else Encoder(0), 0)
            elif kind == 3:
                model = Direct(Head(int(variant)), 0)
            else:
                raise ValueError("unknown model kind")
            fields = model.state_dict()
            if data.files != [f"arr_{i}" for i in range(len(fields) + 1)]:
                raise ValueError("unexpected archive fields")
            for key, tensor in zip(data.files[1:], fields.values(), strict=True):
                value = _array(data[key], tuple(tensor.shape), np.float32)
                tensor.copy_(torch.from_numpy(value))
    except (BadZipFile, EOFError) as err:
        raise ValueError("incomplete archive") from err
    _check_model(model)
    return model.eval()
