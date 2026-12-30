"""NumPy reference implementation of the WebGPU photon dose engine (METHODOLOGY.md §6, §7, §9.4).

Two modes:
  - "f64": 64-bit floating-point arithmetic for expected values.
  - "f32": 32-bit floating-point arithmetic mirroring the GPU engine.

In BOTH modes, all run settings are rounded to float32 first (section 9.4),
so 510.99891 keV yields exactly 2,143,284,736 counts.
"""
from __future__ import annotations

import csv
import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

# Section 6 constants
ELECTRON_MASS_KEV = 510.99891
PHILOX_M0 = np.uint32(0xD2511F53)
PHILOX_M1 = np.uint32(0xCD9E8D57)
PHILOX_K0 = np.uint32(0x9E3779B9)
PHILOX_K1 = np.uint32(0xBB67AE85)
PHILOX_ROUNDS = 10
COUNTS_PER_KEV = 4194304  # 2**22
LN10 = 2.302585092994046
INV_LOG_STEP = 64.79087295379853  # 255 / ln(51.2)
PI = 3.141592653589793
MAX_HITS = 200
MAX_TRIES = 128
SLICE_MASS_G = 900.0
CELL_MASS_G = 30.0
WATER_CSV_SHA256 = "d20090ac430be3a7cf84f947d60ed4911a8b5b7e24cb02879c765cbcfef61e23"

# Section 7.6 layout
SLICES = 30
BINS = 30
C_SLICE = 0
C_PROFILE = 30
C_PICTURE = 210
C_LEFT = 1110
C_PHOTON_SUM = 1111
W_FIRST_HITS = 2224
W_NO_HIT = 2254
W_FINISHED = 2255
W_COMPTON = 2256
W_PHOTOELECTRIC = 2257
W_CUTOFF = 2258
W_LEFT = 2259
W_ERRORS = 2260
W_SEED = 2269
W_RUN_NUMBER = 2270
W_PHOTONS = 2271
RESULT_WORDS = 2272
RECORD_PHOTONS = 1000
RECORD_WORDS = 16

OFFICIAL_PHILOX_VECTORS = [
    ((0, 0, 0, 0), (0, 0), (0x6627E8D5, 0xE169C58D, 0xBC57AC4C, 0x9B00DBD8)),
    (
        (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF),
        (0xFFFFFFFF, 0xFFFFFFFF),
        (0x408F276D, 0x41C83B0E, 0xA20BC7C6, 0x6D5451FD),
    ),
    (
        (0x243F6A88, 0x85A308D3, 0x13198A2E, 0x03707344),
        (0xA4093822, 0x299F31D0),
        (0xD16CFE09, 0x94FDCCEB, 0x5001E420, 0x24126EA1),
    ),
]

Mode = Literal["f64", "f32"]

_REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WATER_CSV = _REPO_ROOT / "geant4-reference" / "tables" / "water.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_table(water_csv: Path = DEFAULT_WATER_CSV) -> np.ndarray:
    """Build the 512 float32 photon table from water.csv (section 6).

    First 256 values: float32(ln(compton_per_cm)).
    Next  256 values: float32(ln(photoelectric_per_cm)).
    """
    digest = sha256_file(water_csv)
    if digest != WATER_CSV_SHA256:
        raise ValueError(f"water.csv SHA-256 mismatch: {digest} != {WATER_CSV_SHA256}")
    compt: list[float] = []
    phot: list[float] = []
    with open(water_csv, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["is_grid_point"].strip() == "1":
                compt.append(math.log(float(row["compton_per_cm"])))
                phot.append(math.log(float(row["photoelectric_per_cm"])))
    if len(compt) != 256 or len(phot) != 256:
        raise ValueError(f"Expected 256 grid rows, got {len(compt)} and {len(phot)}")
    return np.asarray(compt + phot, dtype=np.float32)


def table_bytes(table: np.ndarray) -> bytes:
    return np.asarray(table, dtype="<f4").tobytes()


def table_sha256(table: np.ndarray) -> str:
    return hashlib.sha256(table_bytes(table)).hexdigest()


def compute_gap(face: tuple[float, float, float], direction: tuple[float, float, float]) -> float:
    """Section 7.1: gap = 0.1 / |direction component perpendicular to entry face|."""
    fx, fy, fz = face
    dx, dy, dz = direction
    if fz == 0.0 or fz == 30.0:
        perp = abs(dz)
    elif fx == -15.0 or fx == 15.0:
        perp = abs(dx)
    elif fy == -15.0 or fy == 15.0:
        perp = abs(dy)
    else:
        raise ValueError(f"face {face} is not on a box side")
    if perp < 0.01:
        raise ValueError(f"perpendicular direction component {perp} < 0.01")
    return 0.1 / perp


@dataclass
class RunSettings:
    seed: int
    photons: int
    start_energy: float = ELECTRON_MASS_KEV
    cutoff: float = 10.0
    beam_size: float = 10.0
    face: tuple[float, float, float] = (0.0, 0.0, 0.0)
    direction: tuple[float, float, float] = (0.0, 0.0, 1.0)
    first_photon: int = 0
    run_number: int = 1
    photons_per_job: int = 200000
    reverse_jobs: bool = False
    gap: float | None = None

    def rounded_f32(self) -> "RunSettings":
        """Round every float setting to IEEE-754 float32 (section 9.4).
        Gap 3 (section 7.1): compute gap from Settings before rounding, then round gap itself."""
        f32 = np.float32
        face32 = (float(f32(self.face[0])), float(f32(self.face[1])), float(f32(self.face[2])))
        dir32 = (float(f32(self.direction[0])), float(f32(self.direction[1])), float(f32(self.direction[2])))
        gap_val = self.gap if self.gap is not None else compute_gap(self.face, self.direction)
        return RunSettings(
            seed=int(np.uint32(self.seed)),
            photons=int(self.photons),
            start_energy=float(f32(self.start_energy)),
            cutoff=float(f32(self.cutoff)),
            beam_size=float(f32(self.beam_size)),
            face=face32,
            direction=dir32,
            first_photon=int(np.uint32(self.first_photon)),
            run_number=int(np.uint32(self.run_number)),
            photons_per_job=int(self.photons_per_job),
            reverse_jobs=self.reverse_jobs,
            gap=float(f32(gap_val)),
        )


@dataclass
class RunOutput:
    counters: np.ndarray  # uint64, shape (1112,)
    first_hits: np.ndarray  # uint32, shape (30,)
    no_hit: int
    finished: int
    compton: int
    photoelectric: int
    cutoff: int
    left: int
    errors: np.ndarray  # uint32, shape (9,)
    seed: int
    run_number: int
    photons: int
    record: np.ndarray  # uint32, shape (1000, 16)
    filler_ok: bool = True

    def to_result_words(self) -> np.ndarray:
        words = np.zeros(RESULT_WORDS, dtype=np.uint32)
        lo = (self.counters & np.uint64(0xFFFFFFFF)).astype(np.uint32)
        hi = (self.counters >> np.uint64(32)).astype(np.uint32)
        words[0:2224:2] = lo
        words[1:2224:2] = hi
        words[W_FIRST_HITS : W_FIRST_HITS + SLICES] = self.first_hits
        words[W_NO_HIT] = np.uint32(self.no_hit)
        words[W_FINISHED] = np.uint32(self.finished)
        words[W_COMPTON] = np.uint32(self.compton)
        words[W_PHOTOELECTRIC] = np.uint32(self.photoelectric)
        words[W_CUTOFF] = np.uint32(self.cutoff)
        words[W_LEFT] = np.uint32(self.left)
        words[W_ERRORS : W_ERRORS + 9] = self.errors
        words[W_SEED] = np.uint32(self.seed)
        words[W_RUN_NUMBER] = np.uint32(self.run_number)
        words[W_PHOTONS] = np.uint32(self.photons)
        return words


# ---------------------------------------------------------------------------
# Section 7.3 primitives (vectorized)
# ---------------------------------------------------------------------------

def _mul_high(a: np.ndarray, b: np.uint32) -> np.ndarray:
    return ((a.astype(np.uint64) * np.uint64(b)) >> np.uint64(32)).astype(np.uint32)


def philox_vec(
    c0: np.ndarray,
    c1: np.ndarray,
    c2: np.ndarray,
    c3: np.ndarray,
    k0: np.ndarray | int,
    k1: np.ndarray | int,
    rounds: int = PHILOX_ROUNDS,
    k_step0: np.uint32 = PHILOX_K0,
    k_step1: np.uint32 = PHILOX_K1,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Philox-4x32 with configurable rounds and key increments."""
    x0 = np.asarray(c0, dtype=np.uint32).copy()
    x1 = np.asarray(c1, dtype=np.uint32).copy()
    x2 = np.asarray(c2, dtype=np.uint32).copy()
    x3 = np.asarray(c3, dtype=np.uint32).copy()
    key0 = np.broadcast_to(np.asarray(k0, dtype=np.uint32), x0.shape).copy()
    key1 = np.broadcast_to(np.asarray(k1, dtype=np.uint32), x0.shape).copy()
    with np.errstate(over="ignore"):
        for r in range(rounds):
            if r > 0:
                key0 = key0 + k_step0
                key1 = key1 + k_step1
            hi0 = _mul_high(x0, PHILOX_M0)
            hi1 = _mul_high(x2, PHILOX_M1)
            lo0 = x0 * PHILOX_M0
            lo1 = x2 * PHILOX_M1
            x0 = hi1 ^ x1 ^ key0
            x1 = lo1
            x2 = hi0 ^ x3 ^ key1
            x3 = lo0
    return x0, x1, x2, x3


def philox_scalar(
    c: tuple[int, int, int, int],
    k: tuple[int, int],
    rounds: int = PHILOX_ROUNDS,
    k_step0: np.uint32 = PHILOX_K0,
    k_step1: np.uint32 = PHILOX_K1,
) -> tuple[int, int, int, int]:
    r0, r1, r2, r3 = philox_vec(
        np.array([c[0]], np.uint32),
        np.array([c[1]], np.uint32),
        np.array([c[2]], np.uint32),
        np.array([c[3]], np.uint32),
        np.array([k[0]], np.uint32),
        np.array([k[1]], np.uint32),
        rounds=rounds,
        k_step0=k_step0,
        k_step1=k_step1,
    )
    return int(r0[0]), int(r1[0]), int(r2[0]), int(r3[0])


def draws_vec(
    photon: np.ndarray,
    step: np.ndarray | int,
    block: np.ndarray | int,
    seed: int,
    rounds: int = PHILOX_ROUNDS,
    k_step0: np.uint32 = PHILOX_K0,
    k_step1: np.uint32 = PHILOX_K1,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    p = np.asarray(photon, dtype=np.uint32)
    z = np.zeros_like(p)
    s = np.broadcast_to(np.asarray(step, dtype=np.uint32), p.shape)
    b = np.broadcast_to(np.asarray(block, dtype=np.uint32), p.shape)
    return philox_vec(p, z, s, b, np.uint32(seed), np.uint32(0), rounds=rounds, k_step0=k_step0, k_step1=k_step1)


def unit_vec(x: np.ndarray, dtype: type = np.float64, add_half: bool = True) -> np.ndarray:
    t = np.dtype(dtype).type
    shifted = (np.asarray(x, dtype=np.uint32) >> np.uint32(9)).astype(t)
    if add_half:
        shifted = shifted + t(0.5)
    return (shifted * t(2.0 ** -23)).astype(t)


def counts_vec(energy: np.ndarray, dtype: type = np.float64) -> np.ndarray:
    t = np.dtype(dtype).type
    return np.rint(np.asarray(energy, dtype=t) * t(COUNTS_PER_KEV)).astype(np.uint32)


def slice_of_vec(z: np.ndarray) -> np.ndarray:
    return np.floor(z).astype(np.int32)


def bin_of_vec(x: np.ndarray) -> np.ndarray:
    return np.floor(x).astype(np.int32) + np.int32(15)


def in_range_vec(x: np.ndarray, low: float, high: float) -> np.ndarray:
    return (x >= low) & (x <= high)


def mu_vec(
    energy: np.ndarray,
    table: np.ndarray,
    mode: Mode = "f64",
    *,
    clamp_index: bool = True,
    linear_interp: bool = True,
    pe_scale: float = 1.0,
    log_ulp_bias: int = 0,
    out_of_bounds_zero: bool = False,
    klein_nishina_sigma: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute (mu_compton, mu_photoelectric) per cm from the 512-element table."""
    t = np.float64 if mode == "f64" else np.float32
    e = np.asarray(energy, dtype=t)
    if klein_nishina_sigma:
        # Section 6 textbook Klein-Nishina total cross section per cm of water
        k = e / t(ELECTRON_MASS_KEV)
        re = t(2.8179403262e-13)
        ne = t(3.3428e23)
        one_p_2k = t(1.0) + t(2.0) * k
        ln_1p2k = np.log(one_p_2k)
        term1 = ((t(1.0) + k) / (k * k)) * (t(2.0) * (t(1.0) + k) / one_p_2k - ln_1p2k / k)
        term2 = ln_1p2k / (t(2.0) * k) - (t(1.0) + t(3.0) * k) / (one_p_2k * one_p_2k)
        sig_kn = ne * t(2.0 * PI) * re * re * (term1 + term2)
        # Keep photoelectric from table so only Compton frequency uses KN
        log_e = np.log(e)
        tv = (log_e - t(LN10)) * t(INV_LOG_STEP)
        idx = np.clip(np.floor(tv).astype(np.int32), 0, 254)
        frac = np.clip(tv - idx.astype(t), t(0.0), t(1.0))
        tab = np.asarray(table, dtype=t)
        mp = np.exp(tab[256 + idx] + frac * (tab[256 + idx + 1] - tab[256 + idx])) * t(pe_scale)
        return sig_kn.astype(t), mp.astype(t)

    log_e = np.log(e)
    if log_ulp_bias != 0:
        le32 = log_e.astype(np.float32)
        bits = le32.view(np.uint32)
        sign_adj = np.where(le32 >= 0, log_ulp_bias, -log_ulp_bias).astype(np.int64)
        le32 = (bits.astype(np.int64) + sign_adj).astype(np.uint32).view(np.float32)
        log_e = le32.astype(t)

    tv = (log_e - t(LN10)) * t(INV_LOG_STEP)
    raw_idx = np.floor(tv).astype(np.int32)
    tab = np.asarray(table, dtype=t)
    if clamp_index:
        idx = np.clip(raw_idx, 0, 254)
        frac = np.clip(tv - idx.astype(t), t(0.0), t(1.0)) if linear_interp else np.zeros_like(tv)
        mc = np.exp(tab[idx] + frac * (tab[idx + 1] - tab[idx]))
        mp = np.exp(tab[256 + idx] + frac * (tab[256 + idx + 1] - tab[256 + idx])) * t(pe_scale)
    else:
        oob = (raw_idx < 0) | (raw_idx > 254)
        safe_idx = np.clip(raw_idx, 0, 254)
        frac = np.clip(tv - safe_idx.astype(t), t(0.0), t(1.0)) if linear_interp else np.zeros_like(tv)
        mc = np.exp(tab[safe_idx] + frac * (tab[safe_idx + 1] - tab[safe_idx]))
        mp = np.exp(tab[256 + safe_idx] + frac * (tab[256 + safe_idx + 1] - tab[256 + safe_idx])) * t(pe_scale)
        if out_of_bounds_zero:
            mc = np.where(oob, t(0.0), mc)
            mp = np.where(oob, t(0.0), mp)
    return mc.astype(t), mp.astype(t)


def turn_vec(
    dx: np.ndarray,
    dy: np.ndarray,
    dz: np.ndarray,
    cosine: np.ndarray,
    phi: np.ndarray,
    mode: Mode = "f64",
    *,
    always_z: bool = False,
    g_always_one: bool = False,
    use_length: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Duff et al. 2017 orthonormal basis turn (section 7.3).

    Returns (nx, ny, nz, w_before_norm).
    """
    t = np.float64 if mode == "f64" else np.float32
    x = np.asarray(dx, dtype=t)
    y = np.asarray(dy, dtype=t)
    z = np.asarray(dz, dtype=t)
    c = np.asarray(cosine, dtype=t)
    ph = np.asarray(phi, dtype=t)

    if always_z:
        x = np.zeros_like(x)
        y = np.zeros_like(y)
        z = np.ones_like(z)

    if g_always_one:
        g = np.ones_like(z)
    else:
        g = np.where(z >= t(0.0), t(1.0), t(-1.0)).astype(t)

    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        a = t(-1.0) / (g + z)
        b = x * y * a
        t1x = t(1.0) + g * x * x * a
        t1y = g * b
        t1z = -g * x
        t2x = b
        t2y = g + y * y * a
        t2z = -y

        rad = (t(1.0) - c) * (t(1.0) + c)
        s = np.sqrt(np.maximum(rad, t(0.0))).astype(t)
        cp = np.cos(ph).astype(t)
        sp = np.sin(ph).astype(t)

        nx = c * x + s * (cp * t1x + sp * t2x)
        ny = c * y + s * (cp * t1y + sp * t2y)
        nz = c * z + s * (cp * t1z + sp * t2z)

        w2 = (nx * nx + ny * ny + nz * nz).astype(t)
        if use_length:
            # Gap 21 mutant: w = length of n instead of length^2, xyz = n / length
            w = np.sqrt(w2).astype(t)
            ok = (w >= t(0.99)) & (w <= t(1.01))
            inv = np.where(ok, t(1.0) / np.where(ok, w, t(1.0)), t(0.0)).astype(t)
        else:
            w = w2
            ok = (w >= t(0.99)) & (w <= t(1.01))
            inv = np.where(ok, t(1.0) / np.sqrt(np.where(ok, w, t(1.0))), t(0.0)).astype(t)
        return (nx * inv).astype(t), (ny * inv).astype(t), (nz * inv).astype(t), w


def scatter_vec(
    photon: np.ndarray,
    step: np.ndarray | int,
    energy: np.ndarray,
    seed: int,
    mode: Mode = "f64",
    *,
    max_tries: int = MAX_TRIES,
    same_u1_u2: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Klein-Nishina rejection sampling (section 7.3).

    Returns (cosine, new_energy, ok, min_accept_margin).
    min_accept_margin is min |u2 - accept| across all evaluated tries (for Test 8 tolerance).
    """
    t = np.float64 if mode == "f64" else np.float32
    p = np.asarray(photon, dtype=np.uint32)
    n = p.shape[0]
    e = np.asarray(energy, dtype=t)
    s_arr = np.broadcast_to(np.asarray(step, dtype=np.uint32), p.shape)

    out_c = np.ones(n, dtype=t)
    out_e = e.copy()
    out_ok = np.zeros(n, dtype=bool)
    min_margin = np.full(n, np.inf, dtype=np.float64)

    active = np.arange(n, dtype=np.int64)
    mc2 = t(ELECTRON_MASS_KEV)

    for block in range(1, max_tries + 1):
        if active.size == 0:
            break
        wx, wy, _, _ = draws_vec(p[active], s_arr[active], block, seed)
        u1 = unit_vec(wx, t)
        u2 = u1 if same_u1_u2 else unit_vec(wy, t)
        c = (t(2.0) * u1 - t(1.0)).astype(t)
        ea = e[active]
        q = np.minimum(t(1.0), t(1.0) / (t(1.0) + (ea / mc2) * (t(1.0) - c))).astype(t)
        acc = (q * q * (q + t(1.0) / q - t(1.0) + c * c) * t(0.5)).astype(t)
        margin = np.abs(u2.astype(np.float64) - acc.astype(np.float64))
        min_margin[active] = np.minimum(min_margin[active], margin)
        accepted = u2 < acc
        if np.any(accepted):
            hit = active[accepted]
            out_c[hit] = c[accepted]
            out_e[hit] = (ea[accepted] * q[accepted]).astype(t)
            out_ok[hit] = True
            active = active[~accepted]
    return out_c, out_e, out_ok, min_margin


def start_point_vec(
    photon: np.ndarray,
    s: RunSettings,
    mode: Mode = "f64",
    *,
    beam_width_override: float | None = None,
    same_xy_word: bool = False,
    tilted_straight_start: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    t = np.float64 if mode == "f64" else np.float32
    p = np.asarray(photon, dtype=np.uint32)
    wx, wy, _, _ = draws_vec(p, 0, 0, s.seed)
    ux = unit_vec(wx, t)
    uy = ux if same_xy_word else unit_vec(wy, t)
    bs = t(s.beam_size if beam_width_override is None else beam_width_override)
    fx, fy, fz = t(s.face[0]), t(s.face[1]), t(s.face[2])
    px = (fx + bs * (ux - t(0.5))).astype(t)
    py = (fy + bs * (uy - t(0.5))).astype(t)
    pz = np.full_like(px, fz)

    dx, dy, dz = t(s.direction[0]), t(s.direction[1]), t(s.direction[2])
    gap = t(s.gap if s.gap is not None else compute_gap(s.face, s.direction))
    if tilted_straight_start:
        # Wrong version: start straight in front of face (0, 0, -gap) then move along direction
        qx = (px + gap * dx).astype(t)
        qy = (py + gap * dy).astype(t)
        qz = ((pz - gap) + gap * dz).astype(t)
    else:
        qx = ((px - gap * dx) + gap * dx).astype(t)
        qy = ((py - gap * dy) + gap * dy).astype(t)
        qz = ((pz - gap * dz) + gap * dz).astype(t)
    return qx, qy, qz


# ---------------------------------------------------------------------------
# Full photon transport simulation (section 7.4)
# ---------------------------------------------------------------------------

def simulate(
    settings: RunSettings,
    table: np.ndarray,
    mode: Mode = "f64",
    *,
    chunk_size: int = 250000,
    mut: dict | None = None,
    record_step1_debug: bool = False,
) -> RunOutput | tuple[RunOutput, dict[str, np.ndarray]]:
    """Run the full section 7.4 photon loop.

    `mut` is an optional dict of bug flags used by tests/wrong_versions.py.
    """
    mut = mut or {}
    s = settings.rounded_f32()
    t = np.float64 if mode == "f64" else np.float32

    counters = np.zeros(1112, dtype=np.uint64)
    first_hits = np.zeros(SLICES, dtype=np.uint32)
    no_hit = 0
    finished = 0
    compton = 0
    photoelectric = 0
    cutoff_cnt = 0
    left_cnt = 0
    errors = np.zeros(9, dtype=np.uint32)
    record = np.zeros((RECORD_PHOTONS, RECORD_WORDS), dtype=np.uint32)

    # Optional debug arrays for Test 8 borderline exclusions and 64-bit expectations
    dbg_u_type = np.zeros(RECORD_PHOTONS, dtype=np.float64)
    dbg_ptype = np.zeros(RECORD_PHOTONS, dtype=np.float64)
    dbg_min_margin = np.full(RECORD_PHOTONS, np.inf, dtype=np.float64)
    dbg_start = np.zeros((RECORD_PHOTONS, 3), dtype=np.float64)
    dbg_place1 = np.zeros((RECORD_PHOTONS, 3), dtype=np.float64)
    dbg_path1 = np.zeros(RECORD_PHOTONS, dtype=np.float64)
    dbg_cos1 = np.zeros(RECORD_PHOTONS, dtype=np.float64)
    dbg_dir1 = np.zeros((RECORD_PHOTONS, 3), dtype=np.float64)

    # Job ordering (for Test 17 wrong versions)
    n_total = s.photons
    j_size = max(1, s.photons_per_job)
    jobs: list[tuple[int, int]] = []
    pos = 0
    while pos < n_total:
        sz = min(j_size, n_total - pos)
        jobs.append((s.first_photon + pos, sz))
        pos += sz
    if s.reverse_jobs:
        jobs.reverse()

    # Optional float32 dose accumulator for Test 17 wrong version
    f32_dose_slices = np.zeros(SLICES, dtype=np.float32) if mut.get("f32_job_dose") else None

    # Beam width override mutations
    bw_override = None
    if mut.get("beam_always_10_if_pos") and s.beam_size > 0:
        bw_override = 10.0
    elif mut.get("beam_never_above_10") and s.beam_size > 10.0:
        bw_override = 10.0
    elif mut.get("beam_never_below_10") and 0.0 < s.beam_size < 10.0:
        bw_override = 10.0
    elif "beam_width_override" in mut:
        bw_override = float(mut["beam_width_override"])

    cutoff_val = t(10.0) if mut.get("cutoff_fixed_10") else t(s.cutoff * float(mut.get("cutoff_scale", 1.0)))
    pe_scale = float(mut.get("pe_scale", 1.0))
    border_inset = t(mut.get("box_border_inset", 0.0))
    box_x_max = t(mut.get("box_x_max", 15.0)) - border_inset
    box_x_min = t(-15.0) + border_inset
    box_y_max = t(15.0) - border_inset
    box_y_min = t(-15.0) + border_inset
    box_z_min = t(0.0) + border_inset
    box_z_max = t(30.0) - border_inset

    prof_half_w = t(mut.get("profile_half_width", 2.0))
    drop_low_bits = int(mut.get("drop_low_bits", 0))
    slice_offset = int(mut.get("dose_slice_offset", 0))
    pic_slice_offset = int(mut.get("picture_slice_offset", 0))
    pic_x_offset = int(mut.get("picture_x_offset", 0))
    pic_x_clamp = bool(mut.get("picture_x_clamp", False))
    prof_x_offset = int(mut.get("profile_x_offset", 0))
    prof_y_offset = int(mut.get("profile_y_offset", 0))
    prof_slice_offset = int(mut.get("profile_slice_offset", 0))
    swap_prof_xy = bool(mut.get("swap_profile_xy", False))
    mirror_x = bool(mut.get("mirror_x", False))
    prof_no_pe = bool(mut.get("profile_no_pe", False))
    prof_no_cutoff = bool(mut.get("profile_no_cutoff", False))
    use_first_hit_slice = bool(mut.get("use_first_hit_slice", False))
    use_first_hit_xy = bool(mut.get("use_first_hit_xy", False))
    vacuum_as_water = bool(mut.get("vacuum_as_water", False))
    vacuum_lost = bool(mut.get("vacuum_lost", False))
    path_bias = t(mut.get("path_bias", 0.0))
    path_along_z = bool(mut.get("path_along_z", False))
    skip_compton_at_cutoff = bool(mut.get("skip_compton_at_cutoff", False))
    photon_num_f32 = bool(mut.get("photon_num_f32", False))
    job_in_rng = bool(mut.get("job_in_rng", False))
    same_path_type = bool(mut.get("same_path_type", False))
    same_type_phi = bool(mut.get("same_type_phi", False))
    same_path_phi = bool(mut.get("same_path_phi", False))
    same_type_phi_step2 = bool(mut.get("same_type_phi_step2", False))
    phi_half = bool(mut.get("phi_half", False))
    turn_always_z = bool(mut.get("turn_always_z", False))
    turn_g_one = bool(mut.get("turn_g_one", False))
    turn_use_length = bool(mut.get("turn_use_length", False))
    continue_after_w2266 = bool(mut.get("continue_after_w2266", False))
    klein_nishina_sigma = bool(mut.get("klein_nishina_sigma", False))
    gap_val = t(s.gap if s.gap is not None else compute_gap(s.face, s.direction))

    def _deposit_batch(
        k: np.ndarray,
        bx: np.ndarray,
        by: np.ndarray,
        px: np.ndarray,
        py: np.ndarray,
        n_dep: np.ndarray,
        is_pe: np.ndarray,
        is_cut: np.ndarray,
    ) -> None:
        if k.size == 0:
            return
        dep = n_dep.astype(np.uint64)
        if drop_low_bits:
            dep = (dep >> np.uint64(drop_low_bits)) << np.uint64(drop_low_bits)

        k_dose = k + slice_offset
        if slice_offset:
            valid_k = (k_dose >= 0) & (k_dose < SLICES)
            np.add.at(counters[C_SLICE : C_SLICE + SLICES], k_dose[valid_k], dep[valid_k])
        else:
            np.add.at(counters[C_SLICE : C_SLICE + SLICES], k_dose, dep)

        if f32_dose_slices is not None:
            kevs = (dep.astype(np.float32)) / np.float32(COUNTS_PER_KEV)
            np.add.at(f32_dose_slices, np.clip(k_dose, 0, SLICES - 1), kevs)

        # Picture
        k_pic = k + pic_slice_offset
        bx_pic = bx + pic_x_offset
        if pic_x_clamp:
            bx_pic = np.clip(bx_pic, 0, BINS - 1)
        valid_pic = (k_pic >= 0) & (k_pic < SLICES) & (bx_pic >= 0) & (bx_pic < BINS)
        if np.any(valid_pic):
            idx_pic = C_PICTURE + k_pic[valid_pic] * BINS + bx_pic[valid_pic]
            np.add.at(counters, idx_pic, dep[valid_pic])

        # Side profiles
        prof_dep = dep.copy()
        if prof_no_pe:
            prof_dep = np.where(is_pe, np.uint64(0), prof_dep)
        if prof_no_cutoff:
            prof_dep = np.where(is_cut, np.uint64(0), prof_dep)

        k_prof = k - prof_slice_offset
        for p_idx, slice_target in enumerate((5, 15, 25)):
            m_s = k_prof == slice_target
            if not np.any(m_s):
                continue
            bx_s = bx[m_s]
            by_s = by[m_s]
            px_s = px[m_s]
            py_s = py[m_s]
            d_s = prof_dep[m_s]

            mx = np.abs(py_s) < prof_half_w
            my = np.abs(px_s) < prof_half_w

            if swap_prof_xy:
                if np.any(mx):
                    b_use = bx_s[mx] + prof_x_offset
                    v = (b_use >= 0) & (b_use < BINS)
                    np.add.at(counters, C_PROFILE + BINS * (2 * p_idx + 1) + b_use[v], d_s[mx][v])
                if np.any(my):
                    b_use = by_s[my]
                    v = (b_use >= 0) & (b_use < BINS)
                    np.add.at(counters, C_PROFILE + BINS * (2 * p_idx) + b_use[v], d_s[my][v])
            else:
                if np.any(mx):
                    b_use = bx_s[mx] + prof_x_offset
                    v = (b_use >= 0) & (b_use < BINS)
                    np.add.at(counters, C_PROFILE + BINS * (2 * p_idx) + b_use[v], d_s[mx][v])
                if np.any(my):
                    b_use = by_s[my] + prof_y_offset
                    v = (b_use >= 0) & (b_use < BINS)
                    np.add.at(counters, C_PROFILE + BINS * (2 * p_idx + 1) + b_use[v], d_s[my][v])

    def _finish_batch(ph_nums: np.ndarray, n_hits: np.ndarray, last_slice: np.ndarray) -> None:
        nonlocal finished
        finished += int(ph_nums.size)
        counters[C_PHOTON_SUM] += np.uint64(np.sum(ph_nums.astype(np.uint64)))
        rec_m = ph_nums < RECORD_PHOTONS
        if np.any(rec_m):
            ri = ph_nums[rec_m]
            record[ri, 14] = n_hits[rec_m]
            record[ri, 15] = last_slice[rec_m]

    for job_idx, (job_first, job_photons) in enumerate(jobs):
        sub_pos = 0
        while sub_pos < job_photons:
            cnt = min(chunk_size, job_photons - sub_pos)
            ph = (np.arange(cnt, dtype=np.uint32) + np.uint32(job_first + sub_pos))
            if photon_num_f32:
                # Wrong version: photon number round-tripped through float32 (loses bits above 2^24)
                ph = ph.astype(np.float32).astype(np.uint32)
            if mut.get("photon_num_24bit"):
                # Wrong version: photon number truncated to 24 bits
                ph = ph & np.uint32(0xFFFFFF)

            if mut.get("start_use_id_only"):
                ph = np.arange(cnt, dtype=np.uint32)

            px, py, pz = start_point_vec(
                ph,
                s,
                mode=mode,
                beam_width_override=bw_override,
                same_xy_word=bool(mut.get("same_xy_word", False)),
                tilted_straight_start=bool(mut.get("tilted_straight_start", False)),
            )

            dx = np.full(cnt, t(s.direction[0]), dtype=t)
            dy = np.full(cnt, t(s.direction[1]), dtype=t)
            dz = np.full(cnt, t(s.direction[2]), dtype=t)
            e = np.full(cnt, t(s.start_energy), dtype=t)
            n_hits = np.zeros(cnt, dtype=np.uint32)
            first_k = np.full(cnt, -1, dtype=np.int32)
            first_bx = np.full(cnt, -1, dtype=np.int32)
            first_by = np.full(cnt, -1, dtype=np.int32)

            # Record start (word 0..3)
            rec_m = ph < RECORD_PHOTONS
            if np.any(rec_m):
                ri = ph[rec_m]
                record[ri, 0] = ri
                record[ri, 1] = px[rec_m].astype(np.float32).view(np.uint32)
                record[ri, 2] = py[rec_m].astype(np.float32).view(np.uint32)
                record[ri, 3] = pz[rec_m].astype(np.float32).view(np.uint32)
                if record_step1_debug:
                    dbg_start[ri, 0] = px[rec_m].astype(np.float64)
                    dbg_start[ri, 1] = py[rec_m].astype(np.float64)
                    dbg_start[ri, 2] = pz[rec_m].astype(np.float64)

            # Gap 16: vacuum treated as water starts the first flight at p - gap * d with the normal step-1 word (no extra RNG)
            # Start stored in the record above stays at the entry face p.
            if vacuum_as_water:
                px = (px - gap_val * dx).astype(t)
                py = (py - gap_val * dy).astype(t)
                pz = (pz - gap_val * dz).astype(t)

            for step in range(1, MAX_HITS + 1):
                if ph.size == 0:
                    break
                rng_seed = (s.seed + job_idx) & 0xFFFFFFFF if job_in_rng else s.seed
                wx, wy, wz, _ = draws_vec(ph, step, 0, rng_seed)

                # Step 5: E in [10, 512]
                ok_e = in_range_vec(e, t(10.0), t(512.0))
                if not np.all(ok_e):
                    errors[0] += np.uint32(np.sum(~ok_e))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_e], px[ok_e], py[ok_e], pz[ok_e], dx[ok_e], dy[ok_e], dz[ok_e], e[ok_e]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_e], first_k[ok_e], first_bx[ok_e], first_by[ok_e]
                    wx, wy, wz = wx[ok_e], wy[ok_e], wz[ok_e]
                    if ph.size == 0:
                        break

                # Step 6: mu(E)
                mc, mp = mu_vec(e, table, mode, pe_scale=pe_scale, klein_nishina_sigma=klein_nishina_sigma)
                mt = (mc + mp).astype(t)
                ok_m = in_range_vec(mt, t(0.09), t(6.0))
                if not np.all(ok_m):
                    errors[1] += np.uint32(np.sum(~ok_m))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_m], px[ok_m], py[ok_m], pz[ok_m], dx[ok_m], dy[ok_m], dz[ok_m], e[ok_m]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_m], first_k[ok_m], first_bx[ok_m], first_by[ok_m]
                    wx, wy, wz, mt, mp = wx[ok_m], wy[ok_m], wz[ok_m], mt[ok_m], mp[ok_m]
                    if ph.size == 0:
                        break

                # Step 7: path
                u_path = unit_vec(wx, t)
                if same_path_type:
                    u_type = u_path
                else:
                    u_type = unit_vec(wy, t)

                if same_path_phi:
                    u_phi = u_path
                elif same_type_phi or (same_type_phi_step2 and step >= 2):
                    u_phi = u_type
                else:
                    u_phi = unit_vec(wz, t)

                path = (np.maximum(-np.log(u_path), t(0.0)) / mt + path_bias).astype(t)
                ok_p = in_range_vec(path, t(0.0), t(1000.0))
                if not np.all(ok_p):
                    errors[2] += np.uint32(np.sum(~ok_p))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_p], px[ok_p], py[ok_p], pz[ok_p], dx[ok_p], dy[ok_p], dz[ok_p], e[ok_p]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_p], first_k[ok_p], first_bx[ok_p], first_by[ok_p]
                    u_type, u_phi, mt, mp, path = u_type[ok_p], u_phi[ok_p], mt[ok_p], mp[ok_p], path[ok_p]
                    if ph.size == 0:
                        break

                # Step 8: move
                if path_along_z:
                    # Wrong version for Test 18: divide distance by dz so z-flight equals path
                    scale_z = np.where(np.abs(dz) > t(1e-6), t(1.0) / np.abs(dz), t(1.0)).astype(t)
                    px = (px + path * scale_z * dx).astype(t)
                    py = (py + path * scale_z * dy).astype(t)
                    pz = (pz + path * scale_z * dz).astype(t)
                else:
                    px = (px + path * dx).astype(t)
                    py = (py + path * dy).astype(t)
                    pz = (pz + path * dz).astype(t)

                if step == 1:
                    rec_m = ph < RECORD_PHOTONS
                    if np.any(rec_m):
                        ri = ph[rec_m]
                        record[ri, 4] = path[rec_m].astype(np.float32).view(np.uint32)
                        rec_px = px[rec_m]
                        rec_py = py[rec_m]
                        rec_pz = pz[rec_m]
                        if mut.get("record_place_shift"):
                            rec_px = (rec_px + t(mut["record_place_shift"])).astype(t)
                        record[ri, 5] = rec_px.astype(np.float32).view(np.uint32)
                        record[ri, 6] = rec_py.astype(np.float32).view(np.uint32)
                        record[ri, 7] = rec_pz.astype(np.float32).view(np.uint32)
                        if record_step1_debug:
                            dbg_path1[ri] = path[rec_m].astype(np.float64)
                            dbg_place1[ri, 0] = px[rec_m].astype(np.float64)
                            dbg_place1[ri, 1] = py[rec_m].astype(np.float64)
                            dbg_place1[ri, 2] = pz[rec_m].astype(np.float64)
                            dbg_u_type[ri] = u_type[rec_m].astype(np.float64)
                            dbg_ptype[ri] = (mp[rec_m] / mt[rec_m]).astype(np.float64)

                # Step 9: inside check
                inside = (
                    (pz >= box_z_min) & (pz < box_z_max)
                    & (px > box_x_min) & (px < box_x_max)
                    & (py > box_y_min) & (py < box_y_max)
                )
                if step == 1 and vacuum_as_water and (not vacuum_lost):
                    in_vac = (~inside) & (path < gap_val)
                else:
                    in_vac = np.zeros(ph.size, dtype=bool)
                out_m = (~inside) & (~in_vac)
                if np.any(out_m):
                    if step == 1:
                        no_hit += int(np.sum(out_m))
                        rec_out = out_m & (ph < RECORD_PHOTONS)
                        if np.any(rec_out):
                            ri = ph[rec_out]
                            record[ri, 8] = 30
                            record[ri, 9] = 0
                    left_cnt += int(np.sum(out_m))
                    counters[C_LEFT] += np.uint64(np.sum(counts_vec(e[out_m], t).astype(np.uint64)))
                    _finish_batch(ph[out_m], n_hits[out_m], np.full(int(np.sum(out_m)), 30, np.uint32))

                keep_in = ~out_m
                if not np.all(keep_in):
                    ph, px, py, pz, dx, dy, dz, e = ph[keep_in], px[keep_in], py[keep_in], pz[keep_in], dx[keep_in], dy[keep_in], dz[keep_in], e[keep_in]
                    n_hits, first_k, first_bx, first_by = n_hits[keep_in], first_k[keep_in], first_bx[keep_in], first_by[keep_in]
                    u_type, u_phi, mt, mp = u_type[keep_in], u_phi[keep_in], mt[keep_in], mp[keep_in]
                    in_vac = in_vac[keep_in]
                    if ph.size == 0:
                        break

                # Step 11: slice and bin (for vacuum-as-water step-1 hits in vacuum, no dose/first_hit/idx error)
                k = slice_of_vec(pz)
                bx = bin_of_vec(px)
                by = bin_of_vec(py)
                if mirror_x:
                    bx = (29 - bx).astype(np.int32)
                ok_idx = in_vac | ((k >= 0) & (k <= 29) & (bx >= 0) & (bx <= 29) & (by >= 0) & (by <= 29))
                if not np.all(ok_idx):
                    errors[3] += np.uint32(np.sum(~ok_idx))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_idx], px[ok_idx], py[ok_idx], pz[ok_idx], dx[ok_idx], dy[ok_idx], dz[ok_idx], e[ok_idx]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_idx], first_k[ok_idx], first_bx[ok_idx], first_by[ok_idx]
                    u_type, u_phi, mt, mp, k, bx, by = u_type[ok_idx], u_phi[ok_idx], mt[ok_idx], mp[ok_idx], k[ok_idx], bx[ok_idx], by[ok_idx]
                    in_vac = in_vac[ok_idx]
                    if ph.size == 0:
                        break

                if step == 1:
                    not_vac = ~in_vac
                    if np.any(not_vac):
                        np.add.at(first_hits, k[not_vac], 1)
                    first_k = k.copy()
                    first_bx = bx.copy()
                    first_by = by.copy()
                    rec_m = ph < RECORD_PHOTONS
                    if np.any(rec_m):
                        ri = ph[rec_m]
                        sk = k[rec_m] + int(mut.get("record_slice_offset", 0))
                        record[ri, 8] = sk.astype(np.uint32)

                k_use = first_k if use_first_hit_slice else k
                bx_use = first_bx if use_first_hit_xy else bx
                by_use = first_by if use_first_hit_xy else by

                # Step 12: photoelectric vs Compton
                is_pe = (u_type * mt) < mp
                if np.any(is_pe):
                    n_pe = int(np.sum(is_pe))
                    photoelectric += n_pe
                    dep_pe = counts_vec(e[is_pe], t)
                    dep_pe_m = ~in_vac[is_pe]
                    if np.any(dep_pe_m):
                        _deposit_batch(
                            k_use[is_pe][dep_pe_m],
                            bx_use[is_pe][dep_pe_m],
                            by_use[is_pe][dep_pe_m],
                            px[is_pe][dep_pe_m],
                            py[is_pe][dep_pe_m],
                            dep_pe[dep_pe_m],
                            np.ones(int(np.sum(dep_pe_m)), dtype=bool),
                            np.zeros(int(np.sum(dep_pe_m)), dtype=bool),
                        )
                    if step == 1:
                        rec_pe = is_pe & (ph < RECORD_PHOTONS)
                        if np.any(rec_pe):
                            ri = ph[rec_pe]
                            record[ri, 9] = np.uint32(1 if mut.get("record_flip_type") else 2)
                    _finish_batch(ph[is_pe], n_hits[is_pe] + np.uint32(1), k[is_pe].astype(np.uint32))

                is_c = ~is_pe
                if not np.any(is_c):
                    ph = ph[:0]
                    break
                ph, px, py, pz, dx, dy, dz, e = ph[is_c], px[is_c], py[is_c], pz[is_c], dx[is_c], dy[is_c], dz[is_c], e[is_c]
                n_hits, first_k, first_bx, first_by = n_hits[is_c], first_k[is_c], first_bx[is_c], first_by[is_c]
                u_phi, k, bx, by, k_use, bx_use, by_use = u_phi[is_c], k[is_c], bx[is_c], by[is_c], k_use[is_c], bx_use[is_c], by_use[is_c]
                in_vac = in_vac[is_c]

                if step == 1:
                    rec_c = ph < RECORD_PHOTONS
                    if np.any(rec_c):
                        ri = ph[rec_c]
                        # Gap 18: record_flip_type flips ONLY type 2 -> 1 (leave type 1 as 1)
                        record[ri, 9] = np.uint32(1)

                # Step 13: Compton scatter (section 7.4 line 13: count Compton before scatter and checks)
                compton += int(ph.size)
                n_hits = n_hits + np.uint32(1)
                sc_cos, sc_e, sc_ok, sc_margin = scatter_vec(ph, step, e, s.seed, mode)
                if step == 1 and record_step1_debug:
                    rec_c = ph < RECORD_PHOTONS
                    if np.any(rec_c):
                        dbg_min_margin[ph[rec_c]] = sc_margin[rec_c]

                if not np.all(sc_ok):
                    errors[4] += np.uint32(np.sum(~sc_ok))
                    ph, px, py, pz, dx, dy, dz, e = ph[sc_ok], px[sc_ok], py[sc_ok], pz[sc_ok], dx[sc_ok], dy[sc_ok], dz[sc_ok], e[sc_ok]
                    n_hits, first_k, first_bx, first_by = n_hits[sc_ok], first_k[sc_ok], first_bx[sc_ok], first_by[sc_ok]
                    u_phi, k, bx, by, k_use, bx_use, by_use = u_phi[sc_ok], k[sc_ok], bx[sc_ok], by[sc_ok], k_use[sc_ok], bx_use[sc_ok], by_use[sc_ok]
                    sc_cos, sc_e = sc_cos[sc_ok], sc_e[sc_ok]
                    in_vac = in_vac[sc_ok]
                    if ph.size == 0:
                        break

                # Step 14: s.energy in [1, E]
                ok_se = in_range_vec(sc_e, t(1.0), e)
                if not np.all(ok_se):
                    errors[5] += np.uint32(np.sum(~ok_se))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_se], px[ok_se], py[ok_se], pz[ok_se], dx[ok_se], dy[ok_se], dz[ok_se], e[ok_se]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_se], first_k[ok_se], first_bx[ok_se], first_by[ok_se]
                    u_phi, k, bx, by, k_use, bx_use, by_use = u_phi[ok_se], k[ok_se], bx[ok_se], by[ok_se], k_use[ok_se], bx_use[ok_se], by_use[ok_se]
                    sc_cos, sc_e = sc_cos[ok_se], sc_e[ok_se]
                    in_vac = in_vac[ok_se]
                    if ph.size == 0:
                        break

                # Step 15: turn
                if phi_half:
                    phi = (t(PI) * u_phi).astype(t)
                else:
                    phi = (t(PI) * (t(2.0) * u_phi - t(1.0))).astype(t)
                tx, ty, tz, tw = turn_vec(dx, dy, dz, sc_cos, phi, mode, always_z=turn_always_z, g_always_one=turn_g_one, use_length=turn_use_length)
                ok_tw = in_range_vec(tw, t(0.99), t(1.01))
                if not np.all(ok_tw):
                    errors[6] += np.uint32(np.sum(~ok_tw))
                    if not continue_after_w2266:
                        ph, px, py, pz, dx, dy, dz, e = ph[ok_tw], px[ok_tw], py[ok_tw], pz[ok_tw], dx[ok_tw], dy[ok_tw], dz[ok_tw], e[ok_tw]
                        n_hits, first_k, first_bx, first_by = n_hits[ok_tw], first_k[ok_tw], first_bx[ok_tw], first_by[ok_tw]
                        k, bx, by, k_use, bx_use, by_use = k[ok_tw], bx[ok_tw], by[ok_tw], k_use[ok_tw], bx_use[ok_tw], by_use[ok_tw]
                        sc_cos, sc_e, tx, ty, tz = sc_cos[ok_tw], sc_e[ok_tw], tx[ok_tw], ty[ok_tw], tz[ok_tw]
                        in_vac = in_vac[ok_tw]
                        if ph.size == 0:
                            break

                tlen2 = (tx * tx + ty * ty + tz * tz).astype(t)
                ok_tl = in_range_vec(tlen2, t(0.9999), t(1.0001))
                if not np.all(ok_tl):
                    errors[7] += np.uint32(np.sum(~ok_tl))
                    ph, px, py, pz, dx, dy, dz, e = ph[ok_tl], px[ok_tl], py[ok_tl], pz[ok_tl], dx[ok_tl], dy[ok_tl], dz[ok_tl], e[ok_tl]
                    n_hits, first_k, first_bx, first_by = n_hits[ok_tl], first_k[ok_tl], first_bx[ok_tl], first_by[ok_tl]
                    k, bx, by, k_use, bx_use, by_use = k[ok_tl], bx[ok_tl], by[ok_tl], k_use[ok_tl], bx_use[ok_tl], by_use[ok_tl]
                    sc_cos, sc_e, tx, ty, tz = sc_cos[ok_tl], sc_e[ok_tl], tx[ok_tl], ty[ok_tl], tz[ok_tl]
                    in_vac = in_vac[ok_tl]
                    if ph.size == 0:
                        break

                if step == 1:
                    rec_m = ph < RECORD_PHOTONS
                    if np.any(rec_m):
                        ri = ph[rec_m]
                        rc = sc_cos[rec_m]
                        rtx, rty, rtz = tx[rec_m], ty[rec_m], tz[rec_m]
                        if mut.get("record_cos_bias"):
                            rc = (rc + t(mut["record_cos_bias"])).astype(t)
                        if mut.get("record_dir_bias"):
                            rtx = (rtx + t(mut["record_dir_bias"])).astype(t)
                        record[ri, 10] = rc.astype(np.float32).view(np.uint32)
                        record[ri, 11] = rtx.astype(np.float32).view(np.uint32)
                        record[ri, 12] = rty.astype(np.float32).view(np.uint32)
                        record[ri, 13] = rtz.astype(np.float32).view(np.uint32)
                        if record_step1_debug:
                            dbg_cos1[ri] = rc.astype(np.float64)
                            dbg_dir1[ri, 0] = rtx.astype(np.float64)
                            dbg_dir1[ri, 1] = rty.astype(np.float64)
                            dbg_dir1[ri, 2] = rtz.astype(np.float64)

                # Step 16: cutoff
                ends = sc_e <= cutoff_val
                if skip_compton_at_cutoff:
                    compton -= int(np.sum(ends))

                e_new = np.where(ends, t(0.0), sc_e).astype(t)
                dep_c = (counts_vec(e, t) - counts_vec(e_new, t)).astype(np.uint32)
                dep_c_m = ~in_vac
                if np.any(dep_c_m):
                    _deposit_batch(
                        k_use[dep_c_m],
                        bx_use[dep_c_m],
                        by_use[dep_c_m],
                        px[dep_c_m],
                        py[dep_c_m],
                        dep_c[dep_c_m],
                        np.zeros(int(np.sum(dep_c_m)), dtype=bool),
                        ends[dep_c_m],
                    )

                if np.any(ends):
                    cutoff_cnt += int(np.sum(ends))
                    _finish_batch(ph[ends], n_hits[ends], k[ends].astype(np.uint32))

                alive = ~ends
                ph, px, py, pz, e = ph[alive], px[alive], py[alive], pz[alive], e_new[alive]
                dx, dy, dz = tx[alive], ty[alive], tz[alive]
                n_hits, first_k, first_bx, first_by = n_hits[alive], first_k[alive], first_bx[alive], first_by[alive]

            # Step 20: still alive after MAX_HITS
            if ph.size > 0:
                errors[8] += np.uint32(ph.size)

            sub_pos += cnt

    if f32_dose_slices is not None:
        # Overwrite slice counters from float32 accumulator (demonstrates non-associativity in Test 17)
        counters[C_SLICE : C_SLICE + SLICES] = np.rint(f32_dose_slices.astype(np.float64) * COUNTS_PER_KEV).astype(np.uint64)

    # Post-run counter mutations for isolated invariant tests
    if mut.get("left_counter_bias"):
        left_cnt += int(mut["left_counter_bias"])
    if mut.get("finished_bias"):
        finished += int(mut["finished_bias"])
    if mut.get("photon_sum_bias"):
        counters[C_PHOTON_SUM] = np.uint64(int(counters[C_PHOTON_SUM]) + int(mut["photon_sum_bias"]))
    if mut.get("error_word_bias") is not None:
        w_i, delta = mut["error_word_bias"]
        errors[int(w_i)] = np.uint32(int(errors[int(w_i)]) + int(delta))
    if mut.get("no_hit_scale"):
        delta = int(round(no_hit * (float(mut["no_hit_scale"]) - 1.0)))
        no_hit += delta
    if mut.get("first_hits_swap01"):
        d = int(mut["first_hits_swap01"])
        first_hits[0] = np.uint32(int(first_hits[0]) - d)
        first_hits[1] = np.uint32(int(first_hits[1]) + d)
    if mut.get("compton_scale"):
        compton = int(round(compton * float(mut["compton_scale"])))
    if mut.get("escaped_energy_scale"):
        counters[C_LEFT] = np.uint64(round(int(counters[C_LEFT]) * float(mut["escaped_energy_scale"])))
    if mut.get("unreachable_slice_hit") is not None:
        u_sl = int(mut["unreachable_slice_hit"])
        first_hits[u_sl] = np.uint32(int(first_hits[u_sl]) + 1)
    if mut.get("slice_energy_scale"):
        sc = float(mut["slice_energy_scale"])
        counters[C_SLICE : C_SLICE + SLICES] = np.rint(counters[C_SLICE : C_SLICE + SLICES].astype(np.float64) * sc).astype(np.uint64)
    if mut.get("profile_energy_scale"):
        sc = float(mut["profile_energy_scale"])
        counters[C_PROFILE : C_PICTURE] = np.rint(counters[C_PROFILE : C_PICTURE].astype(np.float64) * sc).astype(np.uint64)
    if mut.get("picture_energy_scale"):
        sc = float(mut["picture_energy_scale"])
        counters[C_PICTURE : C_LEFT] = np.rint(counters[C_PICTURE : C_LEFT].astype(np.float64) * sc).astype(np.uint64)
    if mut.get("pe_counter_scale"):
        photoelectric = int(round(photoelectric * float(mut["pe_counter_scale"])))
    if mut.get("header_seed_bias"):
        seed_out = (s.seed + int(mut["header_seed_bias"])) & 0xFFFFFFFF
    else:
        seed_out = s.seed
    if mut.get("header_run_number_bias"):
        run_num_out = (s.run_number + int(mut["header_run_number_bias"])) & 0xFFFFFFFF
    else:
        run_num_out = s.run_number
    if mut.get("header_photons_bias"):
        photons_out = s.photons + int(mut["header_photons_bias"])
    else:
        photons_out = s.photons

    out = RunOutput(
        counters=counters,
        first_hits=first_hits,
        no_hit=no_hit,
        finished=finished,
        compton=compton,
        photoelectric=photoelectric,
        cutoff=cutoff_cnt,
        left=left_cnt,
        errors=errors,
        seed=seed_out,
        run_number=run_num_out,
        photons=photons_out,
        record=record,
        filler_ok=not bool(mut.get("filler_left", False)),
    )
    if record_step1_debug:
        return out, {
            "u_type": dbg_u_type,
            "p_type": dbg_ptype,
            "min_margin": dbg_min_margin,
            "start": dbg_start,
            "place1": dbg_place1,
            "path1": dbg_path1,
            "cos1": dbg_cos1,
            "dir1": dbg_dir1,
        }
    return out
