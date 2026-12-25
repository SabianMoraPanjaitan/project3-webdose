"""B1 and hidden-case statistics & pre-comparison checks (METHODOLOGY.md §11.1–11.3)."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

from reference import SLICE_MASS_G, SLICES

_REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK_RUNS_PY = _REPO_ROOT / "geant4-reference" / "check_runs.py"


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
    """Verify exact files run_50.json..run_59.json, seeds, finiteness, and check_runs.py."""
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
            errs.append(f"{nm}: {exc}")
            continue
        if d.get("seed") != exp_seed:
            errs.append(f"{nm}: seed {d.get('seed')} != {exp_seed}")
        try:
            sl = _check_finite_array(d.get("slice_keV"), SLICES, f"{nm}:slice_keV")
            if np.any(sl <= 0):
                errs.append(f"{nm}: non-positive slice_keV")
        except ValueError as exc:
            errs.append(str(exc))
        runs.append(d)

    if len(runs) != 10:
        errs.append(f"expected 10 Geant4 runs, got {len(runs)}")

    if run_check_runs_script and not errs:
        res = subprocess.run(
            [sys.executable, str(check_runs_py), *[str(p) for p in paths]],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            errs.append(f"check_runs.py failed: {res.stdout.strip()} {res.stderr.strip()}")
    return runs, errs


def check_metadata_match(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
    *,
    expected_beam_cm: float | None = None,
) -> list[str]:
    """Compare energy, cutoff, photons, and slice_mass_g between every engine and Geant4 file."""
    errs: list[str] = []
    if len(engine_runs) != 10 or len(g4_runs) != 10:
        return [f"expected 10 engine and 10 Geant4 runs, got {len(engine_runs)} and {len(g4_runs)}"]

    fields = ("photon_energy_keV", "cutoff_keV", "photons", "slice_mass_g")
    for i, er in enumerate(engine_runs):
        for j, gr in enumerate(g4_runs):
            for fld in fields:
                ev, gv = er.get(fld), gr.get(fld)
                if ev is None or gv is None:
                    errs.append(f"missing {fld} in engine[{i}] or g4[{j}]")
                elif not math.isclose(float(ev), float(gv), rel_tol=1e-9, abs_tol=1e-9):
                    errs.append(f"mismatch {fld}: engine[{i}]={ev} != g4[{j}]={gv}")
        if expected_beam_cm is not None:
            for j, gr in enumerate(g4_runs):
                gv = gr.get("beam_cm")
                if gv is None or not math.isclose(float(gv), expected_beam_cm, rel_tol=1e-9, abs_tol=1e-9):
                    errs.append(f"g4[{j}].beam_cm={gv} != {expected_beam_cm}")
    return errs


def check_engine_runs_list(engine_runs: list[dict[str, Any]], expected_seeds: list[int]) -> list[str]:
    errs: list[str] = []
    if len(engine_runs) != 10:
        return [f"expected 10 engine runs, got {len(engine_runs)}"]
    seen_counts: set[tuple[str, ...]] = set()
    for i, (d, exp_seed) in enumerate(zip(engine_runs, expected_seeds)):
        if d.get("seed") != exp_seed:
            errs.append(f"engine[{i}]: seed {d.get('seed')} != {exp_seed}")
        try:
            sl = _check_finite_array(d.get("slice_keV"), SLICES, f"engine[{i}]:slice_keV")
            if np.any(sl <= 0):
                errs.append(f"engine[{i}]: non-positive slice_keV")
        except ValueError as exc:
            errs.append(str(exc))
        ev = d.get("errors")
        if not isinstance(ev, list) or len(ev) != 9 or any(x != 0 for x in ev):
            errs.append(f"engine[{i}]: nonzero or missing errors: {ev}")
        sc = d.get("slice_counts")
        if isinstance(sc, list) and len(sc) == SLICES:
            key = tuple(str(x) for x in sc)
            if key in seen_counts:
                errs.append(f"engine[{i}]: duplicate slice_counts")
            seen_counts.add(key)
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


def compare_b1(
    engine_runs: list[dict[str, Any]],
    g4_runs: list[dict[str, Any]],
    *,
    expected_engine_seeds: list[int] | None = None,
    expected_g4_seeds: list[int] | None = None,
    expected_beam_cm: float | None = None,
) -> dict[str, Any]:
    """Compare 10 engine runs vs 10 Geant4 runs using section 11.1–11.3."""
    pre_errors: list[str] = []
    if len(engine_runs) != 10 or len(g4_runs) != 10:
        return {"pass": False, "pre_errors": [f"expected 10 runs each, got {len(engine_runs)} and {len(g4_runs)}"]}
    if expected_engine_seeds is not None:
        pre_errors.extend(check_engine_runs_list(engine_runs, expected_engine_seeds))
    if expected_g4_seeds is not None:
        for j, (d, s) in enumerate(zip(g4_runs, expected_g4_seeds)):
            if d.get("seed") != s:
                pre_errors.append(f"g4[{j}]: seed {d.get('seed')} != {s}")
    pre_errors.extend(check_metadata_match(engine_runs, g4_runs, expected_beam_cm=expected_beam_cm))
    if pre_errors:
        return {"pass": False, "pre_errors": pre_errors}

    try:
        a = _doses_matrix(engine_runs)
        b = _doses_matrix(g4_runs)
    except ValueError as exc:
        return {"pass": False, "pre_errors": [str(exc)]}

    if np.any(a <= 0) or np.any(b <= 0):
        return {"pass": False, "pre_errors": ["non-positive dose value"]}

    total_ci = welch_log_ci(np.sum(a, axis=1), np.sum(b, axis=1))
    slice_cis = [welch_log_ci(a[:, k], b[:, k]) for k in range(SLICES)]
    all_pass = total_ci["pass"] and all(c["pass"] for c in slice_cis)

    # Noise variance ratio (section 11.1 extra rule)
    var_a = float(np.sum(np.var(np.log(a), axis=0, ddof=1)))
    var_b = float(np.sum(np.var(np.log(b), axis=0, ddof=1)))
    noise_ratio = var_a / var_b if var_b > 0 else float("inf")
    noise_ok = 0.5 <= noise_ratio <= 2.0

    # Section 11.3 diagnostics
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

    return {
        "pass": bool(all_pass),
        "pre_errors": [],
        "total": total_ci,
        "slices": slice_cis,
        "noise_ratio": noise_ratio,
        "noise_ok": bool(noise_ok),
        "diagnostics": {
            "max_slice_se": max_se,
            "avg_diff": math.exp(d_avg) - 1.0,
            "avg_t": avg_t,
            "slice_t_sd": spread_sd,
        },
    }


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
        runs.append(
            {
                "seed": seed_start + i,
                "photons": 14_000_000,
                "photon_energy_keV": 510.99891,
                "cutoff_keV": 10.0,
                "slice_mass_g": 900.0,
                "slice_keV": sl.tolist(),
                "slice_counts": [str(100000 + i * 37 + k) for k in range(sl.size)],
                "errors": [0] * 9,
            }
        )
    return runs


def run_selftest(tmp_dir: Path | None = None) -> tuple[int, list[dict[str, Any]]]:
    """Run all section 11.2 checks on synthetic data ONLY (never touches results/b1/geant4/)."""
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

    # Wrong compare dividing by largest dose MUST disagree with right one on last_slice_1.2pct_off
    r_wrong = wrong_compare_by_max(eng_last12, g4)
    distinguished = (not r_last["pass"]) and bool(r_wrong["pass"])
    record(
        "div_by_max_distinguished",
        True,
        distinguished,
        f"right={r_last['pass']} wrong_by_max={r_wrong['pass']} wrong_last_diff={r_wrong['slices'][-1]['diff']*100:.3f}%",
    )

    return wrong_answers, results
