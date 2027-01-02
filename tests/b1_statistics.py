"""B1 and hidden-case statistics & pre-comparison checks (METHODOLOGY.md §11.1–11.3)."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

from checks import parse_canonical_uint_str
from reference import COUNTS_PER_KEV, SLICE_MASS_G, SLICES, counts_vec

_REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK_RUNS_PY = _REPO_ROOT / "geant4-reference" / "check_runs.py"
SECTION6_BOX_CM = {"x": [-15.0, 15.0], "y": [-15.0, 15.0], "z": [0.0, 30.0]}
PROFILE_KEYS = (
    "profile_x_5cm",
    "profile_y_5cm",
    "profile_x_15cm",
    "profile_y_15cm",
    "profile_x_25cm",
    "profile_y_25cm",
)


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant: {token}")


def load_json_strict(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ValueError(f"Missing file: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"Empty file: {path}")
    data = json.loads(text, parse_constant=_reject_nan_constant)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return data


def _check_finite_array(vals: Any, expected_len: int, name: str) -> np.ndarray:
    if not isinstance(vals, list) or len(vals) != expected_len:
        raise ValueError(f"{name}: expected length {expected_len}, got {len(vals) if isinstance(vals, list) else type(vals)}")
    arr = np.asarray(vals, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name}: contains NaN or Inf")
    return arr


def check_geant4_folder(
    g4_dir: Path,
    expected_seeds: list[int],
    *,
    run_check_runs_script: bool = True,
    check_runs_py: Path = CHECK_RUNS_PY,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Verify exact files run_50.json..run_59.json, seeds, and check_runs.py (without inspecting doses)."""
    errs: list[str] = []
    expected_names = [f"run_{i}.json" for i in range(50, 60)]
    paths = [g4_dir / nm for nm in expected_names]
    if not g4_dir.is_dir():
        return [], [f"missing Geant4 folder: {g4_dir}"]

    runs: list[dict[str, Any]] = []
    for nm, p, exp_seed in zip(expected_names, paths, expected_seeds):
        try:
            d = load_json_strict(p)
        except Exception as exc:
            errs.append(f"{nm}: load_error:{type(exc).__name__}")
            continue
        if not _is_int_strict(d.get("seed")) or d.get("seed") != exp_seed:
            errs.append(f"{nm}: seed_mismatch")
        runs.append(d)

    if len(runs) != 10:
        errs.append("g4_run_count_mismatch")

    if run_check_runs_script and not errs:
        res = subprocess.run(
            [sys.executable, str(check_runs_py), *[str(p) for p in paths]],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            errs.append("g4_check_runs_py_failed")
    return runs, errs


def check_metadata_match(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
    *,
    expected_beam_cm: float | None = None,
) -> list[str]:
    """Compare energy, cutoff, photons, and slice_mass_g EXACTLY (no tolerance) before any dose is read."""
    errs: list[str] = []
    if len(engine_runs) != 10 or len(g4_runs) != 10:
        return [f"expected 10 runs each, got {len(engine_runs)} and {len(g4_runs)}"]

    fields = ("photon_energy_keV", "cutoff_keV", "photons", "slice_mass_g")
    seen_field_err: set[str] = set()
    for i, er in enumerate(engine_runs):
        for j, gr in enumerate(g4_runs):
            for fld in fields:
                ev, gv = er.get(fld), gr.get(fld)
                if ev is None or gv is None:
                    key = f"missing_{fld}"
                    if key not in seen_field_err:
                        seen_field_err.add(key)
                        errs.append(f"engine[{i}]_vs_g4[{j}]: missing_field:{fld}")
                elif fld == "photons":
                    if not (_is_int_strict(ev) and _is_int_strict(gv)):
                        key = f"invalid_{fld}"
                        if key not in seen_field_err:
                            seen_field_err.add(key)
                            errs.append(f"engine[{i}]_vs_g4[{j}]: invalid_field:{fld}")
                    elif ev != gv:
                        key = f"mismatch_{fld}"
                        if key not in seen_field_err:
                            seen_field_err.add(key)
                            errs.append(f"engine[{i}]_vs_g4[{j}]: metadata_mismatch:{fld}")
                else:
                    if not (_is_finite_num(ev) and _is_finite_num(gv)):
                        key = f"invalid_{fld}"
                        if key not in seen_field_err:
                            seen_field_err.add(key)
                            errs.append(f"engine[{i}]_vs_g4[{j}]: invalid_field:{fld}")
                    elif float(ev) != float(gv):
                        key = f"mismatch_{fld}"
                        if key not in seen_field_err:
                            seen_field_err.add(key)
                            errs.append(f"engine[{i}]_vs_g4[{j}]: metadata_mismatch:{fld}")
    if expected_beam_cm is not None:
        exp_b = float(expected_beam_cm)
        for j, gr in enumerate(g4_runs):
            gv = gr.get("beam_cm")
            if not _is_finite_num(gv) or float(gv) != exp_b:
                errs.append(f"g4[{j}]: metadata_mismatch:beam_cm")
    return errs


REQUIRED_B1_SCALAR_INTS = (
    "photons",
    "seed",
    "n_compton",
    "n_photoelectric",
    "n_cutoff",
    "n_escaped",
    "n_finished",
    "n_no_hit",
    "run_number",
    "photons_per_job",
)
REQUIRED_B1_SCALAR_NUMS = (
    "photon_energy_keV",
    "cutoff_keV",
    "energy_in_keV",
    "absorbed_keV",
    "escaped_keV",
    "slice_mass_g",
)
REQUIRED_B1_COUNT_STRS = ("left_counts", "photon_sum")
REQUIRED_B1_STRS = ("commit", "shader_sha256", "engine_js_sha256", "driver", "chrome")
REQUIRED_B1_LEN30_NUMS = ("slice_keV", *PROFILE_KEYS)
REQUIRED_B1_LEN30_INTS = ("first_hits",)
REQUIRED_B1_LEN30_COUNT_STRS = ("slice_counts",)
REQUIRED_B1_LEN180_COUNT_STRS = ("profile_counts",)
REQUIRED_B1_LEN900_NUMS = ("picture_keV",)
REQUIRED_B1_LEN900_COUNT_STRS = ("picture_counts",)


def _is_int_strict(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_finite_num(v: Any) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return math.isfinite(float(v))


def check_b1_engine_92(
    d: dict[str, Any],
    expected_seed: int,
    *,
    expected_photons: int | None = None,
    expected_energy_keV: float | None = None,
    expected_beam_cm: float | None = None,
    check_geometry: bool = False,
) -> list[str]:
    """Check ALL required section 11.1 fields, section 9.2 invariants, and section 6 geometry.

    Error strings NEVER include values from the run file (safe for b1/hidden output).
    """
    errs: list[str] = []

    # --- Require every section 11.1 field & exact lengths ---
    for k in REQUIRED_B1_SCALAR_INTS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not _is_int_strict(d[k]) or d[k] < 0:
            errs.append(f"invalid_field:{k}")

    for k in REQUIRED_B1_SCALAR_NUMS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not _is_finite_num(d[k]):
            errs.append(f"invalid_field:{k}")

    for k in REQUIRED_B1_COUNT_STRS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif parse_canonical_uint_str(d[k]) is None:
            errs.append(f"invalid_field:{k}")

    for k in REQUIRED_B1_STRS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], str) or not d[k].strip():
            errs.append(f"invalid_field:{k}")

    if "gpu" not in d:
        errs.append("missing_field:gpu")
    elif not isinstance(d["gpu"], dict) or not str(d["gpu"].get("vendor", "")).strip() or not str(d["gpu"].get("architecture", "")).strip():
        errs.append("invalid_field:gpu")

    if "errors" not in d:
        errs.append("missing_field:errors")
    elif not isinstance(d["errors"], list) or len(d["errors"]) != 9 or not all(_is_int_strict(x) for x in d["errors"]):
        errs.append("bad_length_or_type:errors")
    elif any(x != 0 for x in d["errors"]):
        errs.append("rule_92:error_words_nonzero")

    for k in REQUIRED_B1_LEN30_NUMS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES:
            errs.append(f"bad_length:{k}")
        elif not all(_is_finite_num(x) for x in d[k]):
            errs.append(f"non_finite:{k}")

    for k in REQUIRED_B1_LEN30_INTS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES or not all(_is_int_strict(x) and x >= 0 for x in d[k]):
            errs.append(f"bad_length_or_type:{k}")

    for k in REQUIRED_B1_LEN30_COUNT_STRS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES or any(parse_canonical_uint_str(x) is None for x in d[k]):
            errs.append(f"bad_length_or_type:{k}")

    for k in REQUIRED_B1_LEN180_COUNT_STRS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES * 6 or any(parse_canonical_uint_str(x) is None for x in d[k]):
            errs.append(f"bad_length_or_type:{k}")

    for k in REQUIRED_B1_LEN900_NUMS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES * 30 or not all(_is_finite_num(x) for x in d[k]):
            errs.append(f"bad_length_or_type:{k}")

    for k in REQUIRED_B1_LEN900_COUNT_STRS:
        if k not in d:
            errs.append(f"missing_field:{k}")
        elif not isinstance(d[k], list) or len(d[k]) != SLICES * 30 or any(parse_canonical_uint_str(x) is None for x in d[k]):
            errs.append(f"bad_length_or_type:{k}")

    # Seed & photons checks
    if _is_int_strict(d.get("seed")) and d["seed"] != expected_seed:
        errs.append("rule_92:seed_mismatch")
    photons = d.get("photons")
    if not _is_int_strict(photons) or photons <= 0:
        if "missing_field:photons" not in errs and "invalid_field:photons" not in errs:
            errs.append("invalid_field:photons")
        return errs
    if expected_photons is not None and photons != expected_photons:
        errs.append("rule_92:photons_mismatch")

    # Finished & photon sum (exact)
    if _is_int_strict(d.get("n_finished")) and d["n_finished"] != photons:
        errs.append("rule_92:finished_mismatch")
    p_sum = parse_canonical_uint_str(d.get("photon_sum"))
    if p_sum is not None:
        exp_sum = photons * (photons - 1) // 2
        if p_sum != exp_sum:
            errs.append("rule_92:photon_sum_mismatch")

    # Endings & first hits (exact)
    if all(_is_int_strict(d.get(k)) for k in ("n_photoelectric", "n_cutoff", "n_escaped")):
        if d["n_photoelectric"] + d["n_cutoff"] + d["n_escaped"] != photons:
            errs.append("rule_92:endings_sum_mismatch")
    fh = d.get("first_hits")
    if isinstance(fh, list) and len(fh) == SLICES and all(_is_int_strict(x) and x >= 0 for x in fh) and _is_int_strict(d.get("n_no_hit")):
        if sum(fh) + d["n_no_hit"] != photons:
            errs.append("rule_92:first_hits_no_hit_sum_mismatch")

    # Exact energy conservation via integer counts
    e_keV = expected_energy_keV if expected_energy_keV is not None else d.get("photon_energy_keV")
    sc_raw = d.get("slice_counts")
    sc_ints = [parse_canonical_uint_str(x) for x in sc_raw] if isinstance(sc_raw, list) and len(sc_raw) == SLICES else None
    lc_int = parse_canonical_uint_str(d.get("left_counts"))
    if sc_ints is not None and all(x is not None for x in sc_ints) and lc_int is not None and _is_finite_num(e_keV):
        e_counts = int(counts_vec(np.array([np.float32(float(e_keV))], dtype=np.float32), np.float32)[0])
        exp_e = photons * e_counts
        got_e = sum(int(x) for x in sc_ints if x is not None) + lc_int
        if got_e != exp_e:
            errs.append("rule_92:energy_conservation_mismatch")

    # Picture column sums equal each slice
    pc_raw = d.get("picture_counts")
    pc_ints = [parse_canonical_uint_str(x) for x in pc_raw] if isinstance(pc_raw, list) and len(pc_raw) == SLICES * 30 else None
    if pc_ints is not None and all(x is not None for x in pc_ints) and sc_ints is not None and all(x is not None for x in sc_ints):
        for k in range(SLICES):
            col_sum = sum(int(pc_ints[30 * k + bx]) for bx in range(30) if pc_ints[30 * k + bx] is not None)
            if col_sum != int(sc_ints[k]):  # type: ignore[arg-type]
                errs.append(f"rule_92:picture_slice_sum_mismatch:slice_{k}")
                break

    # Exact slice_keV == slice_counts / 4194304 ([Sabian], point 5)
    sl_kev = d.get("slice_keV")
    if (
        isinstance(sl_kev, list)
        and len(sl_kev) == SLICES
        and all(_is_finite_num(x) for x in sl_kev)
        and sc_ints is not None
        and all(x is not None for x in sc_ints)
    ):
        for k in range(SLICES):
            if float(sl_kev[k]) != int(sc_ints[k]) / COUNTS_PER_KEV:  # type: ignore[arg-type]
                errs.append(f"slice_keV_counts_mismatch:slice_{k}")
                break

    # Geometry vs section 6 (strict: require fields when check_geometry=True)
    if check_geometry:
        if "slices" not in d:
            errs.append("missing_field:slices")
        elif d["slices"] != SLICES:
            errs.append("geometry:slices_mismatch")
        if "box_cm" not in d:
            errs.append("missing_field:box_cm")
        elif d["box_cm"] != SECTION6_BOX_CM:
            errs.append("geometry:box_cm_mismatch")
        if "beam_size_cm" not in d:
            errs.append("missing_field:beam_size_cm")
        elif expected_beam_cm is not None and (not _is_finite_num(d["beam_size_cm"]) or float(d["beam_size_cm"]) != float(expected_beam_cm)):
            errs.append("geometry:beam_size_cm_mismatch")
        if "face" not in d:
            errs.append("missing_field:face")
        elif not isinstance(d["face"], list) or list(d["face"]) != [0, 0, 0]:
            errs.append("geometry:face_mismatch")
        if "direction" not in d:
            errs.append("missing_field:direction")
        elif not isinstance(d["direction"], list) or list(d["direction"]) != [0, 0, 1]:
            errs.append("geometry:direction_mismatch")
        if "gap_cm" not in d:
            errs.append("missing_field:gap_cm")
        elif not _is_finite_num(d["gap_cm"]) or float(d["gap_cm"]) != 0.1:
            errs.append("geometry:gap_cm_mismatch")
    return errs


def check_engine_runs_list(
    engine_runs: list[dict[str, Any]],
    expected_seeds: list[int] | None,
    *,
    expected_photons: int | None = None,
    expected_energy_keV: float | None = None,
    expected_beam_cm: float | None = None,
    expected_shader_sha256: str | None = None,
    expected_engine_js_sha256: str | None = None,
    commit_validator: Callable[[str], str | None] | None = None,
    check_geometry: bool = False,
    check_92_full: bool = False,
) -> list[str]:
    errs: list[str] = []
    if len(engine_runs) != 10:
        return [f"expected 10 engine runs, got {len(engine_runs)}"]
    seen_counts: set[tuple[int, ...]] = set()
    for i, d in enumerate(engine_runs):
        if expected_seeds is not None:
            exp_seed = expected_seeds[i]
            if not _is_int_strict(d.get("seed")) or d.get("seed") != exp_seed:
                errs.append(f"engine[{i}]: seed_mismatch")
        if expected_shader_sha256 is not None:
            if d.get("shader_sha256") != expected_shader_sha256:
                errs.append(f"engine[{i}]: shader_hash_mismatch")
        if expected_engine_js_sha256 is not None:
            if d.get("engine_js_sha256") != expected_engine_js_sha256:
                errs.append(f"engine[{i}]: engine_js_hash_mismatch")
        if commit_validator is not None:
            c_raw = d.get("commit")
            if not isinstance(c_raw, str):
                errs.append(f"engine[{i}]: invalid_commit")
            else:
                c_err = commit_validator(c_raw)
                if c_err is not None:
                    errs.append(f"engine[{i}]: {c_err}")
        sl: np.ndarray | None = None
        try:
            sl = _check_finite_array(d.get("slice_keV"), SLICES, f"engine[{i}]:slice_keV")
            if np.any(sl <= 0):
                errs.append(f"engine[{i}]: non_positive_slice_keV")
        except ValueError as exc:
            errs.append(str(exc))
        ev = d.get("errors")
        if not isinstance(ev, list) or len(ev) != 9 or not all(_is_int_strict(x) for x in ev):
            errs.append(f"engine[{i}]: error_words_missing")
        elif any(x != 0 for x in ev):
            errs.append(f"engine[{i}]: rule_92:error_words_nonzero")
        sc = d.get("slice_counts")
        sc_ints = [parse_canonical_uint_str(x) for x in sc] if isinstance(sc, list) and len(sc) == SLICES else None
        if sc_ints is None or any(x is None for x in sc_ints):
            errs.append(f"engine[{i}]: missing_or_invalid_slice_counts")
        else:
            key = tuple(int(x) for x in sc_ints if x is not None)
            if key in seen_counts:
                errs.append(f"engine[{i}]: duplicate slice_counts")
            seen_counts.add(key)
            if sl is not None:
                for k in range(SLICES):
                    if float(sl[k]) != key[k] / COUNTS_PER_KEV:
                        errs.append(f"engine[{i}]: slice_keV_counts_mismatch:slice_{k}")
                        break
        if check_92_full and expected_seeds is not None:
            e92 = check_b1_engine_92(
                d,
                expected_seeds[i],
                expected_photons=expected_photons,
                expected_energy_keV=expected_energy_keV,
                expected_beam_cm=expected_beam_cm,
                check_geometry=check_geometry,
            )
            errs.extend(f"engine[{i}]: {x}" for x in e92)
    return errs


def welch_log_ci(a_vals: np.ndarray, b_vals: np.ndarray) -> dict[str, Any]:
    """Exact Welch 95% confidence interval on log dose (section 11.2)."""
    a = np.asarray(a_vals, dtype=np.float64)
    b = np.asarray(b_vals, dtype=np.float64)
    if a.size != 10 or b.size != 10:
        raise ValueError(f"Expected 10 runs per side, got {a.size} and {b.size}")
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b)) and np.all(a > 0) and np.all(b > 0)):
        raise ValueError("Non-finite or non-positive dose values")
    la = np.log(a)
    lb = np.log(b)
    d = float(np.mean(la) - np.mean(lb))
    va = float(np.var(la, ddof=1) / 10.0)
    vb = float(np.var(lb, ddof=1) / 10.0)
    se = math.sqrt(va + vb)
    if se == 0.0:
        # Identical constant synthetic runs
        t_val = 0.0
        low = math.exp(d) - 1.0
        high = math.exp(d) - 1.0
        df = float("inf")
    else:
        df = ((va + vb) ** 2) / ((va * va) / 9.0 + (vb * vb) / 9.0)
        t_crit = float(stats.t.ppf(0.975, df))
        t_val = d / se
        low = math.exp(d - t_crit * se) - 1.0
        high = math.exp(d + t_crit * se) - 1.0
    passed = (low > -0.01) and (high < 0.01)
    return {
        "mean_a": float(np.mean(a)),
        "mean_b": float(np.mean(b)),
        "diff": math.exp(d) - 1.0,
        "low": low,
        "high": high,
        "se": se,
        "se_a": math.sqrt(va),
        "se_b": math.sqrt(vb),
        "df": df,
        "t": t_val,
        "pass": bool(passed),
    }


def _doses_matrix(runs: list[dict[str, Any]]) -> np.ndarray:
    mat = np.empty((len(runs), SLICES), dtype=np.float64)
    for i, r in enumerate(runs):
        sl = _check_finite_array(r.get("slice_keV"), SLICES, f"run[{i}]:slice_keV")
        photons = float(r["photons"])
        mass = float(r.get("slice_mass_g", SLICE_MASS_G))
        if photons <= 0 or mass <= 0:
            raise ValueError(f"run[{i}]: invalid photons={photons} or mass={mass}")
        mat[i] = sl / (mass * photons)
    return mat


def _half_max_edges(prof: np.ndarray) -> dict[str, float | None]:
    """Find left and right positions (cm, bin centre = bin - 14.5) where profile falls to half max."""
    if prof.size != 30 or float(np.max(prof)) <= 0.0:
        return {"low_cm": None, "high_cm": None}
    centers = np.arange(30, dtype=np.float64) - 14.5
    half = 0.5 * float(np.mean(prof[13:17]))
    if half <= 0.0:
        half = 0.5 * float(np.max(prof))
    low_cm: float | None = None
    for i in range(14):
        if prof[i] <= half <= prof[i + 1] and prof[i + 1] != prof[i]:
            frac = (half - prof[i]) / (prof[i + 1] - prof[i])
            low_cm = float(centers[i] + frac)
            break
    high_cm: float | None = None
    for i in range(15, 29):
        if prof[i] >= half >= prof[i + 1] and prof[i] != prof[i + 1]:
            frac = (prof[i] - half) / (prof[i] - prof[i + 1])
            high_cm = float(centers[i] + frac)
            break
    return {"low_cm": low_cm, "high_cm": high_cm}


def _compute_profile_diagnostics(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
) -> dict[str, Any]:
    if not all(all(k in r for k in PROFILE_KEYS) for r in engine_runs + g4_runs):
        return {"status": "not_present"}
    per_bin_t: dict[str, list[float]] = {}
    flagged: list[dict[str, Any]] = []
    max_abs_t = 0.0
    for key in PROFILE_KEYS:
        a = np.asarray([r[key] for r in engine_runs], dtype=np.float64)
        b = np.asarray([r[key] for r in g4_runs], dtype=np.float64)
        ts: list[float] = []
        for idx in range(30):
            va = float(np.var(a[:, idx], ddof=1) / 10.0)
            vb = float(np.var(b[:, idx], ddof=1) / 10.0)
            se = math.sqrt(va + vb)
            tv = float((np.mean(a[:, idx]) - np.mean(b[:, idx])) / se) if se > 0 else 0.0
            ts.append(tv)
            if abs(tv) > max_abs_t:
                max_abs_t = abs(tv)
            if abs(tv) > 6.35:
                flagged.append({"profile": key, "bin": idx, "t": tv})
        per_bin_t[key] = ts

    by_slice: dict[str, Any] = {}
    for z_cm in (5, 15, 25):
        kx, ky = f"profile_x_{z_cm}cm", f"profile_y_{z_cm}cm"
        ex = np.mean(np.asarray([r[kx] for r in engine_runs], dtype=np.float64), axis=0)
        ey = np.mean(np.asarray([r[ky] for r in engine_runs], dtype=np.float64), axis=0)
        gx = np.mean(np.asarray([r[kx] for r in g4_runs], dtype=np.float64), axis=0)
        gy = np.mean(np.asarray([r[ky] for r in g4_runs], dtype=np.float64), axis=0)
        def _sym(v: np.ndarray) -> dict[str, float | None]:
            lo, hi = float(np.sum(v[:15])), float(np.sum(v[15:]))
            return {"neg": lo, "pos": hi, "ratio": (hi / lo) if lo > 0 else None}
        tx, ty = float(np.sum(ex)), float(np.sum(ey))
        g_tx, g_ty = float(np.sum(gx)), float(np.sum(gy))
        by_slice[f"{z_cm}cm"] = {
            "engine_left_right": _sym(ex),
            "g4_left_right": _sym(gx),
            "engine_down_up": _sym(ey),
            "g4_down_up": _sym(gy),
            "engine_x_vs_y_ratio": (tx / ty) if ty > 0 else None,
            "g4_x_vs_y_ratio": (g_tx / g_ty) if g_ty > 0 else None,
            "engine_x_half_max": _half_max_edges(ex),
            "engine_y_half_max": _half_max_edges(ey),
            "g4_x_half_max": _half_max_edges(gx),
            "g4_y_half_max": _half_max_edges(gy),
        }
    return {
        "max_abs_profile_t": max_abs_t,
        "flagged_bins_gt_6_35": flagged,
        "per_bin_t": per_bin_t,
        "by_slice": by_slice,
    }


def _compute_hit_diagnostics(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for label, runs in (("engine", engine_runs), ("g4", g4_runs)):
        entry: dict[str, Any] = {}
        if all("first_hits" in r and "photons" in r for r in runs):
            shares = [1.0 - float(np.sum(r["first_hits"])) / float(r["photons"]) for r in runs]
            entry["no_hit_share"] = float(np.mean(shares))
        if all(k in r for r in runs for k in ("n_compton", "n_photoelectric", "escaped_keV", "photons")):
            entry["compton_per_photon"] = float(np.mean([float(r["n_compton"]) / float(r["photons"]) for r in runs]))
            entry["photoelectric_per_photon"] = float(np.mean([float(r["n_photoelectric"]) / float(r["photons"]) for r in runs]))
            entry["escaped_keV_per_photon"] = float(np.mean([float(r["escaped_keV"]) / float(r["photons"]) for r in runs]))
        out[label] = entry
    return out


def compare_b1(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
    *,
    expected_engine_seeds: list[int] | None = None,
    expected_g4_seeds: list[int] | None = None,
    expected_photons: int | None = None,
    expected_energy_keV: float | None = None,
    expected_beam_cm: float | None = None,
    expected_shader_sha256: str | None = None,
    expected_engine_js_sha256: str | None = None,
    commit_validator: Callable[[str], str | None] | None = None,
    on_before_intervals: Callable[[], None] | None = None,
    check_g4_beam_cm: bool = True,
    check_geometry: bool = False,
    check_92_full: bool = False,
) -> dict[str, Any]:
    """Compare 10 engine runs vs 10 Geant4 runs using section 11.1–11.3."""
    if len(engine_runs) != 10 or len(g4_runs) != 10:
        return {"pass": False, "pre_errors": [f"expected 10 runs each, got {len(engine_runs)} and {len(g4_runs)}"]}

    # Section 11.1 (point 3): compare metadata EXACTLY before any slice value of ours or Geant4's is looked at!
    meta_errors = check_metadata_match(
        engine_runs,
        g4_runs,
        expected_beam_cm=expected_beam_cm if check_g4_beam_cm else None,
    )
    if meta_errors:
        return {"pass": False, "pre_errors": meta_errors}

    pre_errors: list[str] = []
    if expected_g4_seeds is not None:
        for j, (d, s) in enumerate(zip(g4_runs, expected_g4_seeds)):
            if not _is_int_strict(d.get("seed")) or d.get("seed") != s:
                pre_errors.append(f"g4[{j}]: seed_mismatch")
    pre_errors.extend(check_engine_runs_list(
        engine_runs,
        expected_engine_seeds,
        expected_photons=expected_photons,
        expected_energy_keV=expected_energy_keV,
        expected_beam_cm=expected_beam_cm,
        expected_shader_sha256=expected_shader_sha256,
        expected_engine_js_sha256=expected_engine_js_sha256,
        commit_validator=commit_validator,
        check_geometry=check_geometry,
        check_92_full=check_92_full,
    ))
    if pre_errors:
        return {"pass": False, "pre_errors": pre_errors}

    try:
        a = _doses_matrix(engine_runs)
        b = _doses_matrix(g4_runs)
    except ValueError as exc:
        return {"pass": False, "pre_errors": [str(exc)]}

    if np.any(a <= 0) or np.any(b <= 0):
        return {"pass": False, "pre_errors": ["non-positive dose value"]}

    # Point 1 (section 11.4): exclusive attempt reservation AFTER all pre-checks pass, BEFORE first interval!
    if on_before_intervals is not None:
        on_before_intervals()

    total_ci = welch_log_ci(np.sum(a, axis=1), np.sum(b, axis=1))
    slice_cis = [welch_log_ci(a[:, k], b[:, k]) for k in range(SLICES)]
    all_pass = total_ci["pass"] and all(c["pass"] for c in slice_cis)

    # Noise variance ratio (section 11.1 extra rule)
    var_a = float(np.sum(np.var(np.log(a), axis=0, ddof=1)))
    var_b = float(np.sum(np.var(np.log(b), axis=0, ddof=1)))
    noise_ratio = var_a / var_b if var_b > 0 else float("inf")
    noise_ok = 0.5 <= noise_ratio <= 2.0

    # Section 11.3 diagnostics (point 30: per-side slice noise and >0.12% warnings)
    mean_ln_a = np.mean(np.log(a), axis=1)
    mean_ln_b = np.mean(np.log(b), axis=1)
    d_avg = float(np.mean(mean_ln_a) - np.mean(mean_ln_b))
    va_avg = float(np.var(mean_ln_a, ddof=1) / 10.0)
    vb_avg = float(np.var(mean_ln_b, ddof=1) / 10.0)
    se_avg = math.sqrt(va_avg + vb_avg)
    avg_t = d_avg / se_avg if se_avg > 0 else 0.0
    slice_ts = np.array([c["t"] for c in slice_cis], dtype=np.float64)
    spread_sd = float(np.std(slice_ts, ddof=1)) if slice_ts.size > 1 else 0.0
    max_se = max(c["se"] for c in slice_cis)
    eng_noise = [c["se_a"] for c in slice_cis]
    g4_noise = [c["se_b"] for c in slice_cis]
    eng_noise_warn = [k for k, v in enumerate(eng_noise) if v > 0.0012]
    g4_noise_warn = [k for k, v in enumerate(g4_noise) if v > 0.0012]

    return {
        "pass": bool(all_pass),
        "pre_errors": [],
        "total": total_ci,
        "slices": slice_cis,
        "noise_ratio": noise_ratio,
        "noise_ok": bool(noise_ok),
        "diagnostics": {
            "max_slice_se": max_se,
            "engine_slice_noise": eng_noise,
            "g4_slice_noise": g4_noise,
            "max_engine_slice_noise": max(eng_noise),
            "max_g4_slice_noise": max(g4_noise),
            "engine_noise_warnings_gt_0_12pct": eng_noise_warn,
            "g4_noise_warnings_gt_0_12pct": g4_noise_warn,
            "avg_diff": math.exp(d_avg) - 1.0,
            "avg_t": avg_t,
            "slice_t_sd": spread_sd,
            "side_profiles": _compute_profile_diagnostics(engine_runs, g4_runs),
            "hits_and_no_hit": _compute_hit_diagnostics(engine_runs, g4_runs),
        },
    }


def format_b1_comparison_rows(res: dict[str, Any]) -> list[dict[str, Any]]:
    """Build the 31 rows of section 11.2 (total + slices 0..29)."""
    rows: list[dict[str, Any]] = []
    if "total" in res:
        t = res["total"]
        rows.append({
            "name": "total",
            "our_dose": t["mean_a"],
            "g4_dose": t["mean_b"],
            "diff": t["diff"],
            "low": t["low"],
            "high": t["high"],
            "pass": bool(t["pass"]),
        })
    for k, c in enumerate(res.get("slices", [])):
        rows.append({
            "name": f"slice_{k}",
            "our_dose": c["mean_a"],
            "g4_dose": c["mean_b"],
            "diff": c["diff"],
            "low": c["low"],
            "high": c["high"],
            "pass": bool(c["pass"]),
        })
    return rows


def wrong_compare_by_max(engine_runs: list[dict[str, Any]], g4_runs: list[dict[str, Any]]) -> dict[str, Any]:
    """INTENTIONALLY WRONG comparison dividing each slice diff by the LARGEST dose (section 11.2, F2149)."""
    a = _doses_matrix(engine_runs)
    b = _doses_matrix(g4_runs)
    max_dose = float(np.max(np.mean(b, axis=0)))
    ok = True
    slices = []
    for k in range(SLICES):
        d = float(np.mean(a[:, k]) - np.mean(b[:, k])) / max_dose
        va = float(np.var(a[:, k] / max_dose, ddof=1) / 10.0)
        vb = float(np.var(b[:, k] / max_dose, ddof=1) / 10.0)
        se = math.sqrt(va + vb)
        if se == 0.0:
            low = high = d
        else:
            df = ((va + vb) ** 2) / ((va * va) / 9.0 + (vb * vb) / 9.0)
            tc = float(stats.t.ppf(0.975, df))
            low, high = d - tc * se, d + tc * se
        sp = (low > -0.01) and (high < 0.01)
        ok = ok and sp
        slices.append({"diff": d, "low": low, "high": high, "pass": sp})
    return {"pass": bool(ok), "slices": slices}


def _make_synthetic_runs(
    base_slices: np.ndarray,
    seed_start: int,
    *,
    last_slice_scale: float = 1.0,
    noise_rel: float = 0.0005,
    rng_seed: int = 12345,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(rng_seed)
    runs = []
    for i in range(10):
        noise = 1.0 + rng.normal(0.0, noise_rel, size=base_slices.size)
        sl = base_slices * noise
        if sl.size == SLICES:
            sl = sl.copy()
            sl[-1] *= last_slice_scale
        sc_ints = [int(round(float(v) * COUNTS_PER_KEV)) for v in sl]
        sl_exact = [c / COUNTS_PER_KEV for c in sc_ints]
        runs.append(
            {
                "seed": seed_start + i,
                "photons": 14_000_000,
                "photon_energy_keV": 510.99891,
                "cutoff_keV": 10.0,
                "slice_mass_g": 900.0,
                "slice_keV": sl_exact,
                "slice_counts": [str(c) for c in sc_ints],
                "errors": [0] * 9,
                "shader_sha256": "a" * 64,
                "engine_js_sha256": "b" * 64,
            }
        )
    return runs


def run_selftest() -> tuple[int, list[dict[str, Any]]]:
    """Run all section 11.2 checks on synthetic data ONLY (never touches results/b1/geant4/)."""
    import copy
    import tempfile

    # Realistic depth shape where last slice is ~16.2% of max (from B1_TEST.md)
    z = np.arange(SLICES, dtype=np.float64)
    base = 1.0e9 * np.exp(-0.062 * z)
    g4 = _make_synthetic_runs(base, 1_000_050, noise_rel=0.0004, rng_seed=101)
    eng_eq = _make_synthetic_runs(base, 1_000_000, noise_rel=0.0004, rng_seed=202)
    eng_last12 = _make_synthetic_runs(base, 1_000_000, last_slice_scale=1.012, noise_rel=0.0004, rng_seed=303)
    eng_29 = _make_synthetic_runs(base[:29], 1_000_000, noise_rel=0.0004, rng_seed=404)
    eng_9 = eng_eq[:9]
    eng_nan = _make_synthetic_runs(base, 1_000_000, noise_rel=0.0004, rng_seed=505)
    eng_nan[0]["slice_keV"][5] = float("nan")

    results: list[dict[str, Any]] = []
    wrong_answers = 0

    def record(name: str, expected_pass: bool, got_pass: bool, note: str) -> None:
        nonlocal wrong_answers
        ok = got_pass == expected_pass
        if not ok:
            wrong_answers += 1
        results.append(
            {
                "case": name,
                "expected": "PASS" if expected_pass else "FAIL",
                "got": "PASS" if got_pass else "FAIL",
                "ok": ok,
                "note": note,
            }
        )

    r_eq = compare_b1(eng_eq, g4)
    record("equal_runs", True, bool(r_eq["pass"]), f"total_diff={r_eq['total']['diff']*100:.4f}%")

    r_last = compare_b1(eng_last12, g4)
    record("last_slice_1.2pct_off", False, bool(r_last["pass"]), f"last_low={r_last['slices'][-1]['low']*100:.3f}%")

    r_29 = compare_b1(eng_29, g4)
    record("29_slices", False, bool(r_29["pass"]), str(r_29.get("pre_errors", [])))

    r_9 = compare_b1(eng_9, g4)
    record("9_runs", False, bool(r_9["pass"]), str(r_9.get("pre_errors", [])))

    r_nan = compare_b1(eng_nan, g4)
    record("nan_value", False, bool(r_nan["pass"]), str(r_nan.get("pre_errors", [])))

    # Empty file check
    with tempfile.TemporaryDirectory() as td:
        empty_p = Path(td) / "empty.json"
        empty_p.write_text("", encoding="utf-8")
        try:
            load_json_strict(empty_p)
            empty_passed = True
        except Exception:
            empty_passed = False
    record("empty_file", False, empty_passed, "load_json_strict must reject empty file")

    # Ten times the same run, only the seeds differ (section 11.1, section 8)
    same_10 = []
    for i in range(10):
        c = dict(eng_eq[0])
        c["seed"] = 1_000_000 + i
        c["slice_keV"] = list(eng_eq[0]["slice_keV"])
        c["slice_counts"] = list(eng_eq[0]["slice_counts"])
        same_10.append(c)
    r_same = compare_b1(
        same_10,
        g4,
        expected_engine_seeds=[1_000_000 + i for i in range(10)],
        expected_g4_seeds=[1_000_050 + i for i in range(10)],
    )
    record("same_run_ten_times", False, bool(r_same["pass"]), str(r_same.get("pre_errors", [])[:2]))

    # Wrong compare dividing by largest dose MUST disagree with right one on last_slice_1.2pct_off
    r_wrong = wrong_compare_by_max(eng_last12, g4)
    distinguished = (not r_last["pass"]) and bool(r_wrong["pass"])
    record(
        "div_by_max_distinguished",
        True,
        distinguished,
        f"right={r_last['pass']} wrong_by_max={r_wrong['pass']} wrong_last_diff={r_wrong['slices'][-1]['diff']*100:.3f}%",
    )

    # Point 3: exact metadata match (no tolerance) BEFORE any slice value is looked at
    eng_e_tiny = copy.deepcopy(eng_eq)
    eng_e_tiny[0]["photon_energy_keV"] = 510.9989101
    eng_e_tiny[0]["slice_keV"][0] = float("nan")
    r_meta_exact = compare_b1(eng_e_tiny, g4)
    meta_only = (not r_meta_exact["pass"]) and all("metadata_mismatch:photon_energy_keV" in e for e in r_meta_exact.get("pre_errors", [])) and len(r_meta_exact.get("pre_errors", [])) == 1
    record("metadata_exact_before_slices", True, meta_only, str(r_meta_exact.get("pre_errors", [])))

    g4_beam_tiny = copy.deepcopy(g4)
    for r in g4_beam_tiny:
        r["beam_cm"] = 10.0
    g4_beam_tiny[3]["beam_cm"] = 10.0000001
    r_beam_exact = compare_b1(eng_eq, g4_beam_tiny, expected_beam_cm=10.0, check_g4_beam_cm=True)
    record("hidden_beam_cm_exact", False, bool(r_beam_exact["pass"]), str(r_beam_exact.get("pre_errors", [])))

    # Point 4: shader_sha256 and engine_js_sha256 checked on all 10 saved runs
    eng_bad_sh = copy.deepcopy(eng_eq)
    eng_bad_sh[7]["shader_sha256"] = "c" * 64
    r_bad_sh = compare_b1(eng_bad_sh, g4, expected_shader_sha256="a" * 64, expected_engine_js_sha256="b" * 64)
    record("saved_shader_hash_mismatch", False, bool(r_bad_sh["pass"]), str(r_bad_sh.get("pre_errors", [])))

    eng_bad_js = copy.deepcopy(eng_eq)
    eng_bad_js[4]["engine_js_sha256"] = "d" * 64
    r_bad_js = compare_b1(eng_bad_js, g4, expected_shader_sha256="a" * 64, expected_engine_js_sha256="b" * 64)
    record("saved_engine_js_hash_mismatch", False, bool(r_bad_js["pass"]), str(r_bad_js.get("pre_errors", [])))

    # Point 5: slice_keV must equal slice_counts / 4194304 before comparison
    eng_kev_tamper = copy.deepcopy(eng_eq)
    eng_kev_tamper[0]["slice_keV"][-1] *= 1.012
    r_kev = compare_b1(eng_kev_tamper, g4)
    kev_caught = (not r_kev["pass"]) and any("slice_keV_counts_mismatch" in e for e in r_kev.get("pre_errors", []))
    record("slice_keV_counts_mismatch", True, kev_caught, str(r_kev.get("pre_errors", [])))

    # Point 30: per-side 0.12% noise warning saved separately (warning only, not pass/fail)
    eng_noisy = copy.deepcopy(eng_eq)
    # Give slice 29 alternating +/-0.5% around mean -> per-side SE ~ 0.16% > 0.12%, still within +-1%
    for i, r in enumerate(eng_noisy):
        scale = 1.005 if i % 2 == 0 else 0.995
        c_new = int(round(int(r["slice_counts"][29]) * scale))
        r["slice_counts"][29] = str(c_new)
        r["slice_keV"][29] = c_new / COUNTS_PER_KEV
    r_noise30 = compare_b1(eng_noisy, g4)
    diag30 = r_noise30.get("diagnostics", {})
    noise30_ok = (
        bool(r_noise30["pass"])
        and diag30.get("engine_noise_warnings_gt_0_12pct") == [29]
        and diag30.get("g4_noise_warnings_gt_0_12pct") == []
        and len(diag30.get("engine_slice_noise", [])) == SLICES
        and len(diag30.get("g4_slice_noise", [])) == SLICES
    )
    record(
        "per_side_noise_warning_0_12pct",
        True,
        noise30_ok,
        f"pass={r_noise30['pass']} eng_warn={diag30.get('engine_noise_warnings_gt_0_12pct')} g4_warn={diag30.get('g4_noise_warnings_gt_0_12pct')}",
    )

    # Point 36 / Gap 23: canonical decimal integer strings only (reject leading zeros, plain ints, signs, spaces, underscores, Unicode digits)
    # Every test keeps the EXACT same numeric value so it fails specifically with missing_or_invalid_slice_counts.
    s0 = eng_eq[0]["slice_counts"][0]
    s3 = eng_eq[3]["slice_counts"][0]
    u_s3 = s3[:-1] + chr(0x0660 + int(s3[-1]))
    us_s3 = s3[:1] + "_" + s3[1:] if len(s3) >= 2 else "0_0"

    eng_lz = copy.deepcopy(eng_eq)
    eng_lz[1]["slice_counts"] = ["0" + s for s in eng_lz[1]["slice_counts"]]
    eng_lz[1]["slice_keV"] = list(eng_eq[1]["slice_keV"])
    r_lz = compare_b1(eng_lz, g4)
    lz_errs = r_lz.get("pre_errors", [])
    record("slice_counts_leading_zero_rejected", True, (not bool(r_lz["pass"])) and any("missing_or_invalid_slice_counts" in str(e) for e in lz_errs), str(lz_errs))

    eng_int_sc = copy.deepcopy(eng_eq)
    eng_int_sc[2]["slice_counts"][0] = int(eng_int_sc[2]["slice_counts"][0])
    r_int_sc = compare_b1(eng_int_sc, g4)
    int_errs = r_int_sc.get("pre_errors", [])
    record("slice_counts_plain_int_rejected", True, (not bool(r_int_sc["pass"])) and any("missing_or_invalid_slice_counts" in str(e) for e in int_errs), str(int_errs))

    for bad_lbl, bad_txt in (
        ("plus_sign", "+" + s3),
        ("space_padded", " " + s3),
        ("underscore", us_s3),
        ("unicode_digit", u_s3),
        ("trailing_newline", s3 + "\n"),
    ):
        same_val = int(bad_txt) == int(s3)
        eng_bad_fmt = copy.deepcopy(eng_eq)
        eng_bad_fmt[3]["slice_counts"][0] = bad_txt
        r_bf = compare_b1(eng_bad_fmt, g4)
        bf_errs = r_bf.get("pre_errors", [])
        record(
            f"slice_counts_{bad_lbl}_rejected",
            True,
            same_val and (not bool(r_bf["pass"])) and any("missing_or_invalid_slice_counts" in str(e) for e in bf_errs),
            f"same_val={same_val} errs={bf_errs}",
        )

    # Zero itself ("0") is canonical; "00" is not
    record("canonical_zero_ok_double_zero_bad", True, (parse_canonical_uint_str("0") == 0) and (parse_canonical_uint_str("00") is None), "0 ok, 00 rejected")

    # Point 4: commit_validator rejects bad commit before comparison
    eng_c4 = copy.deepcopy(eng_eq)
    for r in eng_c4:
        r["commit"] = "a" * 40
    eng_c4[5]["commit"] = "c" * 64
    r_c4 = compare_b1(
        eng_c4,
        g4,
        commit_validator=lambda c: None if c == "a" * 40 else "commit_not_found",
    )
    record("saved_commit_validator_rejected", False, bool(r_c4["pass"]), str(r_c4.get("pre_errors", [])))

    # Point 1: on_before_intervals NOT called on pre-check failure, IS called before intervals on valid input
    cb_calls: list[str] = []
    compare_b1(eng_bad_sh, g4, expected_shader_sha256="a" * 64, on_before_intervals=lambda: cb_calls.append("bad"))
    compare_b1(eng_eq, g4, on_before_intervals=lambda: cb_calls.append("good"))
    record("on_before_intervals_order", True, cb_calls == ["good"], f"calls={cb_calls}")

    return wrong_answers, results
