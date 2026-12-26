"""Test runner for Project 3 WebDose (METHODOLOGY.md §3, §4, §7.5, §9, §10, §11, §13).

Commands:
  selftest
  stub
  lock 1
  lock 2
  copy <folder>
  small
  quick
  big
  full
  again <result file>
  serve
  page <file>
  b1 <attempt>
  hidden <tag> <energy> <width> <photons>
"""
from __future__ import annotations

import base64
import csv
import functools
import hashlib
import http.server
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

# Ensure tests/ is importable
THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import numpy as np

from b1_statistics import (
    SECTION6_BOX_CM,
    check_geant4_folder,
    compare_b1,
    format_b1_comparison_rows,
    load_json_strict,
    run_selftest as run_b1_stats_selftest,
)
from checks import (
    CheckResult,
    T15A_BITS,
    TEST6_COUNT_N,
    TEST10_REQUIRED_ENERGIES,
    check_counters_text_match,
    check_engine_constants,
    check_engine_wgsl_checks,
    check_run_invariants,
    check_test1_philox,
    check_test2_unit,
    check_test3_summary,
    check_test4_table,
    check_test5_add64,
    check_test6_summary,
    check_test7_summary,
    check_test8_record,
    check_test9_no_hit,
    check_test10_summary,
    check_test11a_summary,
    check_test11b_engine,
    check_test12_hits,
    check_test13_cutoff,
    check_test15a_errors,
    check_test15b_engine,
    check_test15c_high_photon,
    check_test16a_axes,
    check_test16b_point,
    check_test16c_point,
    check_test16d_vs_f64,
    check_test17_same_bits,
    check_test18_random_beam,
    check_test20_six_axes,
    decode_run_output_b64,
    expected_t15a_counts,
    judge_job_time_result,
    kn_cdf_edges,
    planned_seed,
    spec_to_run_settings,
    validate_chrome_version,
    validate_driver_version,
    validate_seed_allowed,
    verify_engine_run_meta,
    verify_expected_case_names,
)
from reference import (
    BINS,
    C_LEFT,
    C_PHOTON_SUM,
    C_PICTURE,
    C_PROFILE,
    C_SLICE,
    CELL_MASS_G,
    COUNTS_PER_KEV,
    ELECTRON_MASS_KEV,
    OFFICIAL_PHILOX_VECTORS,
    SLICE_MASS_G,
    SLICES,
    RunOutput,
    RunSettings,
    counts_vec,
    draws_vec,
    load_table,
    sha256_file,
    simulate,
    table_sha256,
    unit_vec,
    PI,
)
from wrong_versions import run_all_selftests

RESULTS_TESTS_DIR = REPO_ROOT / "results" / "tests"
LOCK_CSV = REPO_ROOT / "tests" / "LOCK.csv"
COMMIT_TXT = REPO_ROOT / "commit.txt"
CHROME_EXE = "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"
NVIDIA_SMI = "/mnt/c/Windows/System32/nvidia-smi.exe"
PORT = 8765

# Section 10: files excluded from lock 1 (added in lock 2) and exact required lock lists (E4)
LOCK2_EXCLUDED_TOP = {"harness.ts", "harness.html", "device_test.ts", "shaders", "LOCK.csv"}

REQUIRED_LOCK1_FILES = (
    "tests/reference.py",
    "tests/wrong_versions.py",
    "tests/checks.py",
    "tests/b1_statistics.py",
    "tests/run.py",
    "tests/TESTS.csv",
    "tests/stub/functions.wgsl",
    "tests/stub/engine.ts",
    "METHODOLOGY.md",
    "B1_TEST.md",
    "geant4-reference/tables/water.csv",
)

REQUIRED_LOCK2_EXTRA_FILES = (
    "tests/harness.ts",
    "tests/harness.html",
    "tests/device_test.ts",
    "tests/shaders/t01_philox.wgsl",
    "tests/shaders/t02_unit.wgsl",
    "tests/shaders/t04_mu.wgsl",
    "tests/shaders/t05_add64.wgsl",
    "tests/shaders/t06_photon_number.wgsl",
    "tests/shaders/t07_start_point.wgsl",
    "tests/shaders/t10_scatter.wgsl",
    "tests/shaders/t11_turn.wgsl",
    "tests/shaders/t15a_errors.wgsl",
)

SMALL_TEST_SHADER_KEYS = {
    "1": "t01_philox",
    "2": "t02_unit",
    "4": "t04_mu",
    "5": "t05_add64",
    "6": "t06_photon_number",
    "7": "t07_start_point",
    "10": "t10_scatter",
    "11a": "t11_turn",
    "15a": "t15a_errors",
}

# Point 16: exact canonical case names required in `stub` (FAIL on missing, duplicate, or unknown)
STUB_T2_MUTANTS = (
    "unit returns non-finite (NaN)",
)
STUB_T3_MUTANTS = (
    "log relative error 0.00001",
    "sine wrong by 0.001",
    "log [0.5,2] abs error 0.00001",
    "log unit outside [0.5,2] error",
    "log energies [10,512] error",
    "exp error",
    "cosine wrong by 0.001",
    "division error",
    "inverseSqrt error",
    "log returns non-finite (NaN)",
    "log at unit 3085996 gives -(1 + 2^-22)",
)
STUB_T6_MUTANTS = (
    "end of job not checked",
    "photon number off by 1",
    "size mismatch (4194303)",
)
STUB_T7_MUTANTS = (
    "beam 10.2 cm wide",
    "x and y from same word",
    "beam 10.01 cm wide (bounds only)",
)
STUB_T10_MUTANTS = (
    "u1 and u2 from same word",
    "gives up after 8 tries",
    "new energy off 0.001%",
    "1 of 16M returns ok=false",
)
STUB_T11A_MUTANTS = (
    "turns as if always along z",
    "g is always 1",
    "old dot new off 0.0008 (dot only)",
    "phi shifted 0.01 rad (comp only)",
    "phi + 0.0009*cos(18*phi)/s (chi2 only)",
    "turn returns non-finite (NaN)",
)
STUB_HARNESS_MUTANTS = (
    "harness submit with out-of-bounds copy caught by error scopes",
)
STUB_T17_CASES = (
    "RIGHT stub forward",
    "RIGHT stub reverse",
    "ignore photonsPerJob",
    "ignore reverseJobs",
    "wrong workgroups count",
    "wrong workgroups y dimension",
    "wrong photons per job count",
    "wrong settings in later job",
)
STUB_T22_RIGHT_CASES = (
    "energy_9",
    "energy_513",
    "cutoff_9",
    "photons_999",
    "photons_400000001",
    "photonsPerJob_0",
    "bad_table_byte",
    "face_inside_box",
    "dir_out_of_box",
    "beam1_on_side_face",
    "beam_neg1",
    "beam10_face_14_0_0",
    "beam10_face_n14_0_0",
    "beam10_face_0_14_0",
    "beam10_face_0_n14_0",
    "grazing_dir",
    "dir_len_1001",
    "dir_len_100005",
    "workgroups_65536",
    "face_15_dir_001",
    "start_energy_nan",
    "photons_1000_5",
    "device_destroyed",
    "scope_validation",
    "scope_oom",
    "scope_internal",
    "filler_deadbeef_detected",
)
STUB_T22_MUTANTS = (
    "missing energy refusal",
    "missing energy_513 refusal",
    "missing cutoff_9 refusal",
    "missing photons_999 refusal",
    "missing photons_400000001 refusal",
    "missing photonsPerJob_0 refusal",
    "missing bad_table_byte refusal",
    "missing face_inside_box refusal",
    "missing dir_out_of_box refusal",
    "missing beam1_on_side_face refusal",
    "missing beam_neg1 refusal",
    "missing beam10_face_14_0_0 refusal",
    "square checked only on + side",
    "square checked only along x",
    "missing beam10_face_0_n14_0 refusal",
    "missing grazing_dir refusal",
    "missing dir_len_1001 refusal",
    "missing dir_len_100005 refusal",
    "missing workgroups_65536 refusal",
    "missing face_15_dir_001 refusal",
    "missing NaN refusal",
    "missing photons_1000_5 refusal",
    "missing device-lost check",
    "error scope ignored",
    "missing out-of-memory scope",
    "missing internal scope",
    "run() resolves without buffers",
    "readBufferWithFiller ignores 0xDEADBEEF",
)

B1_PATHS = [
    "engine", "tests", "tsconfig.json", "package.json", "package-lock.json",
    "environment.yml", "geant4-reference/tables/water.csv",
    "geant4-reference/check_runs.py", "results/b1/geant4",
]

TEST18_RANDOM_SCALE = 1_000_000_000


# ---------------------------------------------------------------------------
# Helpers: git, hashing, lock, clean-copy, Chrome, tsc
# ---------------------------------------------------------------------------

def _ts() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _unique_result_path(prefix: str, ext: str = ".json") -> Path:
    RESULTS_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = _ts()
    safe_prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", prefix)
    cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}{ext}"
    idx = 1
    while cand.exists():
        cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}_{idx}{ext}"
        idx += 1
    return cand


def _save_text_exclusive(path: Path, text: str) -> None:
    """Point 27: write complete file to a temp name, fsync, and atomically publish without overwriting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp.{os.getpid()}.{secrets.token_hex(6)}"
    try:
        with open(tmp_path, "wb") as f:
            f.write(text.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp_path, path)
    finally:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass


def _save_json_exclusive(path: Path, data: dict[str, Any]) -> None:
    _save_text_exclusive(path, json.dumps(data, indent=2) + "\n")


def _emit_and_save(prefix: str, payload: dict[str, Any]) -> Path:
    """Print identical text to screen and file (section 10), atomically without overwriting."""
    text = json.dumps(payload, indent=2) + "\n"
    while True:
        cand = _unique_result_path(prefix, ".json")
        try:
            _save_text_exclusive(cand, text)
            break
        except FileExistsError:
            continue
    print(text, end="")
    return cand


def _emit_and_save_text(prefix: str, text: str) -> Path:
    """Print identical plain text to screen and file (used by b1 and hidden), atomically without overwriting."""
    if not text.endswith("\n"):
        text += "\n"
    while True:
        cand = _unique_result_path(prefix, ".txt")
        try:
            _save_text_exclusive(cand, text)
            break
        except FileExistsError:
            continue
    print(text, end="")
    return cand


def _git(*args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        capture_output=True,
        text=True,
        check=check,
    )


def _current_commit() -> str:
    if COMMIT_TXT.exists() and not (REPO_ROOT / ".git").exists():
        first = COMMIT_TXT.read_text(encoding="utf-8").splitlines()[0].strip()
        return first.replace("commit:", "").strip()
    r = _git("rev-parse", "--short", "HEAD")
    return r.stdout.strip() if r.returncode == 0 else "unknown"


def _driver_version() -> str:
    """Section 4 (E1): require real NVIDIA driver version; never accept 'unknown'."""
    for cmd in (NVIDIA_SMI, "nvidia-smi"):
        try:
            r = subprocess.run(
                [cmd, "--query-gpu=driver_version", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if r.returncode == 0 and r.stdout.strip():
                ver = r.stdout.strip().splitlines()[0].strip()
                if validate_driver_version(ver):
                    return ver
        except Exception:
            continue
    raise RuntimeError("Could not read valid NVIDIA driver version via nvidia-smi")


def _read_photons_per_job() -> int:
    """Section 7.5: read photons_per_job from engine/constants.csv. Never default!"""
    c_csv = REPO_ROOT / "engine" / "constants.csv"
    if not c_csv.exists():
        raise RuntimeError(f"Missing {c_csv.relative_to(REPO_ROOT)} (cannot determine photons_per_job)")
    with open(c_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (row.get("name") or "").strip() == "photons_per_job":
                raw = (row.get("value") or "").strip()
                if not raw:
                    raise RuntimeError("photons_per_job row in engine/constants.csv is empty")
                val_f = float(raw)
                if not math.isfinite(val_f) or not val_f.is_integer() or int(val_f) < 1:
                    raise RuntimeError(f"Invalid photons_per_job value in engine/constants.csv: {raw!r}")
                return int(val_f)
    raise RuntimeError("Missing photons_per_job row in engine/constants.csv")


def _load_engine_table_bin() -> np.ndarray:
    """Section 6 / 9.3 / 10: read engine/table.bin (2048 bytes, 512 little-endian float32)."""
    tb_path = REPO_ROOT / "engine" / "table.bin"
    if not tb_path.exists():
        raise RuntimeError("Missing engine/table.bin")
    raw = tb_path.read_bytes()
    if len(raw) != 2048:
        raise RuntimeError(f"engine/table.bin has wrong length {len(raw)} bytes (expected 2048)")
    return np.frombuffer(raw, dtype="<f4").copy()


def _build_t11a_binary_blobs(seed: int) -> tuple[list[list[float]], dict[str, bytes]]:
    """Section 9.3 Test 11a: generate all turn() inputs in Python with the planned seed."""
    dirs: list[list[float]] = [
        [0.5, 0.0, math.sqrt(3.0) / 2.0],
        [0.0, 0.5, math.sqrt(3.0) / 2.0],
        [0.353553, 0.353553, 0.866025],
        [1.0, 0.0, 0.0],
        [-1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, -1.0, 0.0],
        [0.0, 0.0, 1.0],
        [0.0, 0.0, -1.0],
    ]
    blobs: dict[str, bytes] = {}
    ph1m = np.arange(1_000_000, dtype=np.uint32)
    for idx in range(9):
        wx, wy, _, _ = draws_vec(ph1m, idx + 1, 0, seed)
        c = (np.float32(2.0) * unit_vec(wx, np.float32) - np.float32(1.0)).astype("<f4")
        phi = (np.float32(PI) * (np.float32(2.0) * unit_vec(wy, np.float32) - np.float32(1.0))).astype("<f4")
        pair = np.empty(2_000_000, dtype="<f4")
        pair[0::2] = c
        pair[1::2] = phi
        blobs[f"/t11_batch/{idx}"] = pair.tobytes()

    ph_nz = np.arange(100_000, dtype=np.uint32)
    wx, wy, wz, ww = draws_vec(ph_nz, 20, 0, seed)
    u_r = unit_vec(wx, np.float64)
    u_ang = unit_vec(wy, np.float64)
    rho = 10.0 ** (-7.0 + 6.0 * u_r)
    ang = 2.0 * PI * u_ang
    nz = np.empty(500_000, dtype="<f4")
    nz[0::5] = (rho * np.cos(ang)).astype("<f4")
    nz[1::5] = (rho * np.sin(ang)).astype("<f4")
    nz[2::5] = (-np.sqrt(1.0 - rho * rho)).astype("<f4")
    nz[3::5] = (np.float32(2.0) * unit_vec(wz, np.float32) - np.float32(1.0)).astype("<f4")
    nz[4::5] = (np.float32(PI) * (np.float32(2.0) * unit_vec(ww, np.float32) - np.float32(1.0))).astype("<f4")
    blobs["/t11_nz"] = nz.tobytes()

    edges = np.array([
        0.0, 0.0, -1.0, -1.0, 0.0,
        0.0, 0.0, 1.0, 1.0, 0.0,
    ], dtype="<f4")
    blobs["/t11_edges"] = edges.tobytes()
    return dirs, blobs


def _expected_final_shader_sha256(layout: dict[str, int], fn_wgsl: str, eng_wgsl: str) -> str:
    """Section 5: final shader = const lines from layout.json + functions.wgsl + engine.wgsl."""
    consts = "".join(f"const {k} = {v};\n" for k, v in layout.items())
    return hashlib.sha256((consts + fn_wgsl + eng_wgsl).encode("utf-8")).hexdigest()


def _expected_small_shader_sha256(layout: dict[str, int], fn_wgsl: str, shader_body: str) -> str:
    """Section 5 (E2): small shader = const lines + functions.wgsl unchanged + small shader, nothing in between."""
    consts = "".join(f"const {k} = {v};\n" for k, v in layout.items())
    return hashlib.sha256((consts + fn_wgsl + shader_body).encode("utf-8")).hexdigest()


def _collect_lock1_files() -> tuple[list[Path], list[str]]:
    missing = [rel for rel in REQUIRED_LOCK1_FILES if not (REPO_ROOT / rel).is_file()]
    files: list[Path] = [REPO_ROOT / rel for rel in REQUIRED_LOCK1_FILES if (REPO_ROOT / rel).is_file()]
    tests_dir = REPO_ROOT / "tests"
    if tests_dir.is_dir():
        for p in sorted(tests_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            rel_tests = p.relative_to(tests_dir)
            if rel_tests.parts[0] in LOCK2_EXCLUDED_TOP:
                continue
            files.append(p)
    return sorted(set(files)), missing


def _collect_lock2_extra_files() -> tuple[list[Path], list[str]]:
    missing = [rel for rel in REQUIRED_LOCK2_EXTRA_FILES if not (REPO_ROOT / rel).is_file()]
    files: list[Path] = [REPO_ROOT / rel for rel in REQUIRED_LOCK2_EXTRA_FILES if (REPO_ROOT / rel).is_file()]
    shaders_dir = REPO_ROOT / "tests" / "shaders"
    if shaders_dir.is_dir():
        for p in sorted(shaders_dir.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                files.append(p)
    return sorted(set(files)), missing


def _read_lock_csv() -> dict[str, str]:
    if not LOCK_CSV.exists():
        raise RuntimeError(f"Missing {LOCK_CSV}")
    out: dict[str, str] = {}
    with open(LOCK_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["file"]] = row["sha256"]
    return out


def _tag_sort_key(tag: str) -> tuple[int, int, int]:
    """Rank lock tags on the same commit: harness-locked > tests-locked, higher suffix wins."""
    r = _git("log", "-1", "--format=%ct", tag)
    ct = int(r.stdout.strip()) if (r.returncode == 0 and r.stdout.strip().isdigit()) else 0
    m = re.match(r"^(harness-locked|tests-locked)(?:-(\d+))?$", tag)
    if not m:
        return (ct, 0, 0)
    kind_rank = 2 if m.group(1) == "harness-locked" else 1
    num_rank = int(m.group(2)) if m.group(2) else 1
    return (ct, num_rank, kind_rank)


def _newest_lock_tag() -> str | None:
    r = _git("tag", "--list", "tests-locked*", "harness-locked*")
    if r.returncode != 0:
        return None
    tags = [t.strip() for t in r.stdout.splitlines() if t.strip()]
    if not tags:
        return None
    return max(tags, key=_tag_sort_key)


def _newest_attempt_tag(attempt: int) -> str | None:
    """Section 11.1: engine-v0.1-a0-2 before engine-v0.1-a0 (numeric suffix ordering)."""
    r = _git("tag", "--list", f"engine-v0.1-a{attempt}*")
    if r.returncode != 0:
        return None
    pat = re.compile(rf"^engine-v0\.1-a{attempt}(?:-(\d+))?$")
    matched: list[tuple[int, str]] = []
    for line in r.stdout.splitlines():
        t = line.strip()
        m = pat.match(t)
        if m:
            suffix = int(m.group(1)) if m.group(1) else 1
            matched.append((suffix, t))
    if not matched:
        return None
    matched.sort(key=lambda x: x[0])
    return matched[-1][1]


def _verify_lock_and_copy() -> None:
    """Verify LOCK.csv (and commit.txt if inside clean copy, or newest lock tag if in git repo)."""
    locked = _read_lock_csv()
    bad = []
    for rel, exp_sha in locked.items():
        p = REPO_ROOT / rel
        if not p.exists():
            bad.append(f"missing: {rel}")
        else:
            got = sha256_file(p)
            if got != exp_sha:
                bad.append(f"changed: {rel}")
    if bad:
        raise RuntimeError("LOCK.csv verification failed: " + "; ".join(bad))

    if not (REPO_ROOT / ".git").exists():
        if not COMMIT_TXT.exists():
            raise RuntimeError("Clean copy is missing commit.txt")
        lines = COMMIT_TXT.read_text(encoding="utf-8").splitlines()
        for line in lines[1:]:
            if not line.strip():
                continue
            exp_sha, rel = line.split("  ", 1)
            p = REPO_ROOT / rel
            if not p.exists() or sha256_file(p) != exp_sha:
                raise RuntimeError(f"commit.txt mismatch: {rel}")
        return

    # In git repo: MUST have a lock tag and LOCK.csv must equal it (section 10)
    newest_tag = _newest_lock_tag()
    if newest_tag is None:
        raise RuntimeError("No lock tag found (expected tests-locked* or harness-locked*)")
    r = _git("show", f"{newest_tag}:tests/LOCK.csv")
    if r.returncode != 0:
        raise RuntimeError(f"Failed to read LOCK.csv from tag {newest_tag}")
    if r.stdout != LOCK_CSV.read_text(encoding="utf-8"):
        raise RuntimeError(f"tests/LOCK.csv differs from newest lock tag {newest_tag}")


def _ensure_clean_for_chrome() -> None:
    """Section 9.1: stop if engine or tests have uncommitted changes (in git repo)."""
    if (REPO_ROOT / ".git").exists():
        r = _git("status", "--porcelain", "--", "engine", "tests")
        if r.returncode != 0:
            raise RuntimeError(f"git status failed: {r.stderr}")
        if r.stdout.strip():
            raise RuntimeError(f"Uncommitted changes in engine/ or tests/:\n{r.stdout.strip()}")


def _rebuild_ts() -> str:
    """Section 9.1: delete build/engine and build/tests (never build/geant4-reference), run tsc."""
    for sub in ("engine", "tests"):
        d = REPO_ROOT / "build" / sub
        if d.exists():
            shutil.rmtree(d)
    r = subprocess.run(["tsc", "-p", "."], cwd=str(REPO_ROOT), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"tsc failed:\n{r.stdout}\n{r.stderr}")
    eng_js = REPO_ROOT / "build" / "engine" / "engine.js"
    return sha256_file(eng_js) if eng_js.exists() else "missing"


def _win_temp_profile() -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    r = subprocess.run(["cmd.exe", "/c", "echo %LOCALAPPDATA%"], capture_output=True, text=True)
    local = r.stdout.strip() if r.returncode == 0 else "C:\\Temp"
    return f"{local}\\Temp\\webdose\\{ts}"


def _draw_t1_seed() -> int:
    return 4_000_000 + secrets.randbelow(2**32 - 4_000_000)


def _draw_secret8_seed() -> int:
    return 4_000_000 + secrets.randbelow(2**32 - 4_000_000)


def _draw_t18_params() -> tuple[float, tuple[float, float, float], tuple[float, float, float]]:
    rand_e = 50.0 + secrets.randbelow(TEST18_RANDOM_SCALE) / TEST18_RANDOM_SCALE * (511.0 - 50.0)
    u1 = secrets.randbelow(TEST18_RANDOM_SCALE) / TEST18_RANDOM_SCALE
    u2 = secrets.randbelow(TEST18_RANDOM_SCALE) / TEST18_RANDOM_SCALE
    dz = 2.0 * u1 - 1.0
    r = math.sqrt(max(0.0, 1.0 - dz * dz))
    ph = 2.0 * math.pi * u2
    d = (r * math.cos(ph), r * math.sin(ph), dz)
    ax = max(range(3), key=lambda i: abs(d[i]))
    if ax == 2:
        f = (0.0, 0.0, 0.0 if d[2] > 0 else 30.0)
    elif ax == 0:
        f = (-15.0 if d[0] > 0 else 15.0, 0.0, 15.5)
    else:
        f = (0.0, -15.0 if d[1] > 0 else 15.0, 15.5)
    return rand_e, f, d


# ---------------------------------------------------------------------------
# Local web server (CSP: default-src 'self') + Chrome launcher
# ---------------------------------------------------------------------------

def _compute_timeout_s(
    specs: list[dict[str, Any]],
    j_size_default: int,
    *,
    min_s: int = 600,
    reserve_frac: float = 0.2,
    reserve_s: int = 120,
) -> int:
    """Section 7.5 / 13: derive Chrome wait time from total jobs * 0.5 s + reserve.

    Reserve: +20% multiplicative margin plus 120 s fixed overhead for Chrome startup,
    shader compilation, and buffer readback.
    Example (hidden): 10 * 210M / 200k = 10,500 jobs * 0.5 s = 5,250 s -> 6,420 s.
    """
    total_jobs = 0
    for sp in specs:
        st = sp["settings"]
        photons = int(st["photons"])
        if sp.get("skip_run_wrapper"):
            total_jobs += 1
        else:
            j = max(1, int(st.get("photonsPerJob", j_size_default)))
            total_jobs += math.ceil(photons / j)
    budget_s = total_jobs * 0.5
    return max(min_s, math.ceil(budget_s * (1.0 + reserve_frac) + reserve_s))


def _run_in_chrome(
    plan: dict[str, Any],
    *,
    timeout_s: int = 300,
    on_run: Any | None = None,
    binary_routes: dict[str, bytes] | None = None,
) -> dict[str, Any]:
    received: dict[str, Any] = {}
    external_violation: list[str] = []
    done = threading.Event()
    bin_map = binary_routes or {}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def end_headers(self) -> None:
            self.send_header("Content-Security-Policy", "default-src 'self'")
            super().end_headers()

        def do_GET(self) -> None:
            if self.path.startswith("http://") or self.path.startswith("https://"):
                external_violation.append(self.path)
                self.send_error(403, "external blocked")
                return
            if self.path in bin_map:
                body = bin_map[self.path]
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/plan.json":
                body = json.dumps(plan).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

        def do_POST(self) -> None:
            if self.path == "/save_run":
                if on_run is None:
                    self.send_error(404)
                    return
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                msg = json.loads(raw.decode("utf-8"))
                status_code, body_obj = on_run(msg)
                body = json.dumps(body_obj).encode("utf-8")
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path != "/result":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            received["data"] = json.loads(raw.decode("utf-8"))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            done.set()

    handler_cls = functools.partial(Handler, directory=str(REPO_ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler_cls)
    srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    srv_thread.start()

    profile = _win_temp_profile()
    url = f"http://localhost:{PORT}/tests/harness.html"
    chrome_proc = subprocess.Popen(
        [
            CHROME_EXE,
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--force_high_performance_gpu",
            "--new-window",
            url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = datetime.now().timestamp() + timeout_s
    crashed = False
    timed_out = False
    try:
        while not done.is_set():
            now = datetime.now().timestamp()
            rem = deadline - now
            if rem <= 0:
                timed_out = True
                break
            if done.wait(timeout=min(1.0, rem)):
                break
            if chrome_proc.poll() is not None:
                # Grace period in case Chrome posted /result right as it exited
                if done.wait(timeout=3.0):
                    break
                crashed = True
                break
    finally:
        httpd.shutdown()
        httpd.server_close()
        try:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)
        except Exception:
            pass

    if external_violation:
        return {"ok": False, "externalViolation": "; ".join(external_violation), "error": "External request attempted"}
    if timed_out:
        return {"ok": False, "timedOut": True, "error": f"Timed out after {timeout_s}s waiting for Chrome harness result"}
    if crashed:
        return {"ok": False, "chromeExited": True, "error": "Chrome exited before posting result"}
    data = received["data"]
    if data.get("externalViolation"):
        data["ok"] = False
    return data


def _b64_to_u32(s: str) -> np.ndarray:
    raw = base64.b64decode(s, validate=True)
    if len(raw) % 4 != 0:
        raise ValueError(f"Expected multiple of 4 bytes, got {len(raw)}")
    return np.frombuffer(raw, dtype="<u4").copy()


def _load_small_shaders() -> dict[str, str]:
    sd = REPO_ROOT / "tests" / "shaders"
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(sd.glob("*.wgsl"))}


def _build_small_plan(
    mode: str,
    functions_wgsl: str,
    table: np.ndarray,
    *,
    t1_seed_override: int | None = None,
    small_only: list[str] | None = None,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    t1_secret_seed = t1_seed_override if t1_seed_override is not None else _draw_t1_seed()
    rng = np.random.default_rng(t1_secret_seed)
    t1_inputs = []
    for c, k, _ in OFFICIAL_PHILOX_VECTORS:
        t1_inputs.append({"c": list(c), "k": list(k)})
    for _ in range(4096):
        c = [int(v) for v in rng.integers(0, 2**32, size=4, dtype=np.uint64)]
        k = [int(v) for v in rng.integers(0, 2**32, size=2, dtype=np.uint64)]
        t1_inputs.append({"c": c, "k": k})

    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    seed_t11 = planned_seed(11)
    need_t11 = (small_only is None) or ("11a" in small_only)
    t11_dirs: list[list[float]] = []
    bin_routes: dict[str, bytes] = {}
    if need_t11:
        t11_dirs, bin_routes = _build_t11a_binary_blobs(seed_t11)
    # Point 19: exact 64-bit Klein-Nishina bin borders computed once in Python and shared with harness.ts
    t10_edges = {str(int(E)): kn_cdf_edges(float(E), 50).tolist() for E in TEST10_REQUIRED_ENERGIES}
    plan: dict[str, Any] = {
        "mode": mode,
        "table": table.tolist(),
        "table_sha256": table_sha256(table),
        "layout": layout,
        "functions_wgsl": functions_wgsl,
        "shaders": _load_small_shaders(),
        "t1_inputs": t1_inputs,
        "t1_secret_seed": t1_secret_seed,
        "t10_edges": t10_edges,
        "t11_dirs": t11_dirs,
        "seed_t5": planned_seed(5),
        "seed_t7": planned_seed(7),
        "seed_t10": planned_seed(10),
        "seed_t11": seed_t11,
        "t15a_bits": list(T15A_BITS),
    }
    if small_only is not None:
        plan["small_only"] = small_only
    return plan, bin_routes


def _check_small_shader_hash(tid: str, entry: dict[str, Any], plan: dict[str, Any]) -> str | None:
    """Section 5 & 9.1 (E2): verify small test shader hash equals consts + functions.wgsl + shader file."""
    skey = SMALL_TEST_SHADER_KEYS.get(tid)
    if not skey:
        return None
    shader_body = (plan.get("shaders") or {}).get(skey)
    if not isinstance(shader_body, str):
        return f"missing shader source for {skey}"
    exp_sha = _expected_small_shader_sha256(plan["layout"], plan["functions_wgsl"], shader_body)
    got_sha = entry.get("shader_sha256")
    if got_sha != exp_sha:
        return f"shader hash mismatch ({got_sha} != {exp_sha})"
    return None


def _verify_small_results(
    resp: dict[str, Any],
    plan: dict[str, Any],
    table: np.ndarray,
    *,
    only: list[str] | None = None,
) -> list[CheckResult]:
    out: list[CheckResult] = []
    want = lambda tid: only is None or tid in only
    sm = resp.get("small", {})

    def _apply_small_guards(tid: str, entry: dict[str, Any], cr: CheckResult) -> CheckResult:
        extra_errs: list[str] = []
        if entry.get("deviceLost"):
            extra_errs.append("device lost")
        if entry.get("scopeErrors"):
            extra_errs.append(f"scope error: {entry.get('scopeErrors')}")
        if entry.get("fillerFound") and "filler" not in cr.measured:
            extra_errs.append("filler left")
        h_err = _check_small_shader_hash(tid, entry, plan)
        if h_err:
            extra_errs.append(h_err)
        if not extra_errs:
            return cr
        return CheckResult(
            cr.test, cr.name, False, cr.limit,
            f"{cr.measured}; {'; '.join(extra_errs)}", cr.expected, cr.details,
        )

    if want("3"):
        cr3 = check_test3_summary(resp.get("t3_right"))
        t3_sha = resp.get("t3_shader_sha256")
        t3_hashes = resp.get("t3_shader_hashes")
        if (
            not isinstance(t3_sha, str)
            or not re.fullmatch(r"[0-9a-f]{64}", t3_sha)
            or not isinstance(t3_hashes, list)
            or len(t3_hashes) != 5
            or not all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in t3_hashes)
        ):
            cr3 = CheckResult("3", "Math of the card", False, cr3.limit, f"{cr3.measured}; missing/invalid test 3 shader hashes", cr3.expected)
        out.append(cr3)

    if want("1"):
        if "t1" not in sm or not isinstance(sm["t1"], dict):
            out.append(CheckResult("1", "Philox", False, "0 mismatches", "missing t1", "pass"))
        else:
            try:
                t1_raw = _b64_to_u32(sm["t1"]["outputs_b64"]).reshape(-1, 4)
                off_got = [tuple(int(x) for x in t1_raw[i]) for i in range(3)]
                rand_in = [(tuple(x["c"]), tuple(x["k"])) for x in plan["t1_inputs"][3:]]
                rand_got = [tuple(int(x) for x in t1_raw[3 + i]) for i in range(len(rand_in))]
                out.append(_apply_small_guards("1", sm["t1"], check_test1_philox(off_got, rand_in, rand_got)))
            except Exception as exc:
                out.append(CheckResult("1", "Philox", False, "0 mismatches", f"invalid t1 output: {type(exc).__name__}", "pass"))

    if want("2"):
        if "t2" not in sm or not isinstance(sm["t2"], dict):
            out.append(CheckResult("2", "Decimal unit()", False, "exact", "missing t2", "pass"))
        else:
            t2 = sm["t2"]
            out.append(_apply_small_guards("2", t2, check_test2_unit(t2.get("u0"), t2.get("umax"))))

    if want("4"):
        if "t4" not in sm or not isinstance(sm["t4"], dict):
            out.append(CheckResult("4", "Table", False, "exact", "missing t4", "pass"))
        else:
            try:
                t4_tab = _b64_to_u32(sm["t4"]["table_b64"]).view(np.float32)
                t4_mu = _b64_to_u32(sm["t4"]["mu_b64"]).view(np.float32).reshape(257, 2)
                out.append(_apply_small_guards("4", sm["t4"], check_test4_table(t4_tab, table, t4_mu[:255], t4_mu[255:])))
            except Exception as exc:
                out.append(CheckResult("4", "Table", False, "exact", f"invalid t4 output: {type(exc).__name__}", "pass"))

    if want("5"):
        if "t5" not in sm or not isinstance(sm["t5"], dict):
            out.append(CheckResult("5", "Dose counter", False, "exact", "missing t5", "pass"))
        else:
            try:
                seed5 = plan["seed_t5"]
                threads = np.arange(1 << 20, dtype=np.uint32)
                t_mod30 = (threads % np.uint32(30)).astype(np.int32)
                mod_val = np.uint32(2_143_284_737)
                exp_one = 0
                exp_mod30_py = [0] * 30
                for b in range(64):
                    w0, _, _, _ = draws_vec(threads, 1, b, seed5)
                    vals = (w0 % mod_val).astype(np.uint64)
                    exp_one += int(np.sum(vals))
                    for k in range(30):
                        exp_mod30_py[k] += int(np.sum(vals[t_mod30 == k]))
                exp_mod30 = np.array(exp_mod30_py, dtype=np.uint64)
                t5 = sm["t5"]
                got_m30 = np.array([int(x) for x in t5["mod30"]], dtype=np.uint64)
                out.append(_apply_small_guards("5", t5, check_test5_add64(
                    int(t5["overflow"]), int(t5["zero"]), int(t5["three_x"]),
                    int(t5["one_counter"]), exp_one, got_m30, exp_mod30, int(t5["jobs"]),
                )))
            except Exception as exc:
                out.append(CheckResult("5", "Dose counter", False, "all 6 sub-checks exact", f"invalid t5 output: {type(exc).__name__}", "0 mismatches"))

    if want("6"):
        if "t6" not in sm or not isinstance(sm["t6"], dict):
            out.append(CheckResult("6", "Photon numbers", False, f"every counter 0..{TEST6_COUNT_N - 1} == 1", "missing t6", "pass"))
        else:
            t6 = sm["t6"]
            out.append(_apply_small_guards("6", t6, check_test6_summary(t6.get("size"), t6.get("bad"), bool(t6.get("fillerFound")))))

    if want("7"):
        if "t7" not in sm or not isinstance(sm["t7"], dict):
            out.append(check_test7_summary(-1, float("nan"), False))
        else:
            t7 = sm["t7"]
            out.append(_apply_small_guards("7", t7, check_test7_summary(t7.get("outside"), t7.get("chi2"), bool(t7.get("fillerFound")))))

    if want("10"):
        if "t10" not in sm or not isinstance(sm["t10"], dict) or not isinstance(sm["t10"].get("energyStats"), list):
            out.append(check_test10_summary([]))
        else:
            out.append(_apply_small_guards("10", sm["t10"], check_test10_summary(list(sm["t10"]["energyStats"]))))

    if want("11a"):
        if "t11a" not in sm or not isinstance(sm["t11a"], dict):
            out.append(check_test11a_summary(float("nan"), float("nan"), float("nan")))
        else:
            t11 = sm["t11a"]
            out.append(_apply_small_guards("11a", t11, check_test11a_summary(t11.get("worstDot"), t11.get("worstComp"), t11.get("worstChi2"))))

    if want("15a"):
        if "t15a" not in sm or not isinstance(sm["t15a"], dict):
            out.append(CheckResult("15a", "Error counters (small)", False, "all 9 words exact", "missing t15a", "pass"))
        else:
            try:
                raw_e = sm["t15a"].get("errors")
                if not isinstance(raw_e, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in raw_e):
                    raise ValueError("non-integer error word")
                exp_e = expected_t15a_counts(plan["t15a_bits"])
                got_e = np.array(raw_e, dtype=np.uint32)
                out.append(_apply_small_guards("15a", sm["t15a"], check_test15a_errors(got_e, exp_e)))
            except Exception as exc:
                out.append(CheckResult("15a", "Error counters (small)", False, "all 9 words exact", f"invalid t15a output: {type(exc).__name__}", "pass"))
    return out


def _run_output_to_b1_json(
    out: RunOutput,
    *,
    photons: int,
    seed: int,
    energy_keV: float,
    cutoff_keV: float,
    beam_size_cm: float,
    commit: str,
    shader_sha256: str,
    eng_js_sha256: str,
    gpu: dict[str, Any],
    driver: str,
    chrome: str,
    photons_per_job: int,
) -> dict[str, Any]:
    """Serialize RunOutput with every field required by section 11.1 + section 6 metadata."""
    slice_counts = out.counters[C_SLICE : C_SLICE + SLICES]
    prof_counts = out.counters[C_PROFILE : C_PICTURE]
    pic_counts = out.counters[C_PICTURE : C_LEFT]
    left_cnt = int(out.counters[C_LEFT])
    e_counts = int(counts_vec(np.array([np.float32(energy_keV)], dtype=np.float32), np.float32)[0])
    energy_in_keV = photons * e_counts / COUNTS_PER_KEV
    slice_keV = [int(x) / COUNTS_PER_KEV for x in slice_counts]
    absorbed_keV = float(sum(int(x) for x in slice_counts) / COUNTS_PER_KEV)
    escaped_keV = float(left_cnt / COUNTS_PER_KEV)
    pic_keV = [int(x) / COUNTS_PER_KEV for x in pic_counts]

    def _prof(idx: int) -> list[float]:
        return [int(x) / COUNTS_PER_KEV for x in prof_counts[idx * BINS : (idx + 1) * BINS]]

    return {
        "photons": photons,
        "seed": seed,
        "photon_energy_keV": energy_keV,
        "cutoff_keV": cutoff_keV,
        "energy_in_keV": energy_in_keV,
        "absorbed_keV": absorbed_keV,
        "escaped_keV": escaped_keV,
        "n_compton": out.compton,
        "n_photoelectric": out.photoelectric,
        "n_cutoff": out.cutoff,
        "n_escaped": out.left,
        "n_no_hit": out.no_hit,
        "n_finished": out.finished,
        "slice_keV": slice_keV,
        "first_hits": [int(x) for x in out.first_hits],
        "profile_x_5cm": _prof(0),
        "profile_y_5cm": _prof(1),
        "profile_x_15cm": _prof(2),
        "profile_y_15cm": _prof(3),
        "profile_x_25cm": _prof(4),
        "profile_y_25cm": _prof(5),
        "slice_mass_g": 900,
        "picture_keV": pic_keV,
        "slice_counts": [str(int(x)) for x in slice_counts],
        "profile_counts": [str(int(x)) for x in prof_counts],
        "picture_counts": [str(int(x)) for x in pic_counts],
        "left_counts": str(left_cnt),
        "photon_sum": str(int(out.counters[C_PHOTON_SUM])),
        "errors": [int(x) for x in out.errors],
        "run_number": out.run_number,
        "commit": commit,
        "shader_sha256": shader_sha256,
        "engine_js_sha256": eng_js_sha256,
        "gpu": gpu,
        "driver": driver,
        "chrome": chrome,
        "photons_per_job": photons_per_job,
        "box_cm": SECTION6_BOX_CM,
        "beam_size_cm": beam_size_cm,
        "gap_cm": 0.1,
        "face": [0, 0, 0],
        "direction": [0, 0, 1],
        "slices": SLICES,
    }


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_selftest() -> int:
    print("Running selftest (9.4 wrong versions + 11.2 b1_statistics)...", file=sys.stderr)
    commit = _current_commit()
    slipped, outcomes, group_meta = run_all_selftests()
    b1_wrong, b1_cases = run_b1_stats_selftest()

    all_ok = (slipped == 0) and (b1_wrong == 0)
    summary = {
        "command": "selftest",
        "commit": commit,
        "overall": "PASS" if all_ok else "FAIL",
        "wrong_versions_passed": slipped,
        "b1_stats_wrong_answers": b1_wrong,
        "total_checks": len(outcomes),
        "b1_stats_cases": b1_cases,
    }
    _emit_and_save("selftest_summary", summary)

    by_test: dict[str, list[dict[str, Any]]] = {}
    for o in outcomes:
        by_test.setdefault(o.test, []).append({
            "test": o.test,
            "name": o.version,
            "added": o.added,
            "limit": o.limit,
            "measured": o.measured,
            "status": "PASS" if o.got_pass else "FAIL",
            "expected": o.expected,
            "ok": o.ok,
        })
    for t_key, items in by_test.items():
        # Point 14: save the actual seed and inputs used for each group
        meta_g = group_meta.get(t_key, {})
        t_seed = meta_g.get("seed", 0)
        t_inputs = meta_g.get("inputs", {})
        # E5: print the same text on screen as in the file
        _emit_and_save(f"selftest_t{t_key}", {
            "command": "selftest",
            "test": t_key,
            "seed": t_seed,
            "inputs": t_inputs,
            "commit": commit,
            "wrong_versions_passed": sum(1 for x in items if not x["ok"]),
            "b1_stats_wrong_answers": b1_wrong,
            "results": items,
        })
    print(f"selftest: {len(outcomes)} version checks, slipped={slipped}, b1_stats_wrong={b1_wrong} -> {'PASS' if all_ok else 'FAIL'}", file=sys.stderr)
    return 0 if all_ok else 1


def cmd_stub() -> int:
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    fn_wgsl = (REPO_ROOT / "tests" / "stub" / "functions.wgsl").read_text(encoding="utf-8")
    plan, bin_routes = _build_small_plan("stub", fn_wgsl, table)
    resp = _run_in_chrome(plan, timeout_s=600, binary_routes=bin_routes)
    chrome = resp.get("chrome")
    if not resp.get("ok") or not validate_chrome_version(chrome):
        _emit_and_save("stub_ERROR", {
            "counts_as_pass": False,
            "note": "STUB RUN - NEVER COUNTS AS A PASS",
            "commit": commit,
            "driver": driver,
            "engine_js_sha256": eng_js_sha,
            "error": resp.get("error") or ("invalid/shortened Chrome version" if not validate_chrome_version(chrome) else None),
            "uncapturedError": resp.get("uncapturedError"),
            "scopeError": resp.get("scopeError"),
            "deviceLost": resp.get("deviceLost"),
            "externalViolation": resp.get("externalViolation"),
            "gpu": resp.get("gpu"),
            "chrome": chrome,
        })
        return 1

    gpu = resp.get("gpu", {})
    small_checks = _verify_small_results(resp, plan, table)

    # Point 16: check exact required case names (missing, duplicate, or unknown -> FAIL)
    raw_t3_muts = resp.get("t3_mutants")
    t3_mut_checks = []
    t3_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_t3_muts] if isinstance(raw_t3_muts, list) else [],
        STUB_T3_MUTANTS,
    )
    if isinstance(raw_t3_muts, list):
        for m in raw_t3_muts:
            cr3 = check_test3_summary(m if isinstance(m, dict) else None)
            caught = not cr3.passed
            t3_mut_checks.append({
                "test": "3",
                "name": m["name"],
                "added": bool(m["added"]),
                "status": "PASS" if cr3.passed else "FAIL",
                "expected": "FAIL",
                "ok": caught,
                "measured": cr3.measured,
                "limit": cr3.limit,
            })

    raw_t17 = resp.get("t17_stub")
    t17_checks = []
    t17_name_errs = verify_expected_case_names(
        [str(c.get("name", "")) for c in raw_t17] if isinstance(raw_t17, list) else [],
        STUB_T17_CASES,
    )
    if isinstance(raw_t17, list):
        for c in raw_t17:
            exp_pass = c["name"].startswith("RIGHT")
            t17_checks.append({
                "test": "17_stub",
                "name": c["name"],
                "status": "PASS" if c["pass"] else "FAIL",
                "expected": "PASS" if exp_pass else "FAIL",
                "ok": bool(c["pass"]) == exp_pass,
                "measured": f"jobs={c['jobs']}",
                "limit": "exact job size, y=z=1, settings, and order (stub, NOT test 17 itself)",
            })

    raw_harness_muts = resp.get("harness_mutants")
    harness_mut_checks = []
    harness_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_harness_muts] if isinstance(raw_harness_muts, list) else [],
        STUB_HARNESS_MUTANTS,
    )
    if isinstance(raw_harness_muts, list):
        for m in raw_harness_muts:
            caught = not bool(m.get("pass"))
            harness_mut_checks.append({
                "test": "harness_scopes",
                "name": m["name"],
                "added": bool(m.get("added", True)),
                "status": "FAIL" if caught else "PASS",
                "expected": "FAIL",
                "ok": caught,
                "measured": str(m.get("scopeErrors")),
                "limit": "3 error scopes catch bad harness submit",
            })

    t22r = resp.get("t22_right", {})
    raw_t22_right_cases = t22r.get("cases") if isinstance(t22r, dict) else None
    t22_right_name_errs = verify_expected_case_names(
        [str(c.get("name", "")) for c in raw_t22_right_cases] if isinstance(raw_t22_right_cases, list) else [],
        STUB_T22_RIGHT_CASES,
    )
    t22_ok = bool(t22r.get("pass")) and not t22_right_name_errs
    raw_t22_muts = resp.get("t22_mutants")
    t22_mut_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_t22_muts] if isinstance(raw_t22_muts, list) else [],
        STUB_T22_MUTANTS,
    )
    t22_mut_checks = []
    if isinstance(raw_t22_muts, list):
        for m in raw_t22_muts:
            caught = not bool(m["pass"])
            t22_mut_checks.append({
                "test": "22",
                "name": m["name"],
                "status": "FAIL" if not m["pass"] else "PASS",
                "expected": "FAIL",
                "ok": caught,
                "measured": str(m.get("cases")),
                "limit": "all refusals and scopes enforced",
            })

    sm_mut = resp.get("small_mutants") or {}
    stub_mut_checks: dict[str, list[dict[str, Any]]] = {}
    stub_mut_name_errs: dict[str, list[str]] = {}
    for tk, exp_names, eval_fn in (
        ("t2", STUB_T2_MUTANTS, lambda r: check_test2_unit(r.get("u0"), r.get("umax")) if isinstance(r, dict) else check_test2_unit(None, None)),
        ("t6", STUB_T6_MUTANTS, lambda r: check_test6_summary(r.get("size"), r.get("bad"), bool(r.get("fillerFound"))) if isinstance(r, dict) else check_test6_summary(None, None)),
        ("t7", STUB_T7_MUTANTS, lambda r: check_test7_summary(r.get("outside"), r.get("chi2"), bool(r.get("fillerFound"))) if isinstance(r, dict) else check_test7_summary(None, None)),
        ("t10", STUB_T10_MUTANTS, lambda r: check_test10_summary(list(r["energyStats"])) if isinstance(r, dict) and isinstance(r.get("energyStats"), list) else check_test10_summary([])),
        ("t11a", STUB_T11A_MUTANTS, lambda r: check_test11a_summary(r.get("worstDot"), r.get("worstComp"), r.get("worstChi2")) if isinstance(r, dict) else check_test11a_summary(None, None, None)),
    ):
        items: list[dict[str, Any]] = []
        raw_list = sm_mut.get(tk)
        n_errs = verify_expected_case_names(
            [str(m.get("name", "")) for m in raw_list] if isinstance(raw_list, list) else [],
            exp_names,
        )
        stub_mut_name_errs[tk] = n_errs
        if isinstance(raw_list, list):
            for m in raw_list:
                cr = eval_fn(m["result"])
                caught = not cr.passed
                items.append({
                    "test": tk[1:],
                    "name": m["name"],
                    "added": bool(m.get("added", False)),
                    "status": "PASS" if cr.passed else "FAIL",
                    "expected": "FAIL",
                    "ok": caught,
                    "measured": cr.measured,
                    "limit": cr.limit,
                })
        stub_mut_checks[tk] = items

    t3_muts_ok = (not t3_name_errs) and all(m["ok"] for m in t3_mut_checks)
    harness_muts_ok = (not harness_name_errs) and all(m["ok"] for m in harness_mut_checks)
    t17_all_ok = (not t17_name_errs) and all(c["ok"] for c in t17_checks)
    t22_all_ok = t22_ok and (not t22_mut_name_errs) and all(m["ok"] for m in t22_mut_checks)
    small_muts_ok = all((not stub_mut_name_errs[tk]) and all(m["ok"] for m in stub_mut_checks[tk]) for tk in stub_mut_checks)

    all_ok = (
        all(r.passed for r in small_checks)
        and t3_muts_ok
        and small_muts_ok
        and harness_muts_ok
        and t17_all_ok
        and t22_all_ok
    )

    t3_sha = resp.get("t3_shader_sha256")
    t3_hashes = resp.get("t3_shader_hashes", [])
    stub_eng_sha = resp.get("stub_engine_shader_sha256", "")
    meta = {
        "counts_as_pass": False,
        "note": "STUB RUN - NEVER COUNTS AS A PASS",
        "command": "stub",
        "commit": commit,
        "engine_js_sha256": eng_js_sha,
        "gpu_vendor": gpu.get("vendor"),
        "gpu_architecture": gpu.get("architecture"),
        "driver": driver,
        "chrome": chrome,
    }
    for r in small_checks:
        sh_key = f"t{r.test}"
        extra: dict[str, Any] = {}
        if r.test == "3":
            sh_hash = t3_sha
            extra["shader_hashes"] = t3_hashes
        else:
            sh_hash = resp.get("small", {}).get(sh_key, {}).get("shader_sha256", "")
        seed_val: int | str = planned_seed(int(re.match(r"\d+", r.test).group(0)))
        if r.test == "1":
            seed_val = int(plan["t1_secret_seed"])
            extra["inputs"] = {"t1_secret_seed": int(plan["t1_secret_seed"])}
        _emit_and_save(f"stub_t{r.test}", {
            **meta,
            "test": r.test,
            "name": r.name,
            "seed": seed_val,
            "shader_sha256": sh_hash,
            "limit": r.limit,
            "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
            "expected": "PASS",
            **extra,
        })
    _emit_and_save("stub_t3_mutants", {
        **meta,
        "test": "3",
        "name": "Test 3 shader-injection wrong versions",
        "seed": planned_seed(3),
        "shader_sha256": t3_sha,
        "name_errors": t3_name_errs,
        "results": t3_mut_checks,
        "status": "PASS" if t3_muts_ok else "FAIL",
        "expected": "all mutants FAIL",
    })
    for tk in ("t2", "t6", "t7", "t10", "t11a"):
        t_num = int(re.match(r"\d+", tk[1:]).group(0))
        items = stub_mut_checks[tk]
        tk_ok = (not stub_mut_name_errs[tk]) and all(m["ok"] for m in items)
        _emit_and_save(f"stub_{tk}_mutants", {
            **meta,
            "test": tk[1:],
            "name": f"Test {tk[1:]} Chrome stub wrong versions",
            "seed": planned_seed(t_num),
            "shader_sha256": resp.get("small", {}).get(tk, {}).get("shader_sha256", ""),
            "name_errors": stub_mut_name_errs[tk],
            "results": items,
            "status": "PASS" if tk_ok else "FAIL",
            "expected": "all mutants FAIL",
        })
    _emit_and_save("stub_harness_mutants", {
        **meta,
        "test": "harness_scopes",
        "name": "Harness 3-error-scope check (point 8)",
        "seed": 0,
        "shader_sha256": stub_eng_sha,
        "name_errors": harness_name_errs,
        "results": harness_mut_checks,
        "status": "PASS" if harness_muts_ok else "FAIL",
        "expected": "all mutants FAIL",
    })
    _emit_and_save("stub_t17", {
        **meta,
        "test": "17_stub",
        "name": "Stub job size/order checks (NOT Test 17 itself)",
        "seed": planned_seed(17),
        "shader_sha256": stub_eng_sha,
        "name_errors": t17_name_errs,
        "results": t17_checks,
        "status": "PASS" if t17_all_ok else "FAIL",
        "expected": "right PASS, mutants FAIL",
    })
    _emit_and_save("stub_t22", {
        **meta,
        "test": "22",
        "name": "Refusals, error scopes, and 0xDEADBEEF filler",
        "seed": planned_seed(22),
        "shader_sha256": stub_eng_sha,
        "right_pass": t22_ok,
        "right_name_errors": t22_right_name_errs,
        "right_failures": t22r.get("failures", []),
        "right_cases": t22r.get("cases", []),
        "mutant_name_errors": t22_mut_name_errs,
        "mutants": t22_mut_checks,
        "status": "PASS" if t22_all_ok else "FAIL",
        "expected": "right PASS, mutants FAIL",
    })
    return 0 if all_ok else 1


def _write_lock_csv_atomic(rows: list[tuple[str, str]]) -> None:
    LOCK_CSV.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = LOCK_CSV.parent / f".LOCK.csv.tmp.{os.getpid()}.{secrets.token_hex(6)}"
    try:
        with open(tmp_path, "w", newline="\n", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "sha256"])
            for rel, h in rows:
                w.writerow([rel, h])
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, LOCK_CSV)
    finally:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass


def cmd_lock(level: str) -> int:
    if level == "1":
        files, missing = _collect_lock1_files()
        if missing:
            print(f"lock 1 refused: missing required file(s): {', '.join(missing)}", file=sys.stderr)
            return 1
        rows = [(p.relative_to(REPO_ROOT).as_posix(), sha256_file(p)) for p in files]
        _write_lock_csv_atomic(rows)
        print(f"lock 1 wrote {len(rows)} entries to {LOCK_CSV.relative_to(REPO_ROOT)}")
        return 0
    if level == "2":
        if not LOCK_CSV.exists():
            print("lock 2 refused: missing tests/LOCK.csv", file=sys.stderr)
            return 1
        existing = _read_lock_csv()
        # E4: lock 2 refuses if LOCK.csv lacks any file of lock 1, or any lock 1 file changed/missing, or any lock 2 file is missing
        lock1_files, lock1_missing_disk = _collect_lock1_files()
        if lock1_missing_disk:
            print(f"lock 2 refused: missing lock 1 file(s): {', '.join(lock1_missing_disk)}", file=sys.stderr)
            return 1
        req_lock1_rels = sorted(set(REQUIRED_LOCK1_FILES) | {p.relative_to(REPO_ROOT).as_posix() for p in lock1_files})
        missing_in_csv = [rel for rel in req_lock1_rels if rel not in existing]
        if missing_in_csv:
            print(f"lock 2 refused: LOCK.csv missing lock 1 entry/entries: {', '.join(missing_in_csv)}", file=sys.stderr)
            return 1
        for rel, h in existing.items():
            p = REPO_ROOT / rel
            if not p.is_file() or sha256_file(p) != h:
                print(f"lock 2 refused: locked file changed or missing: {rel}", file=sys.stderr)
                return 1
        extras, lock2_missing = _collect_lock2_extra_files()
        if lock2_missing:
            print(f"lock 2 refused: missing lock 2 file(s): {', '.join(lock2_missing)}", file=sys.stderr)
            return 1
        updated = dict(existing)
        for p in extras:
            rel = p.relative_to(REPO_ROOT).as_posix()
            updated[rel] = sha256_file(p)
        _write_lock_csv_atomic([(rel, updated[rel]) for rel in sorted(updated)])
        print(f"lock 2 updated {LOCK_CSV.relative_to(REPO_ROOT)} to {len(updated)} entries")
        return 0
    print("usage: run.py lock <1|2>", file=sys.stderr)
    return 1


def cmd_copy(dest_str: str) -> int:
    _verify_lock_and_copy()
    dest = Path(dest_str).resolve()
    items = [
        "engine", "tests", "geant4-reference/tables/water.csv",
        "environment.yml", "package.json", "package-lock.json",
        "tsconfig.json", ".gitattributes", "node_modules",
        "B1_TEST.md", "METHODOLOGY.md",
    ]
    if (REPO_ROOT / ".git").exists():
        check_paths = [i for i in items if i != "node_modules" and (REPO_ROOT / i).exists()]
        r = _git("status", "--porcelain", "--", *check_paths)
        if r.returncode != 0 or r.stdout.strip():
            print(f"copy refused: uncommitted changes:\n{r.stdout}", file=sys.stderr)
            return 1
    if dest.exists():
        print(f"copy refused: destination already exists: {dest}", file=sys.stderr)
        return 1
    dest.mkdir(parents=True)
    commit = _current_commit()
    copied_files: list[Path] = []
    missing_items = [item for item in items if not (REPO_ROOT / item).exists()]
    if missing_items:
        shutil.rmtree(dest, ignore_errors=True)
        print(f"copy refused: missing required item(s): {', '.join(missing_items)}", file=sys.stderr)
        return 1
    for item in items:
        src = REPO_ROOT / item
        dst = dest / item
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            for p in dst.rglob("*"):
                if p.is_file() and "__pycache__" not in p.parts:
                    copied_files.append(p)
        else:
            shutil.copy2(src, dst)
            copied_files.append(dst)
    lines = [f"commit:{commit}"]
    for p in sorted(copied_files):
        rel = p.relative_to(dest).as_posix()
        lines.append(f"{sha256_file(p)}  {rel}")
    (dest / "commit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"copied {len(copied_files)} files to {dest} (commit {commit})")
    return 0


def _run_small_suite(*, prefix: str = "small", only: list[str] | None = None, t1_seed_override: int | None = None) -> tuple[int, bool]:
    _verify_lock_and_copy()
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    exp_table = load_table()
    try:
        gpu_table = _load_engine_table_bin()
    except Exception as exc:
        _emit_and_save(f"{prefix}_ERROR", {
            "command": prefix, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "error": str(exc),
            "status": "FAIL",
        })
        return 1, False
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    mode = "small_one" if only is not None else "small"
    plan, bin_routes = _build_small_plan(mode, fn_wgsl, gpu_table, t1_seed_override=t1_seed_override, small_only=only)
    resp = _run_in_chrome(plan, timeout_s=600, binary_routes=bin_routes)
    chrome = resp.get("chrome")
    if not resp.get("ok") or not validate_chrome_version(chrome):
        _emit_and_save(f"{prefix}_ERROR", {
            "command": prefix, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "gpu": resp.get("gpu"),
            "chrome": chrome,
            "error": resp.get("error") or ("invalid/shortened Chrome version" if not validate_chrome_version(chrome) else None),
            "uncapturedError": resp.get("uncapturedError"),
            "scopeError": resp.get("scopeError"),
            "deviceLost": resp.get("deviceLost"),
            "externalViolation": resp.get("externalViolation"),
            "status": "FAIL",
        })
        return 1, False
    checks = _verify_small_results(resp, plan, exp_table, only=only)
    t3_passed = False
    t3_sha = resp.get("t3_shader_sha256")
    t3_hashes = resp.get("t3_shader_hashes", [])
    for r in checks:
        if r.test == "3":
            t3_passed = r.passed
        sh_key = f"t{r.test}"
        extra: dict[str, Any] = {}
        if r.test == "3":
            sh_hash = t3_sha
            extra["shader_hashes"] = t3_hashes
        else:
            sh_hash = resp.get("small", {}).get(sh_key, {}).get("shader_sha256", "")
        seed_val = int(plan["t1_secret_seed"]) if r.test == "1" else planned_seed(int(re.match(r"\d+", r.test).group(0)))
        inputs: dict[str, Any] = {}
        if r.test == "1":
            inputs["t1_secret_seed"] = int(plan["t1_secret_seed"])
        _emit_and_save(f"{prefix}_t{r.test}", {
            "command": prefix, "test": r.test, "name": r.name,
            "seed": seed_val, "shader_sha256": sh_hash,
            "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": chrome,
            "limit": r.limit, "measured": r.measured,
            "inputs": inputs,
            "status": "PASS" if r.passed else "FAIL",
            **extra,
        })
    return (0 if all(r.passed for r in checks) else 1), t3_passed


def cmd_small(*, prefix: str = "small", only: list[str] | None = None, t1_seed_override: int | None = None) -> int:
    rc, _ = _run_small_suite(prefix=prefix, only=only, t1_seed_override=t1_seed_override)
    return rc


def _mk_engine_spec_settings(command: str, seed: int, photons: int, j_size: int, **kw: Any) -> dict[str, Any]:
    validate_seed_allowed(seed, command)
    # Point 7: runNumber is drawn in the browser with crypto.getRandomValues, never in Python
    d: dict[str, Any] = {
        "seed": seed,
        "photons": photons,
        "photonsPerJob": kw.get("photonsPerJob", j_size),
        "startEnergy": kw.get("startEnergy", ELECTRON_MASS_KEV),
        "cutoff": kw.get("cutoff", 10.0),
        "beamSize": kw.get("beamSize", 10.0),
        "face": list(kw.get("face", (0.0, 0.0, 0.0))),
        "direction": list(kw.get("direction", (0.0, 0.0, 1.0))),
        "reverseJobs": kw.get("reverseJobs", False),
    }
    if "workgroupSize" in kw:
        d["workgroupSize"] = kw["workgroupSize"]
    if "firstPhoton" in kw:
        d["firstPhoton"] = kw["firstPhoton"]
    return d


def _build_engine_specs(
    command: str,
    tests_to_run: str,
    j_size: int,
    *,
    secret8: int | None = None,
    t18_params: tuple[float, tuple[float, float, float], tuple[float, float, float]] | None = None,
    seed_overrides: dict[str, int] | None = None,
) -> tuple[list[dict[str, Any]], int, tuple[float, tuple[float, float, float], tuple[float, float, float]], dict[str, Any] | None]:
    """Single source of truth for all engine test specs (shared by quick, big, full, and again)."""
    ov = seed_overrides or {}

    def mk_s(seed: int, photons: int, **kw: Any) -> dict[str, Any]:
        return _mk_engine_spec_settings(command, seed, photons, j_size, **kw)

    s8 = secret8 if secret8 is not None else _draw_secret8_seed()
    rand_e18, f18, d18 = t18_params if t18_params is not None else _draw_t18_params()
    specs: list[dict[str, Any]] = []
    fresh_spec: dict[str, Any] | None = None

    if tests_to_run in ("quick", "full"):
        s11 = ov.get("11b", planned_seed(11))
        s15 = ov.get("15", planned_seed(15))
        s16a = ov.get("16a", planned_seed(16, 0))
        s16b = ov.get("16b", planned_seed(16, 1))
        s16c = ov.get("16c", planned_seed(16, 2))
        s17 = ov.get("17", planned_seed(17))
        specs += [
            {"id": "8a", "settings": mk_s(s8, 1000, startEnergy=ELECTRON_MASS_KEV, beamSize=10.0)},
            {"id": "8b", "settings": mk_s(s8, 1000, startEnergy=30.0, beamSize=4.0)},
            {"id": "8c", "settings": mk_s(s8, 1000, startEnergy=511.0, beamSize=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)},
            {"id": "11b", "settings": mk_s(s11, 200_000, beamSize=0.0, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0))},
            {"id": "15b_e5", "skip_run_wrapper": True, "settings": mk_s(s15, 1000, startEnergy=5.0)},
            {"id": "15b_t5", "skip_run_wrapper": True, "custom_table": [5.0] * 512, "settings": mk_s(s15, 1000)},
            {"id": "15b_d12", "skip_run_wrapper": True, "settings": mk_s(s15, 1000, direction=(0.0, 0.0, 1.2))},
            {"id": "15c", "skip_run_wrapper": True, "settings": mk_s(s15, 20_000, startEnergy=511.0, firstPhoton=399_980_000)},
            {"id": "16a", "settings": mk_s(s16a, 200_000, face=(2.0, -1.0, 0.0))},
            {"id": "16b", "settings": mk_s(s16b, 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(1.9, -1.9, 0.0))},
            {"id": "16c", "settings": mk_s(s16c, 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(2.1, -2.1, 0.0))},
        ]
        n17 = 14_000_000 if tests_to_run == "full" else 1_000_000
        specs += [
            {"id": "17_J", "settings": mk_s(s17, n17, photonsPerJob=j_size)},
            {"id": "17_J2", "settings": mk_s(s17, n17, photonsPerJob=max(1, j_size // 2))},
            {"id": "17_65536", "settings": mk_s(s17, n17, photonsPerJob=65_536)},
        ]
        if tests_to_run == "full":
            specs.append({"id": "17_rev", "settings": mk_s(s17, n17, photonsPerJob=j_size, reverseJobs=True)})
            specs.append({"id": "17_wg32", "settings": mk_s(s17, n17, photonsPerJob=j_size, workgroupSize=32)})
            specs.append({"id": "17_wg128", "settings": mk_s(s17, n17, photonsPerJob=j_size, workgroupSize=128)})
            fresh_spec = {"id": "17_fresh", "settings": mk_s(s17, 14_000_000, photonsPerJob=j_size)}

    if tests_to_run in ("big", "full"):
        s9 = ov.get("9", planned_seed(9))
        s12 = ov.get("12", planned_seed(12))
        s13 = ov.get("13", planned_seed(13))
        s18 = ov.get("18", planned_seed(18))
        specs += [
            {"id": "9", "settings": mk_s(s9, 14_000_000)},
            {"id": "12", "settings": mk_s(s12, 14_000_000)},
            {"id": "13", "settings": mk_s(s13, 14_000_000, cutoff=100.0)},
            {"id": "18", "settings": mk_s(s18, 14_000_000, startEnergy=rand_e18, beamSize=0.0, face=f18, direction=d18)},
            {"id": "20_pz", "settings": mk_s(planned_seed(20, 0), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 0.0), direction=(0.0, 0.0, 1.0))},
            {"id": "20_nz", "settings": mk_s(planned_seed(20, 1), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 30.0), direction=(0.0, 0.0, -1.0))},
            {"id": "20_px", "settings": mk_s(planned_seed(20, 2), 14_000_000, beamSize=0.0, face=(-15.0, 0.0, 15.0), direction=(1.0, 0.0, 0.0))},
            {"id": "20_nx", "settings": mk_s(planned_seed(20, 3), 14_000_000, beamSize=0.0, face=(15.0, 0.0, 15.0), direction=(-1.0, 0.0, 0.0))},
            {"id": "20_py", "settings": mk_s(planned_seed(20, 4), 14_000_000, beamSize=0.0, face=(0.0, -15.0, 15.0), direction=(0.0, 1.0, 0.0))},
            {"id": "20_ny", "settings": mk_s(planned_seed(20, 5), 14_000_000, beamSize=0.0, face=(0.0, 15.0, 15.0), direction=(0.0, -1.0, 0.0))},
        ]

    return specs, s8, (rand_e18, f18, d18), fresh_spec


def _run_job_time_check(
    command: str,
    prefix: str,
    gpu_table: np.ndarray,
    layout: dict[str, int],
    fn_wgsl: str,
    eng_wgsl: str,
    exp_shader_sha: str,
    commit: str,
    eng_js_sha: str,
    driver: str,
    j_size: int,
) -> tuple[bool, dict[str, Any]]:
    jt_spec = {
        "id": "job_time",
        "settings": _mk_engine_spec_settings(command, planned_seed(9), j_size, j_size, photonsPerJob=j_size),
    }
    jt_plan = {
        "mode": "job_time",
        "table": gpu_table.tolist(),
        "table_sha256": table_sha256(gpu_table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "photons_per_job": j_size,
        "job_time_spec": jt_spec,
    }
    jt_resp = _run_in_chrome(jt_plan, timeout_s=300)
    chrome = jt_resp.get("chrome")
    jt_ok, jt_errs, jt_s, inv_res = judge_job_time_result(jt_spec, jt_resp, exp_shader_sha)
    if not validate_chrome_version(chrome):
        jt_ok = False
        jt_errs.append(f"invalid/shortened Chrome version: {chrome!r}")
    _emit_and_save(f"{prefix}_job_time", {
        "command": command,
        "test": "job_time",
        "name": "Single job timing (section 7.5)",
        "seed": planned_seed(9),
        "shader_sha256": exp_shader_sha,
        "commit": commit,
        "engine_js_sha256": eng_js_sha,
        "gpu": jt_resp.get("gpu"),
        "driver": driver,
        "chrome": chrome,
        "photons_per_job": j_size,
        "job_time_s": jt_s if math.isfinite(jt_s) else None,
        "limit": "1 job of photons_per_job, job_time_s <= 0.5, settings/hash/9.2 exact",
        "measured": f"{jt_s:.4f}s" if (math.isfinite(jt_s) and jt_ok) else "; ".join(jt_errs),
        "errors": jt_errs,
        "status": "PASS" if jt_ok else "FAIL",
    })
    if inv_res is not None:
        _emit_and_save(f"{prefix}_t{inv_res.test}", {
            "command": command,
            "test": inv_res.test,
            "name": inv_res.name,
            "seed": planned_seed(9),
            "shader_sha256": exp_shader_sha,
            "commit": commit,
            "engine_js_sha256": eng_js_sha,
            "gpu": jt_resp.get("gpu"),
            "driver": driver,
            "chrome": chrome,
            "limit": inv_res.limit,
            "measured": inv_res.measured,
            "inputs": {"settings": jt_spec["settings"], "suite": command},
            "status": "PASS" if inv_res.passed else "FAIL",
        })
    return jt_ok, jt_resp


def _run_engine_suite(tests_to_run: str) -> int:
    """Shared implementation for quick, big, and full."""
    _verify_lock_and_copy()
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    exp_table = load_table()
    try:
        gpu_table = _load_engine_table_bin()
    except Exception as exc:
        _emit_and_save(f"{tests_to_run}_ERROR", {
            "command": tests_to_run, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "error": str(exc),
            "status": "FAIL",
        })
        return 1
    eng_wgsl_path = REPO_ROOT / "engine" / "engine.wgsl"
    fn_wgsl_path = REPO_ROOT / "engine" / "functions.wgsl"
    if not eng_wgsl_path.exists() or not fn_wgsl_path.exists():
        print("Missing engine/functions.wgsl or engine/engine.wgsl", file=sys.stderr)
        return 1
    eng_wgsl = eng_wgsl_path.read_text(encoding="utf-8")
    fn_wgsl = fn_wgsl_path.read_text(encoding="utf-8")
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    results: list[tuple[CheckResult, int, dict[str, Any]]] = []  # (CheckResult, seed, inputs)
    # Static checks
    results.append((check_engine_wgsl_checks(eng_wgsl), 0, {}))
    results.append((check_engine_constants(REPO_ROOT / "engine"), 0, {}))

    if tests_to_run in ("quick", "full"):
        rc_small, t3_passed = _run_small_suite(prefix="small")
        # Point 26 (section 9.3 test 3): if test 3 fails, NO engine run starts, end with FAIL and error code!
        if not t3_passed:
            _emit_and_save(f"{tests_to_run}_t3_abort", {
                "command": tests_to_run, "test": "3", "name": "Test 3 failed - engine runs refused",
                "seed": planned_seed(3), "shader_sha256": exp_shader_sha,
                "commit": commit, "engine_js_sha256": eng_js_sha, "driver": driver,
                "limit": "test 3 PASS required before any engine run",
                "measured": "test 3 FAIL; no engine run started",
                "status": "FAIL",
            })
            return 1
        if rc_small != 0:
            results.append((CheckResult("small", "small suite", False, "PASS", "FAIL", "PASS"), 0, {}))

    # Section 7.5: `big` first measures one job, waiting for onSubmittedWorkDone()
    if tests_to_run == "big":
        jt_ok, _ = _run_job_time_check(
            "big", "big", gpu_table, layout, fn_wgsl, eng_wgsl,
            exp_shader_sha, commit, eng_js_sha, driver, j_size,
        )
        if not jt_ok:
            return 1

    specs, secret8, (rand_e18, f18, d18), fresh_spec = _build_engine_specs(tests_to_run, tests_to_run, j_size)

    plan = {
        "mode": "engine",
        "table": gpu_table.tolist(),
        "table_sha256": table_sha256(gpu_table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "engine_runs": specs,
    }
    resp = _run_in_chrome(plan, timeout_s=_compute_timeout_s(specs, j_size, min_s=600))
    chrome = resp.get("chrome")
    if not resp.get("ok") or not validate_chrome_version(chrome):
        _emit_and_save(f"{tests_to_run}_ERROR", {
            "command": tests_to_run, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "shader_sha256": exp_shader_sha,
            "gpu": resp.get("gpu"), "chrome": chrome,
            "error": resp.get("error") or ("invalid/shortened Chrome version" if not validate_chrome_version(chrome) else None),
            "uncapturedError": resp.get("uncapturedError"),
            "scopeError": resp.get("scopeError"),
            "deviceLost": resp.get("deviceLost"),
            "externalViolation": resp.get("externalViolation"),
            "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    spec_map = {sp["id"]: sp for sp in specs}

    # Section 9.1: check presence, shader hash, jobs/workgroups, and settings BEFORE any dose is read!
    for sp in specs:
        sid = sp["id"]
        m_errs = verify_engine_run_meta(sp, eng.get(sid), exp_shader_sha)
        if m_errs:
            results.append((CheckResult(f"meta_{sid}", f"run metadata ({sid})", False, "presence, shader hash, jobs, settings", "; ".join(m_errs), "0 errors"), int(sp["settings"]["seed"]), {"settings": sp["settings"], "suite": tests_to_run}))
            continue
        data = eng[sid]
        try:
            ro = decode_run_output_b64(data["result_b64"], data["record_b64"], bool(data.get("fillerFound")))
        except Exception as exc:
            results.append((CheckResult(f"meta_{sid}", f"run decode ({sid})", False, "valid buffers", f"decode_error:{type(exc).__name__}", "valid"), int(sp["settings"]["seed"]), {"settings": sp["settings"], "suite": tests_to_run}))
            continue
        # Point 31: verify BigInt counters_text from harness matches raw words
        ct_errs = check_counters_text_match(data.get("counters_text"), ro.counters)
        if ct_errs:
            results.append((CheckResult(f"meta_{sid}", f"counters text ({sid})", False, "1112 BigInt text counters match raw words", "; ".join(ct_errs), "0 errors"), int(sp["settings"]["seed"]), {"settings": sp["settings"], "suite": tests_to_run}))
            continue
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            rs = spec_to_run_settings(sp, run_number_override=int(data["requested_run_number"]))
            results.append((check_run_invariants(ro, rs, label=f"14_{sid}"), rs.seed, {"settings": sp["settings"], "suite": tests_to_run}))

    # Section 9.3 Test 17 full: fresh Chrome start with a new profile
    if fresh_spec is not None:
        fresh_plan = {
            "mode": "engine",
            "table": gpu_table.tolist(),
            "table_sha256": table_sha256(gpu_table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "engine_wgsl": eng_wgsl,
            "shaders": {},
            "engine_runs": [fresh_spec],
        }
        fresh_resp = _run_in_chrome(fresh_plan, timeout_s=_compute_timeout_s([fresh_spec], j_size, min_s=600))
        if not fresh_resp.get("ok") or not validate_chrome_version(fresh_resp.get("chrome")):
            results.append((CheckResult("14_17_fresh", "fresh Chrome profile run", False, "ok", str(fresh_resp.get("error") or fresh_resp.get("scopeError") or fresh_resp.get("externalViolation") or "invalid Chrome version"), "ok"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
        else:
            fd = fresh_resp.get("engine", {}).get("17_fresh")
            fm_errs = verify_engine_run_meta(fresh_spec, fd, exp_shader_sha)
            if fm_errs:
                results.append((CheckResult("meta_17_fresh", "run metadata (17_fresh)", False, "presence, shader hash, jobs, settings", "; ".join(fm_errs), "0 errors"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
            else:
                try:
                    fro = decode_run_output_b64(fd["result_b64"], fd["record_b64"], bool(fd.get("fillerFound")))
                    fct_errs = check_counters_text_match(fd.get("counters_text"), fro.counters)
                except Exception as exc:
                    fro = None
                    fct_errs = [f"decode_error:{type(exc).__name__}"]
                if fro is None or fct_errs:
                    results.append((CheckResult("meta_17_fresh", "counters text (17_fresh)", False, "valid buffers and 1112 BigInt text counters", "; ".join(fct_errs), "0 errors"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
                else:
                    decoded["17_fresh"] = fro
                    results.append((check_run_invariants(fro, spec_to_run_settings(fresh_spec, run_number_override=int(fd["requested_run_number"])), label="14_17_fresh"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))

    # Evaluate planned tests (missing -> FAIL, never silently skipped!)
    if tests_to_run in ("quick", "full"):
        for sid in ("8a", "8b", "8c"):
            st = spec_map[sid]["settings"]
            if sid not in decoded:
                results.append((CheckResult(sid, "Photon by photon", False, "valid run", "missing or invalid run", "PASS"), secret8, {"secret8": secret8, "settings": st}))
            else:
                rs = spec_to_run_settings(spec_map[sid])
                ref, dbg = simulate(rs, exp_table, mode="f64", record_step1_debug=True)
                results.append((check_test8_record(decoded[sid], ref, dbg, label=sid), secret8, {"secret8": secret8, "settings": st}))

        if "11b" not in decoded:
            results.append((CheckResult("11b", "Direction (engine)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(11), {}))
        else:
            results.append((check_test11b_engine(decoded["11b"], tuple(spec_map["11b"]["settings"]["direction"])), planned_seed(11), {}))

        if not all(k in decoded for k in ("15b_e5", "15b_t5", "15b_d12")):
            results.append((CheckResult("15b", "Error counters (engine)", False, "all 3 runs", "missing or invalid run", "PASS"), planned_seed(15), {}))
        else:
            results.append((check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"]), planned_seed(15), {}))

        if "15c" not in decoded:
            results.append((CheckResult("15c", "High photon numbers", False, "valid run", "missing or invalid run", "PASS"), planned_seed(15), {"firstPhoton": 399_980_000}))
        else:
            rs15c = spec_to_run_settings(spec_map["15c"])
            ref15c = simulate(rs15c, exp_table, mode="f64")
            results.append((check_test15c_high_photon(decoded["15c"], ref15c), planned_seed(15), {"firstPhoton": 399_980_000}))

        if "16a" not in decoded:
            results.append((CheckResult("16a", "Axes (200k shifted)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 0), {}))
            results.append((CheckResult("16d", "Axes (vs 64-bit Python)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 0), {}))
        else:
            results.append((check_test16a_axes(decoded["16a"]), planned_seed(16, 0), {}))
            rs16a = spec_to_run_settings(spec_map["16a"])
            ref16a = simulate(rs16a, exp_table, mode="f64")
            results.append((check_test16d_vs_f64(decoded["16a"], ref16a), planned_seed(16, 0), {}))

        if "16b" not in decoded:
            results.append((CheckResult("16b", "Axes (30 keV point 1.9, -1.9)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 1), {}))
        else:
            results.append((check_test16b_point(decoded["16b"]), planned_seed(16, 1), {}))

        if "16c" not in decoded:
            results.append((CheckResult("16c", "Axes (30 keV point 2.1, -2.1)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 2), {}))
        else:
            results.append((check_test16c_point(decoded["16c"]), planned_seed(16, 2), {}))

        t17_lbl = "17f" if tests_to_run == "full" else "17s"
        req17 = ["17_J", "17_J2", "17_65536"] + (["17_rev", "17_fresh"] if tests_to_run == "full" else [])
        if not all(k in decoded for k in req17):
            miss = [k for k in req17 if k not in decoded]
            results.append((CheckResult(t17_lbl, "Same bits", False, "all runs present", f"missing: {miss}", "PASS"), planned_seed(17), {}))
        else:
            others = [(k, decoded[k]) for k in req17[1:]]
            results.append((check_test17_same_bits(decoded["17_J"], others, label=t17_lbl), planned_seed(17), {}))

        # Section 9.3 Test 17: workgroup size 32 and 128 reported apart (NOT pass or fail)
        if tests_to_run == "full":
            wg_info: dict[str, Any] = {}
            for wk in ("17_wg32", "17_wg128"):
                if "17_J" in decoded and wk in decoded:
                    wr = check_test17_same_bits(decoded["17_J"], [(wk, decoded[wk])], label=wk)
                    wg_info[wk] = {"identical": wr.passed, "note": wr.measured}
                else:
                    wg_info[wk] = {"identical": None, "note": "missing run"}
            _emit_and_save("full_t17_wg_info", {
                "command": "full",
                "test": "17_wg_info",
                "name": "Workgroup size 32 and 128 (info only, NOT pass/fail)",
                "seed": planned_seed(17),
                "shader_sha256": exp_shader_sha,
                "commit": commit,
                "engine_js_sha256": eng_js_sha,
                "gpu": resp.get("gpu"),
                "driver": driver,
                "chrome": resp.get("chrome"),
                "info": wg_info,
                "status": "INFO",
            })

    if tests_to_run in ("big", "full"):
        if "9" not in decoded:
            results.append((CheckResult("9", "Photons without a hit", False, "valid run", "missing or invalid run", "PASS"), planned_seed(9), {}))
        else:
            if decoded["9"].photons <= 0:
                r9 = CheckResult("9", "Photons without a hit", False, "chi2<82.0; share_rel<=0.55%; bin_diff<=100", f"photons={decoded['9'].photons}", "photons>0 and all within limits")
            else:
                rs9 = RunSettings(seed=planned_seed(9), photons=14_000_000)
                ref9 = simulate(rs9, exp_table, mode="f64", chunk_size=1_000_000)
                r9 = check_test9_no_hit(decoded["9"], ref9)
            results.append((r9, planned_seed(9), {}))
            _emit_and_save("test9_counters", {
                "command": tests_to_run, "test": "9", "seed": planned_seed(9),
                "photons": 14_000_000, "commit": commit, "driver": driver,
                "shader_sha256": exp_shader_sha,
                "gpu": resp.get("gpu"), "chrome": resp.get("chrome"),
                "engine_js_sha256": eng_js_sha,
                "counters": [str(int(c)) for c in decoded["9"].counters],
                "status": "PASS" if r9.passed else "FAIL",
            })

        if "12" not in decoded:
            results.append((CheckResult("12", "Hit counts", False, "valid run", "missing or invalid run", "PASS"), planned_seed(12), {}))
        else:
            results.append((check_test12_hits(decoded["12"]), planned_seed(12), {}))

        if "13" not in decoded:
            results.append((CheckResult("13", "Cutoff", False, "valid run", "missing or invalid run", "PASS"), planned_seed(13), {}))
        else:
            results.append((check_test13_cutoff(decoded["13"]), planned_seed(13), {}))

        t18_inputs = {"startEnergy": rand_e18, "face": list(f18), "direction": list(d18)}
        if "18" not in decoded:
            results.append((CheckResult("18", "Random beam", False, "valid run", "missing or invalid run", "PASS"), planned_seed(18), t18_inputs))
        else:
            rs18 = spec_to_run_settings(spec_map["18"])
            results.append((check_test18_random_beam(decoded["18"], rs18, exp_table), planned_seed(18), t18_inputs))

        req20 = ["20_pz", "20_nz", "20_px", "20_nx", "20_py", "20_ny"]
        if not all(k in decoded for k in req20):
            miss20 = [k for k in req20 if k not in decoded]
            results.append((CheckResult("20", "Six axes", False, "6 runs", f"missing: {miss20}", "PASS"), planned_seed(20, 0), {}))
        else:
            results.append((check_test20_six_axes([decoded[k] for k in req20]), planned_seed(20, 0), {}))

    if tests_to_run in ("quick", "full"):
        t22_plan = {
            "mode": "t22",
            "table": gpu_table.tolist(),
            "table_sha256": table_sha256(gpu_table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "shaders": {},
        }
        t22_resp = _run_in_chrome(t22_plan, timeout_s=300)
        t22r = t22_resp.get("t22_right", {})
        t22_ok = bool(t22_resp.get("ok")) and bool(t22r.get("pass")) and validate_chrome_version(t22_resp.get("chrome"))
        results.append((CheckResult(
            "22", "Refusals", t22_ok,
            "all refusals and 3 error scopes enforced",
            "OK" if t22_ok else str(t22r.get("failures") or t22_resp.get("error") or t22_resp.get("scopeError") or "invalid Chrome version"),
            "0 failures",
        ), planned_seed(22), {}))

    for r, r_seed, r_inputs in results:
        extra_fields: dict[str, Any] = {}
        if r.test == "constants" and isinstance(r.details, dict):
            extra_fields["page_ts_unsourced_numbers"] = r.details.get("page_ts_unsourced_numbers", [])
        _emit_and_save(f"{tests_to_run}_t{r.test}", {
            "command": tests_to_run,
            "test": r.test,
            "name": r.name,
            "seed": r_seed,
            "shader_sha256": exp_shader_sha,
            "commit": commit,
            "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"),
            "driver": driver,
            "chrome": resp.get("chrome"),
            "limit": r.limit,
            "measured": r.measured,
            "inputs": r_inputs,
            **extra_fields,
            "status": "PASS" if r.passed else "FAIL",
        })
    return 0 if all(r.passed for r, _, _ in results) else 1


def _run_single_engine_again(test_id: str, seed: int, inputs: dict[str, Any], *, prefix: str) -> int:
    """Run one engine test (or Test 22 / job_time / meta_* / 14_*) for `again` using the shared spec builder."""
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    exp_table = load_table()
    try:
        gpu_table = _load_engine_table_bin()
    except Exception as exc:
        _emit_and_save(f"{prefix}_t{test_id}_ERROR", {
            "command": prefix, "test": test_id, "seed": seed,
            "commit": commit, "driver": driver, "engine_js_sha256": eng_js_sha,
            "error": str(exc), "status": "FAIL",
        })
        return 1
    eng_wgsl = (REPO_ROOT / "engine" / "engine.wgsl").read_text(encoding="utf-8")
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    if test_id == "15_static":
        r = check_engine_wgsl_checks(eng_wgsl)
        _emit_and_save(f"{prefix}_t{test_id}", {
            "command": prefix, "test": test_id, "name": r.name, "seed": 0,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "driver": driver, "limit": r.limit, "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
        })
        return 0 if r.passed else 1
    if test_id == "constants":
        r = check_engine_constants(REPO_ROOT / "engine")
        _emit_and_save(f"{prefix}_t{test_id}", {
            "command": prefix, "test": test_id, "name": r.name, "seed": 0,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "driver": driver, "limit": r.limit, "measured": r.measured,
            "page_ts_unsourced_numbers": (r.details or {}).get("page_ts_unsourced_numbers", []),
            "status": "PASS" if r.passed else "FAIL",
        })
        return 0 if r.passed else 1
    if test_id == "job_time":
        jt_ok, _ = _run_job_time_check(
            prefix, prefix, gpu_table, layout, fn_wgsl, eng_wgsl,
            exp_shader_sha, commit, eng_js_sha, driver, j_size,
        )
        return 0 if jt_ok else 1
    if test_id == "22":
        t22_resp = _run_in_chrome({
            "mode": "t22", "table": gpu_table.tolist(), "table_sha256": table_sha256(gpu_table),
            "layout": layout, "functions_wgsl": fn_wgsl, "shaders": {},
        }, timeout_s=300)
        t22r = t22_resp.get("t22_right", {})
        ok = bool(t22_resp.get("ok")) and bool(t22r.get("pass")) and validate_chrome_version(t22_resp.get("chrome"))
        _emit_and_save(f"{prefix}_t22", {
            "command": prefix, "test": "22", "name": "Refusals", "seed": seed,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": t22_resp.get("gpu"), "driver": driver, "chrome": t22_resp.get("chrome"),
            "limit": "all refusals and 3 error scopes enforced",
            "measured": "OK" if ok else str(t22r.get("failures") or t22_resp.get("error") or t22_resp.get("scopeError") or t22_resp.get("externalViolation") or "invalid Chrome version"),
            "status": "PASS" if ok else "FAIL",
        })
        return 0 if ok else 1

    # Single source of truth: pull specs from _build_engine_specs!
    suite_kind = str(inputs.get("suite") or ("full" if test_id == "17f" else ("quick" if test_id == "17s" else "full")))
    s8_val = int(inputs.get("secret8", seed)) if test_id in ("8", "8a", "8b", "8c", "14_8a", "14_8b", "14_8c", "meta_8a", "meta_8b", "meta_8c") else None
    t18_val: tuple[float, tuple[float, float, float], tuple[float, float, float]] | None = None
    if test_id == "18" or (test_id in ("14_18", "meta_18") and all(k in inputs for k in ("startEnergy", "face", "direction"))):
        if not all(k in inputs for k in ("startEnergy", "face", "direction")):
            raise RuntimeError("again test 18 requires saved startEnergy, face, and direction in result file")
        t18_val = (float(inputs["startEnergy"]), tuple(inputs["face"]), tuple(inputs["direction"]))
    elif test_id.startswith(("14_", "meta_")) and isinstance(inputs.get("settings"), dict):
        st_in = inputs["settings"]
        if test_id.endswith("_18"):
            t18_val = (float(st_in["startEnergy"]), tuple(st_in["face"]), tuple(st_in["direction"]))
        elif test_id.endswith(("_8a", "_8b", "_8c")):
            s8_val = int(st_in["seed"])
    else:
        t18_val = (ELECTRON_MASS_KEV, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))

    seed_ov: dict[str, int] = {}
    if test_id in ("9", "11b", "12", "13", "18"):
        seed_ov[test_id] = seed
    elif test_id in ("15b", "15c"):
        seed_ov["15"] = seed
    elif test_id in ("16a", "16d"):
        seed_ov["16a"] = seed
    elif test_id == "16b":
        seed_ov["16b"] = seed
    elif test_id == "16c":
        seed_ov["16c"] = seed
    elif test_id in ("17s", "17f"):
        seed_ov["17"] = seed

    all_specs, _, _, fresh_spec_all = _build_engine_specs(
        "again", suite_kind, j_size, secret8=s8_val, t18_params=t18_val, seed_overrides=seed_ov,
    )
    if fresh_spec_all is None and test_id in ("14_17_fresh", "meta_17_fresh", "17f"):
        _, _, _, fresh_spec_all = _build_engine_specs(
            "again", "full", j_size, secret8=s8_val, t18_params=t18_val, seed_overrides=seed_ov,
        )
    spec_by_id = {sp["id"]: sp for sp in all_specs}
    if fresh_spec_all is not None:
        spec_by_id["17_fresh"] = fresh_spec_all

    specs: list[dict[str, Any]] = []
    fresh_spec: dict[str, Any] | None = None
    if test_id.startswith("14_") or test_id.startswith("meta_"):
        sub_id = test_id[3:] if test_id.startswith("14_") else test_id[5:]
        base_sp = spec_by_id.get(sub_id)
        if base_sp is None:
            full_specs, _, _, full_fresh = _build_engine_specs(
                "again", "full", j_size, secret8=s8_val, t18_params=t18_val, seed_overrides=seed_ov,
            )
            full_map = {sp["id"]: sp for sp in full_specs}
            if full_fresh is not None:
                full_map["17_fresh"] = full_fresh
            base_sp = full_map.get(sub_id)
        if base_sp is None:
            raise RuntimeError(f"Unsupported run id for again: {test_id!r}")
        sp_copy = dict(base_sp)
        if isinstance(inputs.get("settings"), dict):
            merged_st = dict(base_sp["settings"])
            for k, v in inputs["settings"].items():
                if k != "runNumber":
                    merged_st[k] = v
            validate_seed_allowed(int(merged_st["seed"]), "again")
            sp_copy["settings"] = merged_st
        specs = [sp_copy]
    elif test_id in ("8", "8a", "8b", "8c"):
        ids = ["8a", "8b", "8c"] if test_id == "8" else [test_id]
        specs = [spec_by_id[i] for i in ids]
    elif test_id in ("9", "11b", "12", "13", "15c", "16b", "16c", "18"):
        specs = [spec_by_id[test_id]]
    elif test_id == "15b":
        specs = [spec_by_id["15b_e5"], spec_by_id["15b_t5"], spec_by_id["15b_d12"]]
    elif test_id in ("16a", "16d"):
        specs = [spec_by_id["16a"]]
    elif test_id == "17s":
        specs = [spec_by_id["17_J"], spec_by_id["17_J2"], spec_by_id["17_65536"]]
    elif test_id == "17f":
        specs = [spec_by_id["17_J"], spec_by_id["17_J2"], spec_by_id["17_65536"], spec_by_id["17_rev"]]
        fresh_spec = spec_by_id["17_fresh"]
    elif test_id == "20":
        specs = [spec_by_id[k] for k in ("20_pz", "20_nz", "20_px", "20_nx", "20_py", "20_ny")]
    else:
        raise RuntimeError(f"Unsupported test id for again: {test_id!r}")

    plan = {
        "mode": "engine",
        "table": gpu_table.tolist(),
        "table_sha256": table_sha256(gpu_table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "engine_runs": specs,
    }
    resp = _run_in_chrome(plan, timeout_s=_compute_timeout_s(specs, j_size, min_s=600))
    chrome = resp.get("chrome")
    if not resp.get("ok") or not validate_chrome_version(chrome):
        _emit_and_save(f"{prefix}_t{test_id}_ERROR", {
            "command": prefix, "test": test_id, "seed": seed, "inputs": inputs,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": chrome,
            "error": resp.get("error") or ("invalid/shortened Chrome version" if not validate_chrome_version(chrome) else None),
            "scopeError": resp.get("scopeError"),
            "externalViolation": resp.get("externalViolation"),
            "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    checks: list[CheckResult] = []
    for sp in specs:
        sid = sp["id"]
        m_errs = verify_engine_run_meta(sp, eng.get(sid), exp_shader_sha)
        if m_errs:
            checks.append(CheckResult(test_id, f"metadata ({sid})", False, "valid run", "; ".join(m_errs), "0 errors"))
            continue
        d = eng[sid]
        try:
            ro = decode_run_output_b64(d["result_b64"], d["record_b64"], bool(d.get("fillerFound")))
        except Exception as exc:
            checks.append(CheckResult(test_id, f"decode ({sid})", False, "valid buffers", f"decode_error:{type(exc).__name__}", "valid"))
            continue
        ct_errs = check_counters_text_match(d.get("counters_text"), ro.counters)
        if ct_errs:
            checks.append(CheckResult(test_id, f"counters_text ({sid})", False, "1112 BigInt text counters match raw words", "; ".join(ct_errs), "0 errors"))
            continue
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            checks.append(check_run_invariants(ro, spec_to_run_settings(sp, run_number_override=int(d["requested_run_number"])), label=f"14_{sid}"))

    # 17f: also run fresh Chrome profile just like `full`
    if fresh_spec is not None:
        fresh_plan = {
            "mode": "engine",
            "table": gpu_table.tolist(),
            "table_sha256": table_sha256(gpu_table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "engine_wgsl": eng_wgsl,
            "shaders": {},
            "engine_runs": [fresh_spec],
        }
        fresh_resp = _run_in_chrome(fresh_plan, timeout_s=_compute_timeout_s([fresh_spec], j_size, min_s=600))
        if not fresh_resp.get("ok") or not validate_chrome_version(fresh_resp.get("chrome")):
            checks.append(CheckResult("14_17_fresh", "fresh Chrome profile run", False, "ok", str(fresh_resp.get("error") or fresh_resp.get("scopeError") or fresh_resp.get("externalViolation") or "invalid Chrome version"), "ok"))
        else:
            fd = fresh_resp.get("engine", {}).get("17_fresh")
            fm_errs = verify_engine_run_meta(fresh_spec, fd, exp_shader_sha)
            if fm_errs:
                checks.append(CheckResult("meta_17_fresh", "run metadata (17_fresh)", False, "valid run", "; ".join(fm_errs), "0 errors"))
            else:
                try:
                    fro = decode_run_output_b64(fd["result_b64"], fd["record_b64"], bool(fd.get("fillerFound")))
                    fct_errs = check_counters_text_match(fd.get("counters_text"), fro.counters)
                except Exception as exc:
                    fro = None
                    fct_errs = [f"decode_error:{type(exc).__name__}"]
                if fro is None or fct_errs:
                    checks.append(CheckResult("meta_17_fresh", "counters text (17_fresh)", False, "valid buffers and 1112 BigInt text counters", "; ".join(fct_errs), "0 errors"))
                else:
                    decoded["17_fresh"] = fro
                    checks.append(check_run_invariants(fro, spec_to_run_settings(fresh_spec, run_number_override=int(fd["requested_run_number"])), label="14_17_fresh"))

    req_ids = [sp["id"] for sp in specs] + ([fresh_spec["id"]] if fresh_spec is not None else [])
    if len(decoded) == len(req_ids):
        if test_id.startswith("14_") or test_id.startswith("meta_"):
            pass  # already verified by verify_engine_run_meta and check_run_invariants
        elif test_id in ("8", "8a", "8b", "8c"):
            for sp in specs:
                rs = spec_to_run_settings(sp)
                ref, dbg = simulate(rs, exp_table, mode="f64", record_step1_debug=True)
                checks.append(check_test8_record(decoded[sp["id"]], ref, dbg, label=sp["id"]))
        elif test_id == "9":
            if decoded["9"].photons <= 0:
                r9 = CheckResult("9", "Photons without a hit", False, "chi2<82.0; share_rel<=0.55%; bin_diff<=100", f"photons={decoded['9'].photons}", "photons>0 and all within limits")
            else:
                ref9 = simulate(RunSettings(seed=seed, photons=14_000_000), exp_table, mode="f64", chunk_size=1_000_000)
                r9 = check_test9_no_hit(decoded["9"], ref9)
            checks.append(r9)
            _emit_and_save("test9_counters", {
                "command": prefix, "test": "9", "seed": seed,
                "photons": 14_000_000, "commit": commit, "driver": driver,
                "shader_sha256": exp_shader_sha,
                "gpu": resp.get("gpu"), "chrome": chrome,
                "engine_js_sha256": eng_js_sha,
                "counters": [str(int(c)) for c in decoded["9"].counters],
                "status": "PASS" if r9.passed else "FAIL",
            })
        elif test_id == "11b":
            checks.append(check_test11b_engine(decoded["11b"], tuple(specs[0]["settings"]["direction"])))
        elif test_id == "12":
            checks.append(check_test12_hits(decoded["12"]))
        elif test_id == "13":
            checks.append(check_test13_cutoff(decoded["13"]))
        elif test_id == "15b":
            checks.append(check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"]))
        elif test_id == "15c":
            rs15c = spec_to_run_settings(specs[0])
            checks.append(check_test15c_high_photon(decoded["15c"], simulate(rs15c, exp_table, mode="f64")))
        elif test_id == "16a":
            checks.append(check_test16a_axes(decoded["16a"]))
        elif test_id == "16d":
            rs16a = spec_to_run_settings(specs[0])
            checks.append(check_test16d_vs_f64(decoded["16a"], simulate(rs16a, exp_table, mode="f64")))
        elif test_id == "16b":
            checks.append(check_test16b_point(decoded["16b"]))
        elif test_id == "16c":
            checks.append(check_test16c_point(decoded["16c"]))
        elif test_id == "17s":
            others = [(sp["id"], decoded[sp["id"]]) for sp in specs[1:]]
            checks.append(check_test17_same_bits(decoded["17_J"], others, label="17s"))
        elif test_id == "17f":
            others = [(sp["id"], decoded[sp["id"]]) for sp in specs[1:]] + [("17_fresh", decoded["17_fresh"])]
            checks.append(check_test17_same_bits(decoded["17_J"], others, label="17f"))
        elif test_id == "18":
            checks.append(check_test18_random_beam(decoded["18"], spec_to_run_settings(specs[0]), exp_table))
        elif test_id == "20":
            checks.append(check_test20_six_axes([decoded[sp["id"]] for sp in specs]))

    all_ok = len(checks) > 0 and all(c.passed for c in checks)
    for c in checks:
        _emit_and_save(f"{prefix}_t{c.test}", {
            "command": prefix, "test": c.test, "name": c.name,
            "seed": seed, "inputs": inputs, "shader_sha256": exp_shader_sha,
            "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": resp.get("chrome"),
            "limit": c.limit, "measured": c.measured,
            "status": "PASS" if c.passed else "FAIL",
        })
    return 0 if all_ok else 1


def cmd_again(result_file: str) -> int:
    """Section 10: same test with saved seed and inputs; if it passes and inputs were random, also once with new ones."""
    _verify_lock_and_copy()
    p = Path(result_file)
    if not p.exists():
        print(f"Missing result file: {p}", file=sys.stderr)
        return 1
    data = load_json_strict(p)
    test_id = str(data.get("test", "")).strip()
    if not test_id:
        print("again FAIL: result file missing 'test' field", file=sys.stderr)
        return 1
    seed_raw = data.get("seed")
    if seed_raw is None:
        print("again FAIL: result file missing 'seed' field", file=sys.stderr)
        return 1
    seed = int(seed_raw)
    validate_seed_allowed(seed, "again")
    inputs = dict(data.get("inputs") or {})
    print(f"again: re-running test {test_id} with saved seed={seed}")

    if test_id in ("1", "2", "3", "4", "5", "6", "7", "10", "11a", "15a"):
        t1_seed: int | None = None
        if test_id == "1":
            t1_seed = int(inputs.get("t1_secret_seed", seed))
            if t1_seed < 4_000_000:
                print("again FAIL: test 1 requires a secret seed >= 4,000,000 in result file", file=sys.stderr)
                return 1
        rc = cmd_small(prefix="again", only=[test_id], t1_seed_override=t1_seed)
        if rc == 0 and test_id == "1":
            new_t1_seed = _draw_t1_seed()
            print(f"again: test 1 passed with saved inputs; running once with new random seed={new_t1_seed}")
            rc = cmd_small(prefix="again_new", only=["1"], t1_seed_override=new_t1_seed)
        return rc

    rc = _run_single_engine_again(test_id, seed, inputs, prefix="again")
    if rc == 0 and test_id in ("8", "8a", "8b", "8c", "14_8a", "14_8b", "14_8c", "meta_8a", "meta_8b", "meta_8c"):
        new_s8 = _draw_secret8_seed()
        print(f"again: test {test_id} passed; running once with new secret seed={new_s8}")
        rc = _run_single_engine_again(test_id, new_s8, {"secret8": new_s8}, prefix="again_new")
    elif rc == 0 and test_id in ("18", "14_18", "meta_18"):
        ne, nf, nd = _draw_t18_params()
        print(f"again: test {test_id} passed; running once with new random energy and direction")
        rc = _run_single_engine_again(test_id, seed, {"startEnergy": ne, "face": list(nf), "direction": list(nd)}, prefix="again_new")
    return rc


def cmd_serve() -> int:
    _ensure_clean_for_chrome()
    _rebuild_ts()

    class CSPHandler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self) -> None:
            self.send_header("Content-Security-Policy", "default-src 'self'")
            super().end_headers()

    h = functools.partial(CSPHandler, directory=str(REPO_ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), h)
    profile = _win_temp_profile()
    url = f"http://localhost:{PORT}/engine/index.html"
    subprocess.Popen([
        CHROME_EXE, f"--user-data-dir={profile}", "--no-first-run",
        "--no-default-browser-check", "--force_high_performance_gpu", "--new-window", url,
    ])
    print(f"Serving {url} (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


def cmd_page(file_str: str) -> int:
    _verify_lock_and_copy()
    dose_path = Path(file_str)
    d = load_json_strict(dose_path)
    errs: list[str] = []
    raw_seed = d.get("seed")
    raw_photons = d.get("photons")
    seed_ok = isinstance(raw_seed, int) and not isinstance(raw_seed, bool)
    photons_ok = isinstance(raw_photons, int) and not isinstance(raw_photons, bool)
    seed = raw_seed if seed_ok else -1
    photons = raw_photons if photons_ok else -1
    if seed_ok:
        validate_seed_allowed(seed, "page")
    # E3 (section 10): require seed 2000900 and 14,000,000 photons in dose.json
    if not seed_ok or seed != planned_seed(9):
        errs.append(f"seed must be {planned_seed(9)}, got {raw_seed!r}")
    if not photons_ok or photons != 14_000_000:
        errs.append(f"photons must be 14000000, got {raw_photons!r}")

    counters = d.get("counters")
    curve = d.get("curve")
    picture = d.get("picture")
    if (
        not isinstance(counters, list) or len(counters) != 1112
        or not isinstance(curve, list) or len(curve) != 30
        or not isinstance(picture, list) or len(picture) != 900
    ):
        errs.append("wrong array lengths")
    elif photons > 0:
        try:
            c_int = [int(x) for x in counters]
        except Exception:
            c_int = []
            errs.append("invalid counter value")
        if len(c_int) == 1112:
            for k in range(30):
                exp_c = (c_int[k] / COUNTS_PER_KEV) / (SLICE_MASS_G * photons)
                raw_c = curve[k]
                got_c = float(raw_c) if isinstance(raw_c, (int, float)) and not isinstance(raw_c, bool) else float("nan")
                if not math.isfinite(got_c) or (got_c != 0.0 if exp_c == 0.0 else abs(got_c - exp_c) / exp_c > 0.00001):
                    errs.append(f"curve[{k}] mismatch")
            for idx in range(900):
                exp_p = (c_int[C_PICTURE + idx] / COUNTS_PER_KEV) / (CELL_MASS_G * photons)
                raw_p = picture[idx]
                got_p = float(raw_p) if isinstance(raw_p, (int, float)) and not isinstance(raw_p, bool) else float("nan")
                if not math.isfinite(got_p) or (got_p != 0.0 if exp_p == 0.0 else abs(got_p - exp_p) / exp_p > 0.00001):
                    errs.append(f"picture[{idx}] mismatch")

    t9_files = sorted(RESULTS_TESTS_DIR.glob("test9_counters_*.json")) if RESULTS_TESTS_DIR.exists() else []
    if not t9_files:
        errs.append("no saved test9_counters file in results/tests/")
    else:
        t9 = load_json_strict(t9_files[-1])
        if t9.get("status") != "PASS":
            errs.append("latest test9_counters file did not PASS")
        elif t9.get("seed") != planned_seed(9) or t9.get("photons") != 14_000_000:
            errs.append("latest test9_counters file has wrong seed or photons")
        elif isinstance(counters, list) and t9.get("counters") != [str(x) for x in counters]:
            errs.append("counters differ from test 9")
    ok = len(errs) == 0
    _emit_and_save("page", {
        "command": "page", "file": str(dose_path), "seed": raw_seed,
        "photons": raw_photons, "status": "PASS" if ok else "FAIL", "errors": errs,
    })
    return 0 if ok else 1


def _write_attempt_failed(eng_dir: Path, run_idx: int | None, rules: list[str]) -> None:
    """Persist attempt failure marker inside results/b1/ or results/hidden/ (NO numbers from files)."""
    fail_path = eng_dir / "failed.json"
    if fail_path.exists():
        return
    obj = {
        "failed": True,
        "run": run_idx,
        "rules": rules,
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        _save_json_exclusive(fail_path, obj)
    except FileExistsError:
        pass


def _format_not_finished(eng_dir: Path, error_kind: str = "incomplete_runs") -> str:
    miss = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    return f"NOT FINISHED\nError: {error_kind}\nMissing runs: " + ", ".join(str(i) for i in miss) + "\n"


def _classify_error_kind(resp: dict[str, Any]) -> str:
    ek = resp.get("errorKind")
    if isinstance(ek, str) and re.match(r"^[a-z0-9_]+$", ek):
        return ek
    err = str(resp.get("error") or "").lower()
    if resp.get("deviceLost"):
        return "device_lost"
    if resp.get("uncapturedError"):
        return "uncaptured_error"
    if resp.get("scopeError"):
        return "scope_error"
    if resp.get("externalViolation"):
        return "external_request"
    if resp.get("chromeExited"):
        return "chrome_stopped"
    if resp.get("timedOut"):
        return "timed_out"
    if "expected vendor" in err or "isfallbackadapter" in err:
        return "wrong_gpu"
    if "shader" in err or "pipeline" in err or "wgsl" in err:
        return "shader_error"
    if "webgpu" in err or "adapter" in err:
        return "gpu_unavailable"
    return "harness_error"


def _sanitize_meta_error_kind(m_errs: list[str]) -> str:
    joined = " ".join(m_errs).lower()
    if "shader" in joined:
        return "shader_hash_mismatch"
    if "job_count" in joined or "job_order" in joined or "job_photons" in joined or "job_workgroups" in joined or "job_dispatch" in joined or "no_jobs" in joined:
        return "job_mismatch"
    if "settings" in joined or "requested_run_number" in joined:
        return "settings_mismatch"
    if "device_lost" in joined:
        return "device_lost"
    if "scope_error" in joined:
        return "scope_error"
    if "uncaptured_error" in joined:
        return "uncaptured_error"
    if "external_request" in joined:
        return "external_request"
    return "meta_mismatch"


def _run_missing_b1_or_hidden(
    *,
    command: str,
    eng_dir: Path,
    missing: list[int],
    seeds: list[int],
    photons: int,
    energy_keV: float,
    beam_size_cm: float,
    eng_js_sha: str,
    exp_shader_sha: str,
    layout: dict[str, int],
    fn_wgsl: str,
    eng_wgsl: str,
) -> tuple[str, str, list[str]]:
    """Run ONLY missing engine runs in a single Chrome start, saving EACH run immediately as it finishes.

    Returns (outcome, commit, rule_messages):
      outcome in ("ok", "failed", "not_finished")
      ONLY violations of section 9.2 (including filler left without GPU error, wrong seed/run_number/photons) write failed.json.
    """
    try:
        _ensure_clean_for_chrome()
        commit = _current_commit()
        driver = _driver_version()
        gpu_table = _load_engine_table_bin()
        j_size = _read_photons_per_job()
    except Exception as exc:
        msg = str(exc).lower()
        kind = "table_bin_error" if "table.bin" in msg else ("driver_error" if "driver" in msg else ("uncommitted_changes" if "uncommitted" in msg else "setup_error"))
        return "not_finished", _current_commit(), [kind]

    specs: list[dict[str, Any]] = []
    spec_idx_by_id: dict[str, tuple[dict[str, Any], int]] = {}
    for i in missing:
        sp = {
            "id": f"run_{i}",
            "settings": {
                "seed": seeds[i],
                "photons": photons,
                "photonsPerJob": j_size,
                "startEnergy": energy_keV,
                "cutoff": 10.0,
                "beamSize": beam_size_cm,
                "face": [0.0, 0.0, 0.0],
                "direction": [0.0, 0.0, 1.0],
                "reverseJobs": False,
            },
        }
        specs.append(sp)
        spec_idx_by_id[sp["id"]] = (sp, i)

    state: dict[str, Any] = {"outcome": None, "rules": []}

    def on_save_run(msg: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        sid = str(msg.get("id", ""))
        if sid not in spec_idx_by_id:
            state["outcome"] = "not_finished"
            state["rules"] = ["unexpected_run_id"]
            return 409, {"stop": True, "reason": "unexpected_run_id"}

        sp, i = spec_idx_by_id[sid]
        data = msg.get("run") or {}
        gpu = msg.get("gpu") or {}
        chrome = msg.get("chrome")
        out_path = eng_dir / f"run_{i}.json"
        if out_path.exists():
            state["outcome"] = "not_finished"
            state["rules"] = ["duplicate_existing_run_file"]
            return 409, {"stop": True, "reason": "existing_file"}

        # Point 2: record GPU/external errors, but if a complete result was read back, check 9.2 FIRST!
        has_gpu_err = bool(data.get("deviceLost") or data.get("uncapturedError") or data.get("scopeError"))
        has_ext_err = bool(data.get("externalViolation"))
        if data.get("deviceLost"):
            other_err_kind: str | None = "device_lost"
        elif data.get("uncapturedError"):
            other_err_kind = "uncaptured_error"
        elif data.get("scopeError"):
            other_err_kind = "scope_error"
        elif data.get("externalViolation"):
            other_err_kind = "external_request"
        else:
            other_err_kind = None

        # Decode complete raw buffers if present; missing/wrong length/undecodable -> NOT FINISHED (no failed.json)
        res_b64 = data.get("result_b64")
        rec_b64 = data.get("record_b64")
        if not isinstance(res_b64, str) or not isinstance(rec_b64, str):
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "decode_error"}

        filler_found = bool(data.get("fillerFound"))
        # [Sabian] Point 2: filler left together with a lost card or uncaptured/scope error counts as NOT complete
        if filler_found and has_gpu_err:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "device_lost"]
            return 409, {"stop": True, "reason": "incomplete_gpu_error"}

        try:
            ro = decode_run_output_b64(res_b64, rec_b64, filler_found)
        except Exception:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "decode_error"}

        req_rn = data.get("requested_run_number")
        if isinstance(req_rn, bool) or not isinstance(req_rn, int) or not (0 <= req_rn <= 0xFFFFFFFF):
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "missing_requested_run_number"}

        # Point 2 & Point 31: check ALL 9.2 invariants FIRST from the raw words!
        inv = check_run_invariants(ro, spec_to_run_settings(sp, run_number_override=req_rn), label=f"{command}_{sid}")
        if not inv.passed:
            rule_tags: list[str] = []
            m_txt = inv.measured.lower()
            for key, tag in (
                ("deadbeef", "rule_92:filler_left"),
                ("error words", "rule_92:error_words_nonzero"),
                ("finished ", "rule_92:finished_mismatch"),
                ("photon_sum", "rule_92:photon_sum_mismatch"),
                ("endings ", "rule_92:endings_sum_mismatch"),
                ("first_hits+no_hit", "rule_92:first_hits_no_hit_sum_mismatch"),
                ("energy ", "rule_92:energy_conservation_mismatch"),
                ("picture slice", "rule_92:picture_slice_sum_mismatch"),
                ("seed ", "rule_92:seed_mismatch"),
                ("run_number ", "rule_92:run_number_mismatch"),
                ("photons ", "rule_92:photons_mismatch"),
            ):
                if key in m_txt:
                    rule_tags.append(f"run {i}: {tag}")
            if not rule_tags:
                rule_tags.append(f"run {i}: rule_92:invariant_failed")
            _write_attempt_failed(eng_dir, i, rule_tags)
            state["outcome"] = "failed"
            state["rules"] = rule_tags
            return 422, {"stop": True, "reason": "rule_92_failed"}

        # 9.2 holds, but any GPU or external error -> NOT FINISHED without failed.json, run NOT saved (7.5)
        if has_gpu_err or has_ext_err:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "gpu_error"]
            return 409, {"stop": True, "reason": other_err_kind or "gpu_error"}

        if not validate_chrome_version(chrome):
            state["outcome"] = "not_finished"
            state["rules"] = ["missing_chrome_version"]
            return 409, {"stop": True, "reason": "missing_chrome_version"}

        # Point 31: verify BigInt counters_text matches raw words (in b1/hidden counts like undecodable, after 9.2)
        ct_errs = check_counters_text_match(data.get("counters_text"), ro.counters)
        if ct_errs:
            state["outcome"] = "not_finished"
            state["rules"] = ["decode_error"]
            return 409, {"stop": True, "reason": "counters_text_mismatch"}

        # Section 9.1: shader hash, jobs/workgroups, and settings while 9.2 holds -> NOT FINISHED without failed.json
        m_errs = verify_engine_run_meta(sp, data, exp_shader_sha, sanitize_values=True)
        if m_errs:
            state["outcome"] = "not_finished"
            state["rules"] = [_sanitize_meta_error_kind(m_errs)]
            return 409, {"stop": True, "reason": "meta_failed"}

        obj = _run_output_to_b1_json(
            ro,
            photons=photons,
            seed=seeds[i],
            energy_keV=energy_keV,
            cutoff_keV=10.0,
            beam_size_cm=beam_size_cm,
            commit=commit,
            shader_sha256=exp_shader_sha,
            eng_js_sha256=eng_js_sha,
            gpu=gpu,
            driver=driver,
            chrome=str(chrome),
            photons_per_job=j_size,
        )
        _save_json_exclusive(out_path, obj)
        return 200, {"ok": True}

    plan = {
        "mode": "engine",
        "post_each": True,
        "table": gpu_table.tolist(),
        "table_sha256": table_sha256(gpu_table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "engine_runs": specs,
    }
    timeout_s = _compute_timeout_s(specs, j_size, min_s=600)
    resp = _run_in_chrome(plan, timeout_s=timeout_s, on_run=on_save_run)

    if state["outcome"] == "failed":
        return "failed", commit, list(state["rules"])
    if state["outcome"] == "not_finished":
        return "not_finished", commit, list(state["rules"])
    if not resp.get("ok"):
        return "not_finished", commit, [_classify_error_kind(resp)]

    still_missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    if still_missing:
        return "not_finished", commit, ["incomplete_runs"]
    return "ok", commit, []


def _print_rules_only(prefix: str, rules: list[str]) -> None:
    for r in rules[:10]:
        print(f"{prefix}: {r}", file=sys.stderr)


def _compute_committed_engine_hashes() -> tuple[str, str, dict[str, int], str, str]:
    """Compute shader_sha256 and built engine_js_sha256 from committed engine/ files (point 4)."""
    eng_js_sha = _rebuild_ts()
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    eng_wgsl = (REPO_ROOT / "engine" / "engine.wgsl").read_text(encoding="utf-8")
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    return exp_shader_sha, eng_js_sha, layout, fn_wgsl, eng_wgsl


def cmd_b1(attempt_str: str) -> int:
    try:
        _verify_lock_and_copy()
        attempt = int(attempt_str)
        tag = _newest_attempt_tag(attempt)
        if tag is None:
            print(f"b1 refused: no tag engine-v0.1-a{attempt} (or -2, -3...) found", file=sys.stderr)
            return 1
        r_diff = _git("diff", "--quiet", tag, "HEAD", "--", *B1_PATHS)
        if r_diff.returncode != 0:
            print(f"b1 refused: files differ from tag {tag}", file=sys.stderr)
            return 1
        r_stat = _git("status", "--porcelain", "--", *B1_PATHS)
        if r_stat.returncode != 0 or r_stat.stdout.strip():
            print("b1 refused: uncommitted changes in B1 paths", file=sys.stderr)
            return 1

        # Point 1 (section 11.4): check comparison file existence BEFORE anything is compared or run!
        comp_path = REPO_ROOT / "results" / "b1" / f"comparison_attempt_{attempt}.json"
        if comp_path.exists():
            print("b1 refused: comparison file already exists (never overwritten)", file=sys.stderr)
            return 1

        g4_dir = REPO_ROOT / "results" / "b1" / "geant4" if attempt == 0 else REPO_ROOT / "results" / "b1" / "geant4" / f"attempt_{attempt}"
        eng_dir = REPO_ROOT / "results" / "b1" / "engine" / f"attempt_{attempt}"
        eng_dir.mkdir(parents=True, exist_ok=True)
        g4_seeds = [1_000_000 + 100 * attempt + 50 + i for i in range(10)]
        eng_seeds = [1_000_000 + 100 * attempt + i for i in range(10)]

        # Section 11.1: if an earlier run of this attempt broke 9.2, the whole attempt stays failed forever
        fail_marker = eng_dir / "failed.json"
        if fail_marker.exists():
            try:
                fm = load_json_strict(fail_marker)
                _print_rules_only("b1 failed", list(fm.get("rules") or ["attempt_already_failed"]))
            except Exception:
                print("b1 failed: attempt_already_failed", file=sys.stderr)
            _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
            return 1

        g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
        if g4_errs:
            _print_rules_only("b1 refused (Geant4)", g4_errs)
            _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
            return 1

        # Point 4: always compute expected hashes from committed code (even when 0 runs are missing)
        exp_shader_sha, eng_js_sha, layout, fn_wgsl, eng_wgsl = _compute_committed_engine_hashes()
        missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
        commit = _current_commit()
        if missing:
            outcome, commit, rules = _run_missing_b1_or_hidden(
                command="b1",
                eng_dir=eng_dir,
                missing=missing,
                seeds=eng_seeds,
                photons=14_000_000,
                energy_keV=ELECTRON_MASS_KEV,
                beam_size_cm=10.0,
                eng_js_sha=eng_js_sha,
                exp_shader_sha=exp_shader_sha,
                layout=layout,
                fn_wgsl=fn_wgsl,
                eng_wgsl=eng_wgsl,
            )
            if outcome == "not_finished":
                err_kind = rules[0] if rules else "incomplete_runs"
                _emit_and_save_text(f"b1_a{attempt}", _format_not_finished(eng_dir, err_kind))
                return 1
            if outcome != "ok":
                _print_rules_only("b1 failed", rules)
                _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
                return 1

        eng_runs: list[dict[str, Any]] = []
        for i in range(10):
            try:
                eng_runs.append(load_json_strict(eng_dir / f"run_{i}.json"))
            except Exception as exc:
                rules = [f"run {i}: load_error:{type(exc).__name__}"]
                _print_rules_only("b1 failed", rules)
                _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
                return 1

        # Double-check comparison file does not exist right before comparing (Point 1)
        if comp_path.exists():
            print("b1 refused: comparison file already exists (never overwritten)", file=sys.stderr)
            return 1

        res = compare_b1(
            eng_runs,
            g4_runs,
            expected_engine_seeds=eng_seeds,
            expected_g4_seeds=g4_seeds,
            expected_photons=14_000_000,
            expected_energy_keV=ELECTRON_MASS_KEV,
            expected_beam_cm=10.0,
            expected_shader_sha256=exp_shader_sha,
            expected_engine_js_sha256=eng_js_sha,
            check_g4_beam_cm=False,
            check_geometry=True,
            check_92_full=True,
        )
        if res.get("pre_errors"):
            rules = [str(x) for x in res["pre_errors"]]
            if any("rule_92:" in r for r in rules):
                _write_attempt_failed(eng_dir, None, rules[:10])
            _print_rules_only("b1 pre-comparison failed", rules)
            _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
            return 1

        comp_obj = {
            "attempt": attempt,
            "tag": tag,
            "commit": commit,
            "shader_sha256": exp_shader_sha,
            "engine_js_sha256": eng_js_sha,
            "date": datetime.now().isoformat(timespec="seconds"),
            "pass": bool(res["pass"]),
            "noise_ok": bool(res["noise_ok"]),
            "noise_ratio": float(res["noise_ratio"]),
            "rows": format_b1_comparison_rows(res),
            "also_reported": res["diagnostics"],
        }
        _save_json_exclusive(comp_path, comp_obj)

        # [Sabian] EXACTLY two lines, NO numbers on screen or in results/tests/!
        b1_line = "PASS" if res["pass"] else "FAIL"
        noise_line = "PASS" if res["noise_ok"] else "FAIL"
        _emit_and_save_text(f"b1_a{attempt}", f"B1: {b1_line}\nNoise rule: {noise_line}\n")
        return 0 if res["pass"] else 1
    except Exception as exc:
        print(f"b1 error: {type(exc).__name__}", file=sys.stderr)
        return 1


def _has_passed_b1_comparison(tag: str) -> bool:
    """Section 10 & 13 (E6): verify a comparison_attempt_*.json in results/b1/ has this tag and pass=True."""
    b1_dir = REPO_ROOT / "results" / "b1"
    if not b1_dir.is_dir():
        return False
    for cp in sorted(b1_dir.glob("comparison_attempt_*.json")):
        try:
            cd = load_json_strict(cp)
        except Exception:
            continue
        if cd.get("tag") == tag and cd.get("pass") is True:
            return True
    return False


def cmd_hidden(tag: str, energy_s: str, width_s: str, photons_s: str) -> int:
    try:
        _verify_lock_and_copy()
        r_tag = _git("rev-parse", "--verify", f"refs/tags/{tag}")
        if r_tag.returncode != 0:
            print("hidden refused: tag does not exist", file=sys.stderr)
            return 1
        if not _has_passed_b1_comparison(tag):
            print("hidden refused: tag has no passed B1 comparison", file=sys.stderr)
            return 1
        r_diff = _git("diff", "--quiet", tag, "HEAD", "--", "engine")
        if r_diff.returncode != 0:
            print("hidden refused: engine/ differs from tag", file=sys.stderr)
            return 1
        r_stat = _git("status", "--porcelain", "--", "engine")
        if r_stat.returncode != 0 or r_stat.stdout.strip():
            print("hidden refused: uncommitted changes in engine/", file=sys.stderr)
            return 1

        try:
            energy = float(energy_s)
            width = float(width_s)
            photons_f = float(photons_s)
        except ValueError:
            print("hidden refused: invalid numeric argument", file=sys.stderr)
            return 1
        if not math.isfinite(energy) or not (50.0 <= energy <= 511.0):
            print("hidden refused: energy out of allowed range", file=sys.stderr)
            return 1
        if not math.isfinite(width) or not (1.0 <= width <= 28.0):
            print("hidden refused: beam width out of allowed range", file=sys.stderr)
            return 1
        if not math.isfinite(photons_f) or not photons_f.is_integer() or not (1000 <= int(photons_f) <= 400_000_000):
            print("hidden refused: invalid photons argument", file=sys.stderr)
            return 1
        photons = int(photons_f)

        g4_dir = REPO_ROOT / "results" / "hidden" / "geant4"
        eng_dir = REPO_ROOT / "results" / "hidden" / "engine"
        eng_dir.mkdir(parents=True, exist_ok=True)
        g4_seeds = [3_900_050 + i for i in range(10)]
        eng_seeds = [3_900_000 + i for i in range(10)]

        fail_marker = eng_dir / "failed.json"
        if fail_marker.exists():
            try:
                fm = load_json_strict(fail_marker)
                _print_rules_only("hidden failed", list(fm.get("rules") or ["attempt_already_failed"]))
            except Exception:
                print("hidden failed: attempt_already_failed", file=sys.stderr)
            _emit_and_save_text("hidden", "FAIL\n")
            return 1

        g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
        if g4_errs:
            _print_rules_only("hidden refused (Geant4)", g4_errs)
            _emit_and_save_text("hidden", "FAIL\n")
            return 1

        # Point 4: always compute expected hashes from committed code (even when 0 runs are missing)
        exp_shader_sha, eng_js_sha, layout, fn_wgsl, eng_wgsl = _compute_committed_engine_hashes()
        missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
        if missing:
            outcome, _, rules = _run_missing_b1_or_hidden(
                command="hidden",
                eng_dir=eng_dir,
                missing=missing,
                seeds=eng_seeds,
                photons=photons,
                energy_keV=energy,
                beam_size_cm=width,
                eng_js_sha=eng_js_sha,
                exp_shader_sha=exp_shader_sha,
                layout=layout,
                fn_wgsl=fn_wgsl,
                eng_wgsl=eng_wgsl,
            )
            if outcome == "not_finished":
                err_kind = rules[0] if rules else "incomplete_runs"
                _emit_and_save_text("hidden", _format_not_finished(eng_dir, err_kind))
                return 1
            if outcome != "ok":
                _print_rules_only("hidden failed", rules)
                _emit_and_save_text("hidden", "FAIL\n")
                return 1

        eng_runs: list[dict[str, Any]] = []
        for i in range(10):
            try:
                eng_runs.append(load_json_strict(eng_dir / f"run_{i}.json"))
            except Exception as exc:
                rules = [f"run {i}: load_error:{type(exc).__name__}"]
                _print_rules_only("hidden failed", rules)
                _emit_and_save_text("hidden", "FAIL\n")
                return 1

        res = compare_b1(
            eng_runs,
            g4_runs,
            expected_engine_seeds=eng_seeds,
            expected_g4_seeds=g4_seeds,
            expected_photons=photons,
            expected_energy_keV=energy,
            expected_beam_cm=width,
            expected_shader_sha256=exp_shader_sha,
            expected_engine_js_sha256=eng_js_sha,
            check_geometry=True,
            check_92_full=True,
        )
        if res.get("pre_errors"):
            rules = [str(x) for x in res["pre_errors"]]
            if any("rule_92:" in r for r in rules):
                _write_attempt_failed(eng_dir, None, rules[:10])
            _print_rules_only("hidden pre-comparison failed", rules)
            _emit_and_save_text("hidden", "FAIL\n")
            return 1

        # Section 10 & 13: ONLY PASS or FAIL for each slice (no doses or differences!)
        lines = ["PASS" if res["pass"] else "FAIL"]
        for s in res.get("slices", []):
            lines.append("PASS" if s["pass"] else "FAIL")
        _emit_and_save_text("hidden", "\n".join(lines) + "\n")
        return 0 if res["pass"] else 1
    except Exception as exc:
        print(f"hidden error: {type(exc).__name__}", file=sys.stderr)
        return 1


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 1
    cmd = argv[1]
    # Section 3: inside a clean copy (no .git), EVERY command except `serve` checks LOCK.csv and commit.txt
    if cmd != "serve" and not (REPO_ROOT / ".git").exists():
        try:
            _verify_lock_and_copy()
        except Exception as exc:
            print(f"clean copy check failed: {exc}", file=sys.stderr)
            return 1
    if cmd == "selftest":
        return cmd_selftest()
    if cmd == "stub":
        return cmd_stub()
    if cmd == "lock" and len(argv) == 3:
        return cmd_lock(argv[2])
    if cmd == "copy" and len(argv) == 3:
        return cmd_copy(argv[2])
    if cmd == "small":
        return cmd_small()
    if cmd in ("quick", "big", "full"):
        return _run_engine_suite(cmd)
    if cmd == "again" and len(argv) == 3:
        return cmd_again(argv[2])
    if cmd == "serve":
        return cmd_serve()
    if cmd == "page" and len(argv) == 3:
        return cmd_page(argv[2])
    if cmd == "b1" and len(argv) == 3:
        return cmd_b1(argv[2])
    if cmd == "hidden" and len(argv) == 6:
        return cmd_hidden(argv[2], argv[3], argv[4], argv[5])
    print(f"Unknown or incomplete command: {' '.join(argv[1:])}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
