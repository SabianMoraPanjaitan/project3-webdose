"""Pass/fail checks for all tests of METHODOLOGY.md section 9 and 7.4/7.5."""
from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

from reference import (
    BINS,
    C_LEFT,
    C_PHOTON_SUM,
    C_PICTURE,
    C_PROFILE,
    C_SLICE,
    COUNTS_PER_KEV,
    OFFICIAL_PHILOX_VECTORS,
    SLICES,
    RunOutput,
    RunSettings,
    counts_vec,
    mu_vec,
    philox_vec,
    turn_vec,
)

# Exact 9 check() calls required in engine.wgsl (section 7.4, 9.1)
EXPECTED_ENGINE_CHECKS = [
    "check(in_range(E, 10.0, 512.0), W_ERRORS + 0u)",
    "check(in_range(m.x + m.y, 0.09, 6.0), W_ERRORS + 1u)",
    "check(in_range(path, 0.0, 1000.0), W_ERRORS + 2u)",
    "check(k >= 0 && k <= 29 && bx >= 0 && bx <= 29 && by >= 0 && by <= 29, W_ERRORS + 3u)",
    "check(s.ok, W_ERRORS + 4u)",
    "check(in_range(s.energy, 1.0, E), W_ERRORS + 5u)",
    "check(in_range(t.w, 0.99, 1.01), W_ERRORS + 6u)",
    "check(in_range(dot(t.xyz, t.xyz), 0.9999, 1.0001), W_ERRORS + 7u)",
    "check(false, W_ERRORS + 8u)",
]

# Section 9.3 exact limits (single source of truth for selftest, stub, small, quick, big, full)
TEST6_COUNT_N = 4_194_304
TEST7_HALF_CM = 5.0
TEST7_CHI2_LIMIT = 180.8
TEST9_CHI2_LIMIT = 82.0
TEST9_MU_EXP = 0.0961871
TEST9_NO_HIT_SHARE = 0.055821
TEST9_NO_HIT_REL_LIMIT = 0.0055  # 0.55%
TEST9_BIN_PHOTON_LIMIT = 100
TEST10_CHI2_LIMIT = 111.1
TEST10_ENERGY_REL_LIMIT = 0.000005  # 0.0005%
TEST11_DOT_LIMIT = 0.0005
TEST11_COMP_LIMIT = 0.001
TEST11_PHI_CHI2_LIMIT = 89.9
TEST12_COMPTON_EXP = 4.3004
TEST12_COMPTON_REL_LIMIT = 0.0012  # 0.12%
TEST12_PE_EXP = 0.11343
TEST12_PE_REL_LIMIT = 0.004  # 0.4%
TEST12_LEFT_KEV_EXP = 188.382
TEST12_LEFT_REL_LIMIT = 0.0011  # 0.11%
TEST13_CUTOFF_SHARE_EXP = 0.306993
TEST13_CUTOFF_REL_LIMIT = 0.008  # 0.8%
TEST15C_SLICE_L1_LIMIT = 0.005  # 0.5%
TEST16D_SLICE_L1_LIMIT = 0.001  # 0.1%
TEST16D_PROFILE_L1_LIMIT = 0.005  # 0.5%
TEST16D_PICTURE_L1_LIMIT = 0.005  # 0.5%
TEST20_COMPTON_REL_LIMIT = 0.0017  # 0.17%
TEST20_PE_REL_LIMIT = 0.006  # 0.6%
TEST20_LEFT_REL_LIMIT = 0.0017  # 0.17%


@dataclass
class CheckResult:
    test: str
    name: str
    passed: bool
    limit: str
    measured: str
    expected: str
    details: dict[str, Any] | None = None


def _as_float(val: Any) -> float:
    """Convert JSON-decoded number to float, turning None/bool/non-numeric into NaN."""
    if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
        return float("nan")
    return float(val)


def _as_int_strict(val: Any) -> int | None:
    """Convert JSON-decoded whole number to int, returning None for None/bool/non-finite/non-integer."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float) and math.isfinite(val) and val.is_integer():
        return int(val)
    return None


def planned_seed(test_no: int, run: int = 0) -> int:
    return 2_000_000 + 100 * test_no + run


def validate_seed_allowed(seed: int, command: str) -> None:
    """Section 9.1 seed range isolation."""
    if 1_000_000 <= seed <= 1_999_999 and command != "b1":
        raise ValueError(f"Seed {seed} belongs to B1 (1,000,000..1,999,999) and is refused in {command}")
    if 3_000_000 <= seed <= 3_999_999 and command != "hidden":
        raise ValueError(f"Seed {seed} belongs to hidden (3,000,000..3,999,999) and is refused in {command}")


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _strip_wgsl_comments(text: str) -> str:
    """Strip // line comments and nesting-aware /* ... */ block comments (WGSL spec)."""
    out: list[str] = []
    i = 0
    n = len(text)
    depth = 0
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if depth == 0 and ch == "/" and nxt == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            depth += 1
            i += 2
            continue
        if depth > 0 and ch == "*" and nxt == "/":
            depth -= 1
            i += 2
            continue
        if depth == 0:
            out.append(ch)
        i += 1
    return "".join(out)


def _strip_py_comments(text: str) -> str:
    return re.sub(r"#.*", "", text)


_NUM_LITERAL_RE = re.compile(
    r"(?<![a-zA-Z0-9_])(?:"
    r"0[xX][0-9a-fA-F_]+(?:\.[0-9a-fA-F_]*)?[pP][+-]?[0-9a-zA-Z_]*"
    r"|0[xX][0-9a-zA-Z_]*(?:\.[0-9a-zA-Z_]*)?"
    r"|(?<!\.)\d[\d_]*\.[\d_.]*(?:[eE][+-]?[0-9a-zA-Z_]*)?[a-zA-Z_]*"
    r"|(?<![\d.])\.\d[\d_]*(?:\.[\d_.]*)?(?:[eE][+-]?[0-9a-zA-Z_]*)?[a-zA-Z_]*"
    r"|\d[\d_]*(?:[eE][+-]?[0-9a-zA-Z_]*)?[a-zA-Z_]*"
    r")"
)

_HEX_FLOAT_RE = re.compile(r"^0[xX]([0-9a-fA-F]+(?:\.[0-9a-fA-F]*)?)[pP]([+-]?\d+)[fh]?$")
_HEX_INT_RE = re.compile(r"^0[xX]([0-9a-fA-F]+)[ui]?$")
_BIGINT_RE = re.compile(r"^(\d+)n$")
_DEC_INT_RE = re.compile(r"^(\d+)[ui]?$")
_DEC_FLOAT_RE = re.compile(r"^(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?[fh]?$")


def _strip_num_underscores(s: str) -> str | None:
    if "__" in s or s.startswith("_") or s.endswith("_"):
        return None
    if "._" in s or "_." in s:
        return None
    return s.replace("_", "")


def _parse_numeric_token(tok: str) -> int | float | None:
    t = tok.strip()
    if not t:
        return None
    t = _strip_num_underscores(t)
    if t is None:
        return None
    if t.lower().startswith("0x"):
        m_hf = _HEX_FLOAT_RE.match(t)
        if m_hf:
            core = f"0x{m_hf.group(1)}p{m_hf.group(2)}"
            try:
                val = float.fromhex(core)
                return val if math.isfinite(val) else None
            except ValueError:
                return None
        m_hi = _HEX_INT_RE.match(t)
        if m_hi:
            try:
                return int(m_hi.group(1), 16)
            except ValueError:
                return None
        return None
    m_bi = _BIGINT_RE.match(t)
    if m_bi:
        return int(m_bi.group(1))
    m_di = _DEC_INT_RE.match(t)
    if m_di:
        return int(m_di.group(1))
    m_df = _DEC_FLOAT_RE.match(t)
    if m_df:
        core = t[:-1] if t[-1] in ("f", "h", "F", "H") else t
        try:
            val = float(core)
            return val if math.isfinite(val) else None
        except ValueError:
            return None
    return None


def check_engine_wgsl_checks(wgsl_text: str) -> CheckResult:
    """Section 9.1 & 7.4: each of the 9 exact check() calls appears exactly once (comments and whitespace ignored)."""
    norm_text = _norm_ws(_strip_wgsl_comments(wgsl_text))
    counts = {}
    bad = []
    for call in EXPECTED_ENGINE_CHECKS:
        nc = _norm_ws(call)
        c = norm_text.count(nc)
        counts[call] = c
        if c != 1:
            bad.append(f"{call} (count={c})")
    return CheckResult(
        test="15_static",
        name="engine.wgsl 9 check() calls",
        passed=len(bad) == 0,
        limit="each of 9 calls exactly once",
        measured=f"{9 - len(bad)}/9 exact" + (f"; bad: {', '.join(bad)}" if bad else ""),
        expected="9/9 count=1",
        details={"counts": counts},
    )


def _find_unsourced_literals(text: str, fname: str, allowed: set[int | float], *, is_python: bool = False) -> list[str]:
    stripped = _strip_py_comments(text) if is_python else _strip_wgsl_comments(text)
    found: list[str] = []
    for m in _NUM_LITERAL_RE.finditer(stripped):
        raw = m.group(0)
        val = _parse_numeric_token(raw)
        if val is None:
            found.append(f"{fname}:UNPARSEABLE:{raw}")
            continue
        if val not in allowed:
            found.append(f"{fname}:{raw}")
    return found


def check_engine_constants(engine_dir: Path) -> CheckResult:
    """Section 9.1: every numeric literal in engine/ (except 0,1,2 and page.ts UI) must match constants.csv or layout.json exactly."""
    constants_csv = engine_dir / "constants.csv"
    layout_json = engine_dir / "layout.json"
    if not constants_csv.exists() or not layout_json.exists():
        return CheckResult(
            test="constants",
            name="engine constants check",
            passed=False,
            limit="all literals sourced",
            measured="missing constants.csv or layout.json",
            expected="present and complete",
        )
    import json

    allowed: set[int | float] = {0, 1, 2}
    layout = json.loads(layout_json.read_text(encoding="utf-8"))
    for v in layout.values():
        allowed.add(v if isinstance(v, int) and not isinstance(v, bool) else float(v))
    with open(constants_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            val_s = (row.get("value") or "").strip()
            if not val_s:
                continue
            parsed = _parse_numeric_token(val_s)
            if parsed is not None:
                allowed.add(parsed)
    bad: list[str] = []
    for fname in ("functions.wgsl", "engine.wgsl", "engine.ts", "make_table.py"):
        p = engine_dir / fname
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        bad.extend(_find_unsourced_literals(text, fname, allowed, is_python=fname.endswith(".py")))

    # [Sabian] page.ts: list unsourced numbers in result file WITHOUT PASS or FAIL (checker judges in step 8)
    page_unsourced: list[str] = []
    page_ts = engine_dir / "page.ts"
    if page_ts.exists():
        page_unsourced = _find_unsourced_literals(page_ts.read_text(encoding="utf-8"), "page.ts", allowed, is_python=False)

    return CheckResult(
        test="constants",
        name="engine constants check",
        passed=len(bad) == 0,
        limit="only 0, 1, 2, layout.json, constants.csv (exact match)",
        measured=f"{len(bad)} unsourced" + (f" ({', '.join(bad[:10])})" if bad else ""),
        expected="0 unsourced",
        details={"page_ts_unsourced_numbers": page_unsourced},
    )


def spec_to_run_settings(spec: dict[str, Any]) -> RunSettings:
    st = spec["settings"]
    return RunSettings(
        seed=int(st["seed"]),
        photons=int(st["photons"]),
        start_energy=float(st["startEnergy"]),
        cutoff=float(st["cutoff"]),
        beam_size=float(st["beamSize"]),
        face=tuple(float(x) for x in st["face"]),
        direction=tuple(float(x) for x in st["direction"]),
        run_number=int(st["runNumber"]),
        photons_per_job=int(st["photonsPerJob"]),
        first_photon=int(st.get("firstPhoton", 0)),
        reverse_jobs=bool(st.get("reverseJobs", False)),
    )


def expected_jobs_for_spec(spec: dict[str, Any]) -> list[tuple[int, int, int]]:
    st = spec["settings"]
    photons = int(st["photons"])
    first0 = int(st.get("firstPhoton", 0))
    if spec.get("skip_run_wrapper"):
        return [(first0, photons, math.ceil(photons / 64))]
    j_size = max(1, int(st["photonsPerJob"]))
    wg = int(st.get("workgroupSize", 64))
    jobs: list[tuple[int, int, int]] = []
    pos = 0
    while pos < photons:
        sz = min(j_size, photons - pos)
        jobs.append((first0 + pos, sz, math.ceil(sz / wg)))
        pos += sz
    if st.get("reverseJobs"):
        jobs.reverse()
    return jobs


def verify_engine_run_meta(
    spec: dict[str, Any],
    data: dict[str, Any] | None,
    expected_shader_sha256: str,
    *,
    sanitize_values: bool = False,
) -> list[str]:
    """Section 9.1: verify presence, deviceLost, filler, shader hash, jobs/workgroups, and settings BEFORE dose."""
    sid = spec["id"]
    if data is None:
        return [f"{sid}: missing_run"]
    errs: list[str] = []
    if data.get("deviceLost"):
        errs.append(f"{sid}: device_lost")
    if data.get("fillerFound"):
        errs.append(f"{sid}: filler_deadbeef_left")
    if data.get("externalViolation"):
        errs.append(f"{sid}: external_request")

    # Shader hash check
    if spec.get("skip_run_wrapper"):
        got_sha = data.get("shader_sha256")
        if got_sha != expected_shader_sha256:
            errs.append(f"{sid}: shader_hash_mismatch" if sanitize_values else f"{sid}: shader hash mismatch ({got_sha} != {expected_shader_sha256})")
    else:
        sh_list = data.get("shaders")
        if not isinstance(sh_list, list) or len(sh_list) == 0:
            errs.append(f"{sid}: no_shader")
        elif any(h != expected_shader_sha256 for h in sh_list):
            errs.append(f"{sid}: shader_hash_mismatch" if sanitize_values else f"{sid}: shader hash mismatch ({sh_list} != {expected_shader_sha256})")

    # Jobs & workgroups check
    jobs = data.get("jobs")
    exp_jobs = expected_jobs_for_spec(spec)
    if not isinstance(jobs, list) or len(jobs) == 0:
        errs.append(f"{sid}: no_jobs")
    elif len(jobs) != len(exp_jobs):
        errs.append(f"{sid}: job_count_mismatch" if sanitize_values else f"{sid}: job count {len(jobs)} != {len(exp_jobs)}")
    else:
        for i, (g, (ef, ec, ew)) in enumerate(zip(jobs, exp_jobs)):
            if g.get("first_photon") != ef:
                errs.append(f"{sid}: job_order_mismatch" if sanitize_values else f"{sid}: job[{i}] first_photon mismatch got={g.get('first_photon')} exp={ef}")
                break
            if g.get("job_photons") != ec:
                errs.append(f"{sid}: job_photons_mismatch" if sanitize_values else f"{sid}: job[{i}] job_photons mismatch got={g.get('job_photons')} exp={ec}")
                break
            if g.get("workgroups") != ew:
                errs.append(f"{sid}: job_workgroups_mismatch" if sanitize_values else f"{sid}: job[{i}] workgroups mismatch got={g.get('workgroups')} exp={ew}")
                break

    # Settings match plan BEFORE inspecting any dose
    actual_settings = data.get("actual_settings")
    if not isinstance(actual_settings, dict):
        errs.append(f"{sid}: missing_actual_settings")
    else:
        exp_rs = spec_to_run_settings(spec)
        sr = check_settings_match_plan(actual_settings, exp_rs)
        if not sr.passed:
            if sanitize_values:
                fields = [part.split(":", 1)[0] for part in sr.measured.split("; ")]
                errs.append(f"{sid}: settings_mismatch({','.join(fields)})")
            else:
                errs.append(f"{sid}: settings mismatch ({sr.measured})")
    return errs


def check_settings_match_plan(actual: dict[str, Any], expected: RunSettings) -> CheckResult:
    """Section 9.1: verify run settings before inspecting any dose.

    Integer fields (photons, seed) must match exactly; float fields are compared
    as exact IEEE-754 float32 values (matching the GPU uniform buffer).
    """
    mismatches = []
    for name, a, e in (
        ("photons", actual.get("photons"), expected.photons),
        ("seed", actual.get("seed"), expected.seed),
    ):
        if isinstance(a, bool) or not isinstance(a, int) or a != e:
            mismatches.append(f"{name}:{a}!={e}")
    for name, a, e in (
        ("startEnergy", actual.get("startEnergy"), expected.start_energy),
        ("cutoff", actual.get("cutoff"), expected.cutoff),
        ("beamSize", actual.get("beamSize"), expected.beam_size),
    ):
        fa = _as_float(a)
        if not math.isfinite(fa) or float(np.float32(fa)) != float(np.float32(e)):
            mismatches.append(f"{name}:{a}!={e}")
    for key, exp_vec in (("face", expected.face), ("direction", expected.direction)):
        av = actual.get(key)
        if not isinstance(av, (list, tuple)) or len(av) != 3:
            mismatches.append(f"{key}:{av}!={exp_vec}")
        else:
            for a, e in zip(av, exp_vec):
                fa = _as_float(a)
                if not math.isfinite(fa) or float(np.float32(fa)) != float(np.float32(e)):
                    mismatches.append(f"{key}:{av}!={exp_vec}")
                    break
    return CheckResult(
        test="plan",
        name="settings match plan",
        passed=len(mismatches) == 0,
        limit="exact match",
        measured="; ".join(mismatches) if mismatches else "all match",
        expected="0 mismatches",
    )


def check_run_invariants(out: RunOutput, s: RunSettings, *, label: str = "14") -> CheckResult:
    """Section 9.2: exact invariants required in every engine run except 15 b)."""
    rs = s.rounded_f32()
    n = rs.photons
    errs: list[str] = []

    if not out.filler_ok:
        errs.append("0xDEADBEEF filler left in reading buffer")
    if out.errors.shape != (9,) or np.any(out.errors != 0):
        errs.append(f"error words nonzero: {out.errors.tolist()}")
    if out.finished != n:
        errs.append(f"finished {out.finished} != {n}")

    # Sum of photon numbers
    first = rs.first_photon
    exp_sum = n * first + (n * (n - 1)) // 2
    got_sum = int(out.counters[C_PHOTON_SUM])
    if got_sum != exp_sum:
        errs.append(f"photon_sum {got_sum} != {exp_sum}")

    if out.photoelectric + out.cutoff + out.left != n:
        errs.append(f"endings {out.photoelectric}+{out.cutoff}+{out.left} != {n}")
    fh_sum = int(np.sum(out.first_hits.astype(np.uint64)))
    if fh_sum + out.no_hit != n:
        errs.append(f"first_hits+no_hit {fh_sum}+{out.no_hit} != {n}")

    e_counts = int(counts_vec(np.array([rs.start_energy], dtype=np.float32), np.float32)[0])
    exp_e_sum = n * e_counts
    slices_sum = int(np.sum(out.counters[C_SLICE : C_SLICE + SLICES].astype(np.uint64)))
    left_e = int(out.counters[C_LEFT])
    if slices_sum + left_e != exp_e_sum:
        errs.append(f"energy {slices_sum}+{left_e} != {exp_e_sum}")

    # Picture column sums equal each slice
    pic = out.counters[C_PICTURE : C_PICTURE + SLICES * BINS].reshape(SLICES, BINS)
    col_sums = np.sum(pic, axis=1)
    bad_cols = np.nonzero(col_sums != out.counters[C_SLICE : C_SLICE + SLICES])[0]
    if bad_cols.size > 0:
        errs.append(f"picture slice mismatch at slices {bad_cols[:5].tolist()}")

    if out.seed != rs.seed:
        errs.append(f"seed {out.seed} != {rs.seed}")
    if out.run_number != rs.run_number:
        errs.append(f"run_number {out.run_number} != {rs.run_number}")
    if out.photons != n:
        errs.append(f"photons {out.photons} != {n}")

    return CheckResult(
        test=label,
        name="section 9.2 invariants",
        passed=len(errs) == 0,
        limit="all 6 rules exact",
        measured="OK" if not errs else "; ".join(errs),
        expected="0 failures",
    )


def check_test1_philox(
    official_got: list[tuple[int, int, int, int]],
    random_inputs: list[tuple[tuple[int, int, int, int], tuple[int, int]]],
    random_got: list[tuple[int, int, int, int]],
) -> CheckResult:
    off_bad = 0
    for (_, _, exp), got in zip(OFFICIAL_PHILOX_VECTORS, official_got):
        if tuple(got) != tuple(exp):
            off_bad += 1
    if len(official_got) != len(OFFICIAL_PHILOX_VECTORS):
        off_bad += abs(len(OFFICIAL_PHILOX_VECTORS) - len(official_got))

    c0 = np.array([r[0][0] for r in random_inputs], np.uint32)
    c1 = np.array([r[0][1] for r in random_inputs], np.uint32)
    c2 = np.array([r[0][2] for r in random_inputs], np.uint32)
    c3 = np.array([r[0][3] for r in random_inputs], np.uint32)
    k0 = np.array([r[1][0] for r in random_inputs], np.uint32)
    k1 = np.array([r[1][1] for r in random_inputs], np.uint32)
    e0, e1, e2, e3 = philox_vec(c0, c1, c2, c3, k0, k1)
    rand_bad = 0
    for i, got in enumerate(random_got):
        exp = (int(e0[i]), int(e1[i]), int(e2[i]), int(e3[i]))
        if tuple(got) != exp:
            rand_bad += 1
    if len(random_got) != len(random_inputs):
        rand_bad += abs(len(random_inputs) - len(random_got))
    ok = off_bad == 0 and rand_bad == 0
    return CheckResult(
        test="1",
        name="Philox",
        passed=ok,
        limit="0 mismatches (3 official + 4096 random)",
        measured=f"official_bad={off_bad}, random_bad={rand_bad}",
        expected="official_bad=0, random_bad=0",
    )


def check_test2_unit(u0: Any, umax: Any) -> CheckResult:
    exp0 = float(np.float32(2.0 ** -24))
    expmax = float(np.float32(1.0 - 2.0 ** -24))
    f0 = _as_float(u0)
    fm = _as_float(umax)
    if not (math.isfinite(f0) and math.isfinite(fm)):
        s0 = "NaN/Inf" if not math.isfinite(f0) else f"{f0:.9g}"
        sm = "NaN/Inf" if not math.isfinite(fm) else f"{fm:.9g}"
        return CheckResult(
            test="2",
            name="Decimal unit()",
            passed=False,
            limit="exact 2^-24 and 1 - 2^-24",
            measured=f"u(0)={s0}, u(max)={sm}",
            expected=f"u(0)={exp0:.9g}, u(max)={expmax:.9g}",
        )
    ok = (float(np.float32(f0)) == exp0) and (float(np.float32(fm)) == expmax)
    return CheckResult(
        test="2",
        name="Decimal unit()",
        passed=ok,
        limit="exact 2^-24 and 1 - 2^-24",
        measured=f"u(0)={f0:.9g}, u(max)={fm:.9g}",
        expected=f"u(0)={exp0:.9g}, u(max)={expmax:.9g}",
    )


def check_test3_summary(t3: dict[str, Any] | None) -> CheckResult:
    if not isinstance(t3, dict) or not isinstance(t3.get("worst"), dict) or not t3["worst"]:
        return CheckResult("3", "Math of the card", False, "device_test.ts limits", "missing t3", "pass=true")
    parts: list[str] = []
    all_finite = True
    for k, v in t3["worst"].items():
        fv = _as_float(v)
        if not math.isfinite(fv):
            all_finite = False
            parts.append(f"{k}=NaN/Inf")
        else:
            parts.append(f"{k}={fv:.3g}")
    passed = bool(t3.get("pass")) and all_finite
    return CheckResult("3", "Math of the card", passed, "device_test.ts limits", ", ".join(parts), "pass=true")


def check_test4_table(
    got_table: np.ndarray,
    exp_table: np.ndarray,
    mu_half_got: np.ndarray,
    mu_edges_got: np.ndarray,
) -> CheckResult:
    tab_bad = int(np.sum(np.asarray(got_table, np.float32).view(np.uint32) != np.asarray(exp_table, np.float32).view(np.uint32)))

    i_arr = np.arange(255, dtype=np.float64)
    e_half = 10.0 * (51.2 ** ((i_arr + 0.5) / 255.0))
    mc_exp, mp_exp = mu_vec(e_half, exp_table, mode="f64")
    half_got = np.asarray(mu_half_got, dtype=np.float64)
    if half_got.shape != (255, 2) or not np.all(np.isfinite(half_got)):
        return CheckResult("4", "Table", False, "exact; <=0.002% half; <=0.01% edges", "bad shape or NaN", "valid")
    rel_c = np.max(np.abs(half_got[:, 0] - mc_exp) / mc_exp)
    rel_p = np.max(np.abs(half_got[:, 1] - mp_exp) / mp_exp)
    max_half = float(max(rel_c, rel_p))

    e_edges = np.array([10.0, 512.0], dtype=np.float64)
    mc_e, mp_e = mu_vec(e_edges, exp_table, mode="f64")
    edges_got = np.asarray(mu_edges_got, dtype=np.float64)
    if edges_got.shape != (2, 2) or not np.all(np.isfinite(edges_got)):
        return CheckResult("4", "Table", False, "exact; <=0.002% half; <=0.01% edges", "bad edge shape or NaN", "valid")
    rel_e10 = float(max(abs(edges_got[0, 0] - mc_e[0]) / mc_e[0], abs(edges_got[0, 1] - mp_e[0]) / mp_e[0]))
    rel_e512 = float(max(abs(edges_got[1, 0] - mc_e[1]) / mc_e[1], abs(edges_got[1, 1] - mp_e[1]) / mp_e[1]))
    ok = tab_bad == 0 and max_half <= 0.00002 and rel_e10 <= 0.0001 and rel_e512 <= 0.0001
    return CheckResult(
        test="4",
        name="Table",
        passed=ok,
        limit="tab_bad=0; half<=0.002%; edges<=0.01%",
        measured=f"tab_bad={tab_bad}, half={max_half*100:.5f}%, e10={rel_e10*100:.5f}%, e512={rel_e512*100:.5f}%",
        expected="0, <=0.002%, <=0.01%, <=0.01%",
    )


def check_test5_add64(
    overflow_got: int,
    zero_got: int,
    three_x_got: int,
    one_counter_got: int,
    one_counter_exp: int,
    mod30_got: np.ndarray,
    mod30_exp: np.ndarray,
    jobs_got: int,
) -> CheckResult:
    errs = []
    if overflow_got != 0x1_0000_0000:
        errs.append(f"0xffffffff+1={overflow_got}")
    if zero_got != 0:
        errs.append(f"0+0={zero_got}")
    if three_x_got != 3 * 2_143_284_736:
        errs.append(f"3x={three_x_got}")
    if one_counter_got != one_counter_exp:
        errs.append(f"one={one_counter_got}!={one_counter_exp}")
    if not np.array_equal(np.asarray(mod30_got, np.uint64), np.asarray(mod30_exp, np.uint64)):
        errs.append("mod30 mismatch")
    if jobs_got != 4096:
        errs.append(f"jobs={jobs_got}")
    return CheckResult(
        test="5",
        name="Dose counter",
        passed=len(errs) == 0,
        limit="all 6 sub-checks exact",
        measured="all exact" if not errs else "; ".join(errs),
        expected="0 mismatches",
    )


def check_test6_summary(size: Any, bad: Any, filler_found: bool = False, expected_n: int = TEST6_COUNT_N) -> CheckResult:
    sz = _as_int_strict(size)
    bd = _as_int_strict(bad)
    if sz is None or bd is None:
        return CheckResult(
            test="6",
            name="Photon numbers",
            passed=False,
            limit=f"every counter 0..{expected_n - 1} == 1",
            measured="NaN/Inf",
            expected=f"size={expected_n}, bad=0",
        )
    ok = (sz == expected_n) and (bd == 0) and (not filler_found)
    extra = "; filler left" if filler_found else ""
    return CheckResult(
        test="6",
        name="Photon numbers",
        passed=ok,
        limit=f"every counter 0..{expected_n - 1} == 1",
        measured=f"size={sz}, bad={bd}{extra}",
        expected=f"size={expected_n}, bad=0",
    )


def check_test6_photon_numbers(counts: np.ndarray, expected_n: int = TEST6_COUNT_N) -> CheckResult:
    arr = np.asarray(counts, dtype=np.uint32)
    bad = int(np.sum(arr != 1)) if arr.size == expected_n else -1
    return check_test6_summary(int(arr.size), bad, False, expected_n)


def check_test7_summary(outside: Any, chi2: Any, filler_found: bool = False) -> CheckResult:
    out_n = _as_int_strict(outside)
    chi_f = _as_float(chi2)
    if out_n is None or not math.isfinite(chi_f):
        return CheckResult("7", "Start square", False, f"outside=0; chi2<{TEST7_CHI2_LIMIT}", "NaN/Inf", "finite")
    ok = (out_n == 0) and (chi_f < TEST7_CHI2_LIMIT) and (not filler_found)
    extra = "; filler left" if filler_found else ""
    return CheckResult(
        test="7",
        name="Start square",
        passed=ok,
        limit=f"outside=0; chi2<{TEST7_CHI2_LIMIT}",
        measured=f"outside={out_n}, chi2={chi_f:.2f}{extra}",
        expected=f"outside=0, chi2<{TEST7_CHI2_LIMIT}",
    )


def check_test7_start_square(x: np.ndarray, y: np.ndarray) -> CheckResult:
    xf = np.asarray(x, dtype=np.float64)
    yf = np.asarray(y, dtype=np.float64)
    if not (np.all(np.isfinite(xf)) and np.all(np.isfinite(yf))):
        return CheckResult("7", "Start square", False, f"outside=0; chi2<{TEST7_CHI2_LIMIT}", "NaN/Inf", "finite")
    outside = int(np.sum((np.abs(xf) > TEST7_HALF_CM) | (np.abs(yf) > TEST7_HALF_CM)))
    hist, _, _ = np.histogram2d(xf, yf, bins=10, range=[[-TEST7_HALF_CM, TEST7_HALF_CM], [-TEST7_HALF_CM, TEST7_HALF_CM]])
    exp = xf.size / 100.0
    chi2 = float(np.sum((hist - exp) ** 2 / exp))
    return check_test7_summary(outside, chi2, False)


def check_test8_record(
    got: RunOutput,
    ref64: RunOutput,
    ref_dbg: dict[str, np.ndarray],
    label: str = "8",
) -> CheckResult:
    """Section 9.3 Test 8 record comparison against 64-bit Python."""
    errs = []
    # Counter checks (exact!)
    sum_w14 = int(np.sum(got.record[:, 14].astype(np.uint64)))
    if sum_w14 != got.compton + got.photoelectric:
        errs.append(f"sum(w14)={sum_w14} != compton+pe={got.compton + got.photoelectric}")
    w15_left = int(np.sum(got.record[:, 15] == 30))
    if w15_left != got.left:
        errs.append(f"count(w15==30)={w15_left} != left={got.left}")

    gr = got.record
    rr = ref64.record
    g_start = gr[:, 1:4].view(np.float32).astype(np.float64)
    r_start = rr[:, 1:4].view(np.float32).astype(np.float64)
    max_start = float(np.max(np.abs(g_start - r_start)))
    if not math.isfinite(max_start) or max_start > 0.00001:
        errs.append(f"start={max_start:.6g}>0.00001")

    g_path = gr[:, 4].view(np.float32).astype(np.float64)
    r_path = rr[:, 4].view(np.float32).astype(np.float64)
    path_tol = 0.0001 * np.abs(r_path) + 0.00001
    path_ratio = float(np.max(np.abs(g_path - r_path) / path_tol))
    if not math.isfinite(path_ratio) or path_ratio > 1.0:
        errs.append(f"path_ratio={path_ratio:.4f}>1")

    g_place = gr[:, 5:8].view(np.float32).astype(np.float64)
    r_place = rr[:, 5:8].view(np.float32).astype(np.float64)
    place_tol = (0.0001 * np.abs(r_path) + 0.00001)[:, None]
    place_ratio = float(np.max(np.abs(g_place - r_place) / place_tol))
    if not math.isfinite(place_ratio) or place_ratio > 1.0:
        errs.append(f"place_ratio={place_ratio:.4f}>1")

    # Exclusions from section 9.3 Test 8
    dist_z = np.minimum(np.abs(r_place[:, 2] - np.floor(r_place[:, 2])), np.abs(np.ceil(r_place[:, 2]) - r_place[:, 2]))
    dist_x = np.minimum(np.abs(r_place[:, 0] - np.floor(r_place[:, 0])), np.abs(np.ceil(r_place[:, 0]) - r_place[:, 0]))
    dist_y = np.minimum(np.abs(r_place[:, 1] - np.floor(r_place[:, 1])), np.abs(np.ceil(r_place[:, 1]) - r_place[:, 1]))
    dist_border = np.minimum(np.minimum(dist_z, dist_x), dist_y)
    near_border = dist_border < path_tol

    type_near = np.abs(ref_dbg["u_type"] - ref_dbg["p_type"]) < 0.00001
    acc_near = ref_dbg["min_margin"] < 0.00001

    chk_slice = ~near_border
    slice_bad = int(np.sum(gr[chk_slice, 8] != rr[chk_slice, 8]))
    if slice_bad > 0:
        errs.append(f"slice_bad={slice_bad}")

    chk_type = chk_slice & (~type_near)
    type_bad = int(np.sum(gr[chk_type, 9] != rr[chk_type, 9]))
    if type_bad > 0:
        errs.append(f"type_bad={type_bad}")

    chk_cos = chk_type & (rr[:, 9] == 1) & (~acc_near)
    g_cos = gr[chk_cos, 10].view(np.float32).astype(np.float64)
    r_cos = rr[chk_cos, 10].view(np.float32).astype(np.float64)
    max_cos = float(np.max(np.abs(g_cos - r_cos))) if g_cos.size else 0.0
    if not math.isfinite(max_cos) or max_cos > 0.00001:
        errs.append(f"cos={max_cos:.6g}>0.00001")

    g_dir = gr[chk_cos, 11:14].view(np.float32).astype(np.float64)
    r_dir = rr[chk_cos, 11:14].view(np.float32).astype(np.float64)
    max_dir = float(np.max(np.abs(g_dir - r_dir))) if g_dir.size else 0.0
    if not math.isfinite(max_dir) or max_dir > 0.001:
        errs.append(f"dir={max_dir:.6g}>0.001")

    life_diff = int(np.sum((gr[:, 14] != rr[:, 14]) | (gr[:, 15] != rr[:, 15])))
    if life_diff > 20:
        errs.append(f"life_diff={life_diff}>20")

    return CheckResult(
        test=label,
        name="Photon by photon",
        passed=len(errs) == 0,
        limit="start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters",
        measured=(
            f"life_diff={life_diff}, start={max_start:.2e}, path_r={path_ratio:.3f}, "
            f"place_r={place_ratio:.3f}, cos={max_cos:.2e}, dir={max_dir:.2e}, "
            f"slice_bad={slice_bad}, type_bad={type_bad}"
            + (f" | {'; '.join(errs)}" if errs else "")
        ),
        expected="all within limits",
    )


def check_test9_no_hit(out: RunOutput, ref64: RunOutput) -> CheckResult:
    if out.photons <= 0:
        return CheckResult("9", "Photons without a hit", False, f"chi2<{TEST9_CHI2_LIMIT}; share_rel<={TEST9_NO_HIT_REL_LIMIT*100:.2f}%; bin_diff<={TEST9_BIN_PHOTON_LIMIT}", f"photons={out.photons}", "photons>0 and all within limits")
    obs = np.concatenate([out.first_hits.astype(np.float64), np.array([float(out.no_hit)])])
    ref = np.concatenate([ref64.first_hits.astype(np.float64), np.array([float(ref64.no_hit)])])
    n = float(out.photons)
    z = np.arange(30, dtype=np.float64)
    probs = np.empty(31, dtype=np.float64)
    probs[:30] = np.exp(-TEST9_MU_EXP * z) - np.exp(-TEST9_MU_EXP * (z + 1.0))
    probs[30] = np.exp(-TEST9_MU_EXP * 30.0)
    exp = n * probs
    chi2 = float(np.sum((obs - exp) ** 2 / exp))
    share = float(out.no_hit) / n
    share_rel = abs(share - TEST9_NO_HIT_SHARE) / TEST9_NO_HIT_SHARE
    max_bin_diff = int(np.max(np.abs(obs - ref)))
    ok = (
        math.isfinite(chi2)
        and chi2 < TEST9_CHI2_LIMIT
        and share_rel <= TEST9_NO_HIT_REL_LIMIT
        and max_bin_diff <= TEST9_BIN_PHOTON_LIMIT
    )
    return CheckResult(
        test="9",
        name="Photons without a hit",
        passed=ok,
        limit=f"chi2<{TEST9_CHI2_LIMIT}; share_rel<={TEST9_NO_HIT_REL_LIMIT*100:.2f}%; bin_diff<={TEST9_BIN_PHOTON_LIMIT}",
        measured=f"chi2={chi2:.2f}, share={share:.6f} ({share_rel*100:.3f}%), max_bin_diff={max_bin_diff}",
        expected="all within limits",
    )


def _kn_cdf_edges(energy: float, n_bins: int = 50) -> np.ndarray:
    """50 equiprobable cosine bin edges for Klein-Nishina at given energy."""
    k = energy / 510.99891
    grid = np.linspace(-1.0, 1.0, 20001)
    q = 1.0 / (1.0 + k * (1.0 - grid))
    pdf = q * q * (q + 1.0 / q - 1.0 + grid * grid)
    cdf = np.cumsum(pdf) - pdf[0]
    cdf /= cdf[-1]
    edges = np.interp(np.linspace(0.0, 1.0, n_bins + 1), cdf, grid)
    edges[0] = -1.0
    edges[-1] = 1.0
    return edges


def check_test10_summary(energy_stats: list[dict[str, Any]]) -> CheckResult:
    if not energy_stats:
        return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "empty energyStats", "4 energies")
    worst_chi2 = 0.0
    worst_e_rel = 0.0
    bad_ok = 0
    for item in energy_stats:
        if not isinstance(item, dict):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "invalid energyStats item", "finite")
        chi2 = _as_float(item.get("chi2"))
        erel = _as_float(item.get("maxERel"))
        bok = _as_int_strict(item.get("badOk"))
        if bok is None or not (math.isfinite(chi2) and math.isfinite(erel)):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "NaN/Inf", "finite")
        worst_chi2 = max(worst_chi2, chi2)
        worst_e_rel = max(worst_e_rel, erel)
        bad_ok += bok
    passed = bad_ok == 0 and worst_chi2 < TEST10_CHI2_LIMIT and worst_e_rel <= TEST10_ENERGY_REL_LIMIT
    return CheckResult(
        test="10",
        name="Scatter angle",
        passed=passed,
        limit=f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0",
        measured=f"chi2={worst_chi2:.2f}, e_rel={worst_e_rel*100:.6f}%, bad_ok={bad_ok}",
        expected="all within limits",
    )


def check_test10_scatter(
    energies: list[float],
    cos_list: list[np.ndarray],
    e_new_list: list[np.ndarray],
    ok_list: list[np.ndarray],
) -> CheckResult:
    energy_stats: list[dict[str, Any]] = []
    for E, c, en, ok in zip(energies, cos_list, e_new_list, ok_list):
        cf = np.asarray(c, dtype=np.float64)
        ef = np.asarray(en, dtype=np.float64)
        okf = np.asarray(ok, dtype=bool)
        bad_ok = int(np.sum(~okf))
        if not (np.all(np.isfinite(cf)) and np.all(np.isfinite(ef))):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "NaN/Inf", "finite")
        edges = _kn_cdf_edges(E, 50)
        hist, _ = np.histogram(cf, bins=edges)
        exp = cf.size / 50.0
        chi2 = float(np.sum((hist - exp) ** 2 / exp))
        e_exp = E / (1.0 + (E / 510.99891) * (1.0 - cf))
        rel = float(np.max(np.abs(ef - e_exp) / e_exp))
        energy_stats.append({"E": E, "chi2": chi2, "maxERel": rel, "badOk": bad_ok})
    return check_test10_summary(energy_stats)


def check_test11a_summary(worst_dot: Any, worst_comp: Any, worst_chi2: Any) -> CheckResult:
    wd = _as_float(worst_dot)
    wc = _as_float(worst_comp)
    wchi = _as_float(worst_chi2)
    if not (math.isfinite(wd) and math.isfinite(wc) and math.isfinite(wchi)):
        return CheckResult("11a", "Direction (small)", False, f"dot<={TEST11_DOT_LIMIT}; comp<={TEST11_COMP_LIMIT}; chi2<{TEST11_PHI_CHI2_LIMIT}", "NaN/Inf", "finite")
    ok = wd <= TEST11_DOT_LIMIT and wc <= TEST11_COMP_LIMIT and wchi < TEST11_PHI_CHI2_LIMIT
    return CheckResult(
        test="11a",
        name="Direction (small)",
        passed=ok,
        limit=f"dot<={TEST11_DOT_LIMIT}; comp<={TEST11_COMP_LIMIT}; chi2<{TEST11_PHI_CHI2_LIMIT}",
        measured=f"dot={wd:.6f}, comp={wc:.6f}, chi2={wchi:.2f}",
        expected="all within limits",
    )


def check_test11a_turn(
    d_list: list[Any],
    cos_list: list[np.ndarray],
    phi_list: list[np.ndarray],
    got_list: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
) -> CheckResult:
    worst_dot = 0.0
    worst_comp = 0.0
    worst_chi2 = 0.0
    for d_item, cos_a, phi_a, (gx, gy, gz) in zip(d_list, cos_list, phi_list, got_list):
        c64 = np.asarray(cos_a, np.float64)
        p64 = np.asarray(phi_a, np.float64)
        n = c64.size
        if isinstance(d_item, tuple) and len(d_item) == 3 and np.isscalar(d_item[0]):
            dx, dy, dz = d_item
            dxa = np.full(n, np.float32(dx), np.float64)
            dya = np.full(n, np.float32(dy), np.float64)
            dza = np.full(n, np.float32(dz), np.float64)
            is_const = True
        else:
            dxa = np.asarray(d_item[0], np.float32).astype(np.float64)
            dya = np.asarray(d_item[1], np.float32).astype(np.float64)
            dza = np.asarray(d_item[2], np.float32).astype(np.float64)
            is_const = False
        ex, ey, ez, _ = turn_vec(dxa, dya, dza, c64, p64, mode="f64")
        gxf, gyf, gzf = np.asarray(gx, np.float64), np.asarray(gy, np.float64), np.asarray(gz, np.float64)
        if not (np.all(np.isfinite(gxf)) and np.all(np.isfinite(gyf)) and np.all(np.isfinite(gzf))):
            return CheckResult("11a", "Direction (small)", False, f"dot<={TEST11_DOT_LIMIT}; comp<={TEST11_COMP_LIMIT}; chi2<{TEST11_PHI_CHI2_LIMIT}", "NaN/Inf", "finite")
        dot = dxa * gxf + dya * gyf + dza * gzf
        worst_dot = max(worst_dot, float(np.max(np.abs(dot - c64))))
        worst_comp = max(
            worst_comp,
            float(np.max(np.abs(gxf - ex))),
            float(np.max(np.abs(gyf - ey))),
            float(np.max(np.abs(gzf - ez))),
        )
        # Reconstruct azimuth angle around old direction using Duff basis
        mid = np.abs(c64) < 0.999999
        if is_const and np.sum(mid) >= 10000:
            dx, dy, dz = float(dxa[0]), float(dya[0]), float(dza[0])
            g = 1.0 if dz >= 0.0 else -1.0
            a = -1.0 / (g + dz)
            b = dx * dy * a
            t1 = (1.0 + g * dx * dx * a, g * b, -g * dx)
            t2 = (b, g + dy * dy * a, -dy)
            p1 = gxf[mid] * t1[0] + gyf[mid] * t1[1] + gzf[mid] * t1[2]
            p2 = gxf[mid] * t2[0] + gyf[mid] * t2[1] + gzf[mid] * t2[2]
            ang = np.arctan2(p2, p1)
            hist, _ = np.histogram(ang, bins=36, range=[-math.pi, math.pi])
            exp = ang.size / 36.0
            chi2 = float(np.sum((hist - exp) ** 2 / exp))
            worst_chi2 = max(worst_chi2, chi2)
    return check_test11a_summary(worst_dot, worst_comp, worst_chi2)


def check_test11b_engine(out: RunOutput, direction: tuple[float, float, float]) -> CheckResult:
    dx, dy, dz = direction
    m = out.record[:, 9] == 1
    if not np.any(m):
        return CheckResult("11b", "Direction (engine)", False, f"dot<={TEST11_DOT_LIMIT}", "no scattered photons", "scattered>0")
    c = out.record[m, 10].view(np.float32).astype(np.float64)
    nx = out.record[m, 11].view(np.float32).astype(np.float64)
    ny = out.record[m, 12].view(np.float32).astype(np.float64)
    nz = out.record[m, 13].view(np.float32).astype(np.float64)
    dot = dx * nx + dy * ny + dz * nz
    err = float(np.max(np.abs(dot - c)))
    ok = math.isfinite(err) and err <= TEST11_DOT_LIMIT
    return CheckResult(
        test="11b",
        name="Direction (engine)",
        passed=ok,
        limit=f"dot<={TEST11_DOT_LIMIT}",
        measured=f"max_err={err:.6f} ({int(np.sum(m))} photons)",
        expected=f"<={TEST11_DOT_LIMIT}",
    )


def check_test12_hits(out: RunOutput) -> CheckResult:
    if out.photons <= 0:
        return CheckResult("12", "Hit counts", False, "compton<=0.12%; pe<=0.4%; left<=0.11%", f"photons={out.photons}", f"{TEST12_COMPTON_EXP}, {TEST12_PE_EXP}, {TEST12_LEFT_KEV_EXP}")
    n = float(out.photons)
    c_pp = float(out.compton) / n
    p_pp = float(out.photoelectric) / n
    l_kev = float(out.counters[C_LEFT]) / (COUNTS_PER_KEV * n)
    c_rel = abs(c_pp - TEST12_COMPTON_EXP) / TEST12_COMPTON_EXP
    p_rel = abs(p_pp - TEST12_PE_EXP) / TEST12_PE_EXP
    l_rel = abs(l_kev - TEST12_LEFT_KEV_EXP) / TEST12_LEFT_KEV_EXP
    ok = (
        c_rel <= TEST12_COMPTON_REL_LIMIT
        and p_rel <= TEST12_PE_REL_LIMIT
        and l_rel <= TEST12_LEFT_REL_LIMIT
    )
    return CheckResult(
        test="12",
        name="Hit counts",
        passed=ok,
        limit="compton<=0.12%; pe<=0.4%; left<=0.11%",
        measured=f"compton={c_pp:.5f} ({c_rel*100:.3f}%), pe={p_pp:.5f} ({p_rel*100:.3f}%), left={l_kev:.3f} ({l_rel*100:.3f}%)",
        expected=f"{TEST12_COMPTON_EXP}, {TEST12_PE_EXP}, {TEST12_LEFT_KEV_EXP}",
    )


def check_test13_cutoff(out: RunOutput) -> CheckResult:
    if out.photons <= 0:
        return CheckResult("13", "Cutoff", False, "within 0.8% of 0.306993", f"photons={out.photons}", f"{TEST13_CUTOFF_SHARE_EXP} +-0.8%")
    share = float(out.cutoff) / float(out.photons)
    rel = abs(share - TEST13_CUTOFF_SHARE_EXP) / TEST13_CUTOFF_SHARE_EXP
    ok = math.isfinite(rel) and rel <= TEST13_CUTOFF_REL_LIMIT
    return CheckResult(
        test="13",
        name="Cutoff",
        passed=ok,
        limit="within 0.8% of 0.306993",
        measured=f"share={share:.6f} ({rel*100:.3f}%)",
        expected=f"{TEST13_CUTOFF_SHARE_EXP} +-0.8%",
    )


def check_test15a_errors(got_counts: np.ndarray, exp_counts: np.ndarray) -> CheckResult:
    g = np.asarray(got_counts, dtype=np.uint32)
    e = np.asarray(exp_counts, dtype=np.uint32)
    ok = g.shape == (9,) and e.shape == (9,) and np.array_equal(g, e)
    return CheckResult(
        test="15a",
        name="Error counters (small)",
        passed=ok,
        limit="all 9 words exact",
        measured=f"got={g.tolist()}",
        expected=f"exp={e.tolist()}",
    )


def check_test15b_engine(out_e5: RunOutput, out_t5: RunOutput, out_d12: RunOutput) -> CheckResult:
    errs = []
    if int(out_e5.errors[0]) != 1000 or out_e5.finished != 0 or int(np.sum(out_e5.counters[C_SLICE : C_LEFT])) != 0:
        errs.append(f"E=5: w2260={out_e5.errors[0]} fin={out_e5.finished} dose={int(np.sum(out_e5.counters[C_SLICE : C_LEFT]))}")
    if int(out_t5.errors[1]) != 1000 or out_t5.finished != 0 or int(np.sum(out_t5.counters[C_SLICE : C_LEFT])) != 0:
        errs.append(f"T=5: w2261={out_t5.errors[1]} fin={out_t5.finished} dose={int(np.sum(out_t5.counters[C_SLICE : C_LEFT]))}")
    w2266 = int(out_d12.errors[6])
    if not (700 <= w2266 <= 950) or (out_d12.finished + w2266 != 1000):
        errs.append(f"dir=1.2: w2266={w2266} fin={out_d12.finished}")
    return CheckResult(
        test="15b",
        name="Error counters (engine)",
        passed=len(errs) == 0,
        limit="E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000",
        measured="OK" if not errs else "; ".join(errs),
        expected="all 3 pass",
    )


def check_test15c_high_photon(out: RunOutput, ref64: RunOutput) -> CheckResult:
    g = out.counters[C_SLICE : C_SLICE + SLICES].astype(np.float64)
    r = ref64.counters[C_SLICE : C_SLICE + SLICES].astype(np.float64)
    rel = float(np.sum(np.abs(g - r)) / np.sum(r))
    ok = math.isfinite(rel) and rel <= TEST15C_SLICE_L1_LIMIT
    return CheckResult(
        test="15c",
        name="High photon numbers",
        passed=ok,
        limit="L1/sum <= 0.5%",
        measured=f"{rel*100:.4f}%",
        expected="<= 0.5%",
    )


def check_test16a_axes(out: RunOutput) -> CheckResult:
    errs = []
    rx = out.record[:, 1].view(np.float32)
    ry = out.record[:, 2].view(np.float32)
    if not (np.all(np.isfinite(rx)) and np.all(np.isfinite(ry))):
        errs.append("start contains NaN or Inf")
    elif np.any((rx < -3.0) | (rx > 7.0)) or np.any((ry < -6.0) | (ry > 4.0)):
        errs.append(f"start out of range x=[{rx.min():.2f},{rx.max():.2f}] y=[{ry.min():.2f},{ry.max():.2f}]")
    if np.all(np.isfinite(rx)) and np.all(np.isfinite(ry)) and not (float(np.max(rx)) > 5.0 and float(np.min(ry)) < -5.0):
        errs.append(f"start missing tails max_x={rx.max():.2f} min_y={ry.min():.2f}")

    # First hits in record (where hit occurred)
    hit_m = out.record[:, 8] < 30
    hx = out.record[hit_m, 5].view(np.float32)
    hy = out.record[hit_m, 6].view(np.float32)
    # Note: scattered first hits can spread outside the beam; check range per 9.3 16a literally
    if not (np.all(np.isfinite(hx)) and np.all(np.isfinite(hy))):
        errs.append("first hit contains NaN or Inf")
    elif np.any((hx < -3.0) | (hx > 7.0)) or np.any((hy < -6.0) | (hy > 4.0)):
        errs.append(f"first hit out of range x=[{hx.min():.2f},{hx.max():.2f}] y=[{hy.min():.2f},{hy.max():.2f}]")

    centers = np.arange(BINS, dtype=np.float64) - 14.5
    for p_idx, z_cm in enumerate((5, 15, 25)):
        px = out.counters[C_PROFILE + BINS * (2 * p_idx) : C_PROFILE + BINS * (2 * p_idx + 1)].astype(np.float64)
        py = out.counters[C_PROFILE + BINS * (2 * p_idx + 1) : C_PROFILE + BINS * (2 * p_idx + 2)].astype(np.float64)
        mx = float(np.sum(px * centers) / np.sum(px)) if np.sum(px) > 0 else float("nan")
        my = float(np.sum(py * centers) / np.sum(py)) if np.sum(py) > 0 else float("nan")
        if not (1.0 <= mx <= 2.6):
            errs.append(f"z={z_cm} mean_x={mx:.3f} not in [1,2.6]")
        if not (-1.6 <= my <= -0.3):
            errs.append(f"z={z_cm} mean_y={my:.3f} not in [-1.6,-0.3]")
    return CheckResult(
        test="16a",
        name="Axes (200k shifted)",
        passed=len(errs) == 0,
        limit="starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]",
        measured="OK" if not errs else "; ".join(errs),
        expected="all pass",
    )


def check_test16b_point(out: RunOutput) -> CheckResult:
    errs = []
    if out.photoelectric + out.cutoff != int(np.sum(out.first_hits.astype(np.uint64))):
        errs.append("pe+cutoff != sum(first_hits)")
    if out.left != out.no_hit:
        errs.append(f"left={out.left} != no_hit={out.no_hit}")
    sl_exp = out.first_hits.astype(np.uint64) * np.uint64(125_829_120)
    if not np.array_equal(out.counters[C_SLICE : C_SLICE + SLICES], sl_exp):
        errs.append("slice != first_hits * 125829120")
    for p_idx, s_idx in enumerate((5, 15, 25)):
        sl_v = int(out.counters[C_SLICE + s_idx])
        px = out.counters[C_PROFILE + BINS * (2 * p_idx) : C_PROFILE + BINS * (2 * p_idx + 1)]
        py = out.counters[C_PROFILE + BINS * (2 * p_idx + 1) : C_PROFILE + BINS * (2 * p_idx + 2)]
        if int(np.sum(px)) != sl_v or int(np.sum(py)) != sl_v:
            errs.append(f"profile sum mismatch at slice {s_idx}")
        px_bad = int(np.count_nonzero(np.delete(px, 16)))
        py_bad = int(np.count_nonzero(np.delete(py, 13)))
        if px_bad != 0 or py_bad != 0:
            errs.append(f"profile wrong bin at slice {s_idx} (px_other={px_bad}, py_other={py_bad})")
    pic = out.counters[C_PICTURE : C_PICTURE + SLICES * BINS].reshape(SLICES, BINS)
    pic_bad = int(np.count_nonzero(np.delete(pic, 16, axis=1)))
    if pic_bad != 0:
        errs.append(f"picture not all in x bin 16 (other_bins={pic_bad})")
    return CheckResult(
        test="16b",
        name="Axes (30 keV point 1.9, -1.9)",
        passed=len(errs) == 0,
        limit="exact sums, x bin 16, y bin 13",
        measured="OK" if not errs else "; ".join(errs),
        expected="all exact",
    )


def check_test16c_point(out: RunOutput) -> CheckResult:
    errs = []
    if int(np.sum(out.counters[C_PROFILE : C_PICTURE])) != 0:
        errs.append("side profiles not all 0")
    pic = out.counters[C_PICTURE : C_PICTURE + SLICES * BINS].reshape(SLICES, BINS)
    if not np.array_equal(pic[:, 17], out.counters[C_SLICE : C_SLICE + SLICES]):
        errs.append("picture not all in x bin 17")
    return CheckResult(
        test="16c",
        name="Axes (30 keV point 2.1, -2.1)",
        passed=len(errs) == 0,
        limit="profiles=0; picture in x bin 17",
        measured="OK" if not errs else "; ".join(errs),
        expected="all exact",
    )


def check_test16d_vs_f64(out: RunOutput, ref64: RunOutput) -> CheckResult:
    def l1_rel(a: np.ndarray, b: np.ndarray) -> float:
        af = a.astype(np.float64)
        bf = b.astype(np.float64)
        return float(np.sum(np.abs(af - bf)) / np.sum(bf))

    sl = l1_rel(out.counters[C_SLICE : C_SLICE + SLICES], ref64.counters[C_SLICE : C_SLICE + SLICES])
    pr = l1_rel(out.counters[C_PROFILE : C_PICTURE], ref64.counters[C_PROFILE : C_PICTURE])
    pi = l1_rel(out.counters[C_PICTURE : C_LEFT], ref64.counters[C_PICTURE : C_LEFT])
    ok = (
        math.isfinite(sl) and sl <= TEST16D_SLICE_L1_LIMIT
        and math.isfinite(pr) and pr <= TEST16D_PROFILE_L1_LIMIT
        and math.isfinite(pi) and pi <= TEST16D_PICTURE_L1_LIMIT
    )
    return CheckResult(
        test="16d",
        name="Axes (vs 64-bit Python)",
        passed=ok,
        limit="slices<=0.1%; profiles<=0.5%; picture<=0.5%",
        measured=f"slices={sl*100:.4f}%, profiles={pr*100:.4f}%, picture={pi*100:.4f}%",
        expected="<=0.1%, <=0.5%, <=0.5%",
    )


def check_test17_same_bits(baseline: RunOutput, others: list[tuple[str, RunOutput]], label: str = "17s") -> CheckResult:
    errs = []
    bw = baseline.to_result_words()
    bw_cmp = bw.copy()
    bw_cmp[2270] = 0  # run_number may differ
    for name, o in others:
        ow = o.to_result_words()
        ow_cmp = ow.copy()
        ow_cmp[2270] = 0
        if not np.array_equal(bw_cmp, ow_cmp):
            diff_idx = np.nonzero(bw_cmp != ow_cmp)[0]
            errs.append(f"{name}: {diff_idx.size} result words differ (first={int(diff_idx[0])})")
        if not np.array_equal(baseline.record, o.record):
            errs.append(f"{name}: record differs")
    return CheckResult(
        test=label,
        name="Same bits",
        passed=len(errs) == 0,
        limit="all counters and record identical (except run_number)",
        measured="all identical" if not errs else "; ".join(errs),
        expected="0 differences",
    )


def _ray_box_exit(
    face: tuple[float, float, float],
    direction: tuple[float, float, float],
) -> tuple[float, list[tuple[int, float, float]]]:
    """Return (total_dist_in_box, list of (slice_k, t_enter, t_exit)) inside [0,30]x[-15,15]x[-15,15]."""
    fx, fy, fz = face
    dx, dy, dz = direction
    ts = [0.0]
    def _add_t(val: float) -> None:
        if 0.0 < val:
            ts.append(val)
    if dx != 0.0:
        for xb in (-15.0, 15.0):
            _add_t((xb - fx) / dx)
    if dy != 0.0:
        for yb in (-15.0, 15.0):
            _add_t((yb - fy) / dy)
    if dz != 0.0:
        for zb in range(0, 31):
            _add_t((zb - fz) / dz)
    # Exit distance is smallest positive hit to outer box walls
    t_exit = float("inf")
    for wall, orig, d in (
        ((-15.0, 15.0), fx, dx),
        ((-15.0, 15.0), fy, dy),
        ((0.0, 30.0), fz, dz),
    ):
        if d > 0:
            t_exit = min(t_exit, (wall[1] - orig) / d)
        elif d < 0:
            t_exit = min(t_exit, (wall[0] - orig) / d)
    ts = sorted({t for t in ts if t <= t_exit + 1e-12})
    if not ts or ts[-1] < t_exit - 1e-12:
        ts.append(t_exit)
    segs: list[tuple[int, float, float]] = []
    for t0, t1 in zip(ts[:-1], ts[1:]):
        if t1 - t0 <= 1e-12:
            continue
        tm = 0.5 * (t0 + t1)
        zm = fz + tm * dz
        k = int(math.floor(zm))
        if 0 <= k < 30:
            segs.append((k, t0, t1))
    return t_exit, segs


def check_test18_random_beam(out: RunOutput, s: RunSettings, table: np.ndarray) -> CheckResult:
    """Section 9.3 Test 18: random beam chi-square with bins merged to >=20 expected hits."""
    rs = s.rounded_f32()
    mc, mp = mu_vec(np.array([rs.start_energy], dtype=np.float64), table, mode="f64")
    mt = float(mc[0] + mp[0])
    t_exit, segs = _ray_box_exit(rs.face, rs.direction)
    n = float(rs.photons)

    # Expected hits per slice in traversal order
    exp_by_slice = np.zeros(30, dtype=np.float64)
    order: list[int] = []
    seen = set()
    for k, t0, t1 in segs:
        if k not in seen:
            order.append(k)
            seen.add(k)
        exp_by_slice[k] += n * (math.exp(-mt * t0) - math.exp(-mt * t1))

    # Unreachable slices must be 0
    unreachable = [k for k in range(30) if k not in seen]
    bad_unreach = sum(int(out.first_hits[k]) for k in unreachable)
    if bad_unreach != 0:
        return CheckResult(
            test="18",
            name="Random beam",
            passed=False,
            limit="unreachable=0; chi2 p>=1e-6",
            measured=f"unreachable_hits={bad_unreach}",
            expected="unreachable_hits=0",
        )

    # Merge along beam order until every bin has >=20 expected hits
    bins_obs: list[float] = []
    bins_exp: list[float] = []
    cur_o, cur_e = 0.0, 0.0
    for k in order:
        cur_o += float(out.first_hits[k])
        cur_e += float(exp_by_slice[k])
        if cur_e >= 20.0:
            bins_obs.append(cur_o)
            bins_exp.append(cur_e)
            cur_o, cur_e = 0.0, 0.0
    if cur_e > 0.0:
        if bins_exp:
            bins_obs[-1] += cur_o
            bins_exp[-1] += cur_e
        else:
            bins_obs.append(cur_o)
            bins_exp.append(cur_e)

    # No-hit is its own bin
    bins_obs.append(float(out.no_hit))
    bins_exp.append(n * math.exp(-mt * t_exit))

    obs_a = np.asarray(bins_obs, dtype=np.float64)
    exp_a = np.asarray(bins_exp, dtype=np.float64)
    chi2 = float(np.sum((obs_a - exp_a) ** 2 / exp_a))
    df = len(bins_obs) - 1
    chi2_crit = float(stats.chi2.ppf(1.0 - 1e-6, df))
    ok = math.isfinite(chi2) and chi2 < chi2_crit
    return CheckResult(
        test="18",
        name="Random beam",
        passed=ok,
        limit=f"unreachable=0; chi2<{chi2_crit:.2f} (df={df})",
        measured=f"unreachable=0, chi2={chi2:.2f} (df={df})",
        expected=f"<{chi2_crit:.2f}",
    )


def check_test20_six_axes(outs: list[RunOutput], names: list[str] | None = None) -> CheckResult:
    if len(outs) != 6:
        return CheckResult("20", "Six axes", False, "6 beams", f"{len(outs)} beams", "6")
    names = names or ["+z", "-z", "+x", "-x", "+y", "-y"]
    ref = outs[0]
    n0 = float(ref.photons)
    if n0 <= 0.0:
        return CheckResult("20", "Six axes", False, "compton<=0.17%; pe<=0.6%; left<=0.17%", f"+z photons={ref.photons}", "positive +z counts and all within limits")
    c0 = float(ref.compton) / n0
    p0 = float(ref.photoelectric) / n0
    l0 = float(ref.counters[C_LEFT]) / (COUNTS_PER_KEV * n0)
    if c0 <= 0.0 or p0 <= 0.0 or l0 <= 0.0:
        return CheckResult(
            "20",
            "Six axes",
            False,
            "compton<=0.17%; pe<=0.6%; left<=0.17%",
            f"+z zero counter (compton={c0}, pe={p0}, left={l0})",
            "positive +z counts and all within limits",
        )
    worst_c = worst_p = worst_l = 0.0
    errs = []
    for nm, o in zip(names[1:], outs[1:]):
        n = float(o.photons)
        if n <= 0.0:
            errs.append(f"{nm}: photons={o.photons}")
            continue
        cr = abs(float(o.compton) / n - c0) / c0
        pr = abs(float(o.photoelectric) / n - p0) / p0
        lr = abs(float(o.counters[C_LEFT]) / (COUNTS_PER_KEV * n) - l0) / l0
        worst_c = max(worst_c, cr)
        worst_p = max(worst_p, pr)
        worst_l = max(worst_l, lr)
        if cr > TEST20_COMPTON_REL_LIMIT or pr > TEST20_PE_REL_LIMIT or lr > TEST20_LEFT_REL_LIMIT:
            errs.append(f"{nm}: c={cr*100:.3f}% p={pr*100:.3f}% l={lr*100:.3f}%")
    ok = len(errs) == 0
    return CheckResult(
        test="20",
        name="Six axes",
        passed=ok,
        limit="compton<=0.17%; pe<=0.6%; left<=0.17%",
        measured=f"worst c={worst_c*100:.3f}%, p={worst_p*100:.3f}%, l={worst_l*100:.3f}%" + (f" ({'; '.join(errs)})" if errs else ""),
        expected="all within limits",
    )
