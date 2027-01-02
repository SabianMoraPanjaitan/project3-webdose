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
    STUB_HARNESS_MUTANT_SPECS,
    STUB_T2_MUTANT_SPECS,
    STUB_T3_MUTANT_SPECS,
    STUB_T6_MUTANT_SPECS,
    STUB_T7_MUTANT_SPECS,
    STUB_T10_MUTANT_SPECS,
    STUB_T11A_MUTANT_SPECS,
    STUB_T17_CASE_SPECS,
    STUB_T22_MUTANT_SPECS,
    STUB_T22_RIGHT_CASES,
    T15A_BITS,
    TEST6_COUNT_N,
    TEST10_REQUIRED_ENERGIES,
    check_counters_text_match,
    check_engine_constants,
    check_engine_wgsl_checks,
    check_harness_response_ok,
    check_record_finite,
    check_run_invariants,
    check_small_status_fields,
    check_test1_philox,
    check_test2_unit,
    check_test3_shader_hashes,
    check_test3_summary,
    check_test4_table,
    check_test5_add64,
    check_test6_summary,
    check_test7_summary,
    check_test8_record,
    check_test9_no_hit,
    test9_counters_status,
    check_test10_summary,
    check_test11a_harness,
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
    decode_record_b64,
    decode_result_only_b64,
    decode_run_output_b64,
    expected_t15a_counts,
    extract_device_test_shader_hashes,
    judge_job_time_result,
    judge_stub_harness_mutant,
    judge_stub_job_time_shader_text_checks,
    judge_stub_record_read_error_checks,
    judge_stub_shader_text_checks,
    judge_stub_t2_mutant,
    judge_stub_t3_mutant,
    judge_stub_t6_mutant,
    judge_stub_t7_mutant,
    judge_stub_t10_mutant,
    judge_stub_t11a_mutant,
    judge_stub_t17_case,
    judge_stub_t22_mutant,
    kn_cdf_edges,
    load_layout_json,
    parse_canonical_uint_str,
    planned_seed,
    spec_to_run_settings,
    validate_chrome_version,
    validate_driver_version,
    validate_seed_allowed,
    verify_engine_run_meta,
    verify_expected_case_names,
    verify_test22_right_result,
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
from wrong_versions import MutantOutcome, run_all_selftests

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

SMALL_TESTS_WITH_FILLER = frozenset({"1", "2", "4", "5", "6", "7", "15a"})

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


def _read_engine_text(name: str) -> str:
    """Read a text file from engine/ without leaking a full path on failure."""
    p = REPO_ROOT / "engine" / name
    if not p.is_file():
        raise ValueError(f"Missing engine/{name}")
    try:
        return p.read_text(encoding="utf-8")
    except Exception as exc:
        raise ValueError(f"engine/{name}:read_error:{type(exc).__name__}") from None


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


def _tag_sort_key(tag: str) -> tuple[int, int, int, int]:
    """Rank lock tags: newer commit timestamp / ancestry depth first; harness-locked > tests-locked on same commit; higher suffix wins."""
    r = _git("log", "-1", "--format=%ct", tag)
    ct = int(r.stdout.strip()) if (r.returncode == 0 and r.stdout.strip().isdigit()) else 0
    rc = _git("rev-list", "--count", tag)
    depth = int(rc.stdout.strip()) if (rc.returncode == 0 and rc.stdout.strip().isdigit()) else 0
    m = re.match(r"^(harness-locked|tests-locked)(?:-(\d+))?$", tag)
    if not m:
        return (ct, depth, 0, 0)
    kind_rank = 2 if m.group(1) == "harness-locked" else 1
    num_rank = int(m.group(2)) if m.group(2) else 1
    return (ct, depth, num_rank, kind_rank)


def _newest_lock_tag() -> str | None:
    r = _git("tag", "--list", "tests-locked*", "harness-locked*")
    if r.returncode != 0:
        return None
    tags = [t.strip() for t in r.stdout.splitlines() if re.fullmatch(r"(?:tests-locked|harness-locked)(?:-\d+)?", t.strip())]
    if not tags:
        return None
    return max(tags, key=_tag_sort_key)


def _has_harness_locked_tag() -> bool:
    r = _git("tag", "--list", "harness-locked*")
    if r.returncode != 0:
        return False
    return any(re.fullmatch(r"harness-locked(?:-\d+)?", t.strip()) for t in r.stdout.splitlines())


def _newest_tests_locked_tag() -> str | None:
    r = _git("tag", "--list", "tests-locked*")
    if r.returncode != 0:
        return None
    tags = [t.strip() for t in r.stdout.splitlines() if re.fullmatch(r"tests-locked(?:-\d+)?", t.strip())]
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


COPY_ITEMS: tuple[str, ...] = (
    "engine", "tests", "geant4-reference/tables/water.csv",
    "environment.yml", "package.json", "package-lock.json",
    "tsconfig.json", ".gitattributes", "node_modules",
    "B1_TEST.md", "METHODOLOGY.md",
)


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
        if len(lines) < 2:
            raise RuntimeError("commit.txt missing header lines (commit and commit_time)")
        if not re.fullmatch(r"commit:[0-9a-fA-F]{4,40}", lines[0]):
            raise RuntimeError("commit.txt invalid commit header line")
        if not re.fullmatch(r"commit_time:[0-9]+", lines[1]):
            raise RuntimeError("commit.txt invalid commit_time header line")
        manifest: dict[str, str] = {}
        line_re = re.compile(r"([0-9a-f]{64})  (.+)")
        for idx, line in enumerate(lines[2:], start=3):
            m = line_re.fullmatch(line)
            if not m:
                raise RuntimeError(f"commit.txt malformed line {idx}")
            exp_sha, rel = m.group(1), m.group(2)
            if rel in manifest:
                raise RuntimeError(f"commit.txt duplicate entry: {rel}")
            manifest[rel] = exp_sha
        for rel, exp_sha in manifest.items():
            p = REPO_ROOT / rel
            if not p.is_file() or sha256_file(p) != exp_sha:
                raise RuntimeError(f"commit.txt mismatch: {rel}")
        # Verify every copied file (except __pycache__/) is in commit.txt, and no extra files exist in engine/ or tests/
        expected_rels: set[str] = set()
        for item in COPY_ITEMS:
            src = REPO_ROOT / item
            if not src.exists():
                raise RuntimeError(f"commit.txt missing copied item on disk: {item}")
            if src.is_dir():
                for p in src.rglob("*"):
                    if p.is_file() and "__pycache__" not in p.parts:
                        expected_rels.add(p.relative_to(REPO_ROOT).as_posix())
            else:
                expected_rels.add(src.relative_to(REPO_ROOT).as_posix())
        missing_in_manifest = sorted(expected_rels - set(manifest.keys()))
        if missing_in_manifest:
            raise RuntimeError(f"commit.txt missing file entry: {missing_in_manifest[0]}")
        extra_in_manifest = sorted(set(manifest.keys()) - expected_rels)
        if extra_in_manifest:
            raise RuntimeError(f"commit.txt unexpected file entry: {extra_in_manifest[0]}")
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
    # Gap 7 (section 10, step 5b): if harness-locked exists, every second-lock file MUST be in LOCK.csv
    if _has_harness_locked_tag():
        lock2_files, lock2_missing_disk = _collect_lock2_extra_files()
        if lock2_missing_disk:
            raise RuntimeError("harness-locked exists, missing lock 2 file(s) on disk: " + ", ".join(lock2_missing_disk))
        missing_l2_csv = [
            p.relative_to(REPO_ROOT).as_posix()
            for p in lock2_files
            if p.relative_to(REPO_ROOT).as_posix() not in locked
        ]
        if missing_l2_csv:
            raise RuntimeError("harness-locked exists, LOCK.csv missing lock 2 file(s) (run lock 2 next): " + ", ".join(missing_l2_csv))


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
    # Gap 9 (section 9.1): every Chrome start gets its own random token; reject any POST without it
    run_token = secrets.token_hex(16)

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
            path_only = self.path.split("?", 1)[0]
            if path_only in bin_map:
                body = bin_map[path_only]
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path_only == "/plan.json":
                body = json.dumps(plan).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

        def do_POST(self) -> None:
            path_only = self.path.split("?", 1)[0]
            got_token = self.headers.get("X-Webdose-Token", "")
            if not got_token or not secrets.compare_digest(got_token, run_token):
                self.send_error(403, "invalid or missing run token")
                return
            if path_only == "/save_run":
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
            if path_only != "/result":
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
    url = f"http://localhost:{PORT}/tests/harness.html?token={run_token}"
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
    layout: dict[str, int] | None = None,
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

    layout_obj = layout if layout is not None else load_layout_json(REPO_ROOT / "engine" / "layout.json")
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
        "layout": layout_obj,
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
        extra_errs = check_small_status_fields(entry, require_filler=(tid in SMALL_TESTS_WITH_FILLER))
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
        t3_entry = resp.get("t3_right")
        cr3 = check_test3_summary(t3_entry)
        t3_errs = check_small_status_fields(t3_entry, require_filler=False)
        try:
            exp_t3_comb, exp_t3_hashes = extract_device_test_shader_hashes(REPO_ROOT / "tests" / "device_test.ts")
            t3_errs.extend(
                check_test3_shader_hashes(
                    resp.get("t3_shader_sha256"),
                    resp.get("t3_shader_hashes"),
                    exp_t3_comb,
                    exp_t3_hashes,
                )
            )
        except Exception as exc:
            t3_errs.append(f"device_test_hash_extract_error: {type(exc).__name__}")
        if t3_errs:
            cr3 = CheckResult("3", "Math of the card", False, cr3.limit, f"{cr3.measured}; {'; '.join(t3_errs)}", cr3.expected)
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
            f6 = t6["fillerFound"] if isinstance(t6.get("fillerFound"), bool) else True
            out.append(_apply_small_guards("6", t6, check_test6_summary(t6.get("size"), t6.get("bad"), f6)))

    if want("7"):
        if "t7" not in sm or not isinstance(sm["t7"], dict):
            out.append(check_test7_summary(-1, float("nan"), False))
        else:
            t7 = sm["t7"]
            f7 = t7["fillerFound"] if isinstance(t7.get("fillerFound"), bool) else True
            out.append(_apply_small_guards("7", t7, check_test7_summary(t7.get("outside"), t7.get("chi2"), f7)))

    if want("10"):
        if "t10" not in sm or not isinstance(sm["t10"], dict) or not isinstance(sm["t10"].get("energyStats"), list):
            out.append(check_test10_summary([]))
        else:
            out.append(_apply_small_guards("10", sm["t10"], check_test10_summary(list(sm["t10"]["energyStats"]))))

    if want("11a"):
        t11 = sm.get("t11a")
        cr11 = check_test11a_harness(t11)
        out.append(_apply_small_guards("11a", t11, cr11) if isinstance(t11, dict) else cr11)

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
    # Point E7: verify `again` routes every emittable test name and refuses unknown names
    emittable = all_emittable_suite_test_names()
    again_bad_emittable = []
    for tname in emittable:
        try:
            resolve_again_route(tname)
        except Exception as exc:
            again_bad_emittable.append(f"{tname}:{exc}")
    ok_all_emit = len(again_bad_emittable) == 0 and ("job_time" in emittable) and ("14_job_time" in emittable)
    outcomes.append(MutantOutcome(
        "again", "RIGHT all emittable small/quick/big/full names", True, True, ok_all_emit,
        f"all {len(emittable)} names routed",
        "OK" if ok_all_emit else "; ".join(again_bad_emittable[:5]),
        "all routed",
    ))
    if not ok_all_emit:
        slipped += 1
    for bad_tid in ("unknown_test", "14_bogus", "meta_bogus"):
        refused = False
        try:
            resolve_again_route(bad_tid)
        except RuntimeError:
            refused = True
        got_pass = not refused
        outcomes.append(MutantOutcome(
            "again", f"unknown test id refused ({bad_tid})", True, False, got_pass,
            "RuntimeError", "refused" if refused else "ACCEPTED", "RuntimeError",
        ))
        if got_pass:
            slipped += 1
    group_meta["again"] = {"seed": 0, "inputs": {"n_emittable": len(emittable)}}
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
    h_errs = check_harness_response_ok(resp)
    if h_errs or not validate_chrome_version(chrome):
        _emit_and_save("stub_ERROR", {
            "counts_as_pass": False,
            "note": "STUB RUN - NEVER COUNTS AS A PASS",
            "commit": commit,
            "driver": driver,
            "engine_js_sha256": eng_js_sha,
            "error": resp.get("error") or ("; ".join(h_errs) if h_errs else "invalid/shortened Chrome version"),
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
    exp_t3_comb, exp_t3_hashes = extract_device_test_shader_hashes(REPO_ROOT / "tests" / "device_test.ts")
    t3_sha = resp.get("t3_shader_sha256")
    t3_hashes = resp.get("t3_shader_hashes", [])
    stub_eng_sha = str(resp.get("stub_engine_shader_sha256", ""))

    # Point 16 & E5: every wrong version must be complete, valid, and fail on what it is made for, with its real shader hash
    raw_t3_muts = resp.get("t3_mutants")
    t3_mut_checks = []
    t3_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_t3_muts if isinstance(m, dict)] if isinstance(raw_t3_muts, list) else [],
        tuple(STUB_T3_MUTANT_SPECS.keys()),
    )
    if isinstance(raw_t3_muts, list):
        for m in raw_t3_muts:
            ok_m, j_errs, cr3 = judge_stub_t3_mutant(m, exp_t3_comb, exp_t3_hashes)
            t3_mut_checks.append({
                "test": "3",
                "name": m.get("name") if isinstance(m, dict) else "",
                "added": bool(m.get("added")) if isinstance(m, dict) else False,
                "shader_sha256": m.get("shader_sha256", "") if isinstance(m, dict) else "",
                "shader_hashes": m.get("shader_hashes", []) if isinstance(m, dict) else [],
                "status": "FAIL" if (not cr3.passed and ok_m) else "PASS",
                "expected": "FAIL",
                "ok": ok_m,
                "judge_errors": j_errs,
                "measured": cr3.measured,
                "limit": cr3.limit,
            })

    raw_t17 = resp.get("t17_stub")
    t17_checks = []
    t17_name_errs = verify_expected_case_names(
        [str(c.get("name", "")) for c in raw_t17 if isinstance(c, dict)] if isinstance(raw_t17, list) else [],
        tuple(STUB_T17_CASE_SPECS.keys()),
    )
    if isinstance(raw_t17, list):
        for c in raw_t17:
            ok_c, j_errs, m_errs = judge_stub_t17_case(c, stub_eng_sha)
            cname = str(c.get("name", "")) if isinstance(c, dict) else ""
            exp_pass = bool(STUB_T17_CASE_SPECS.get(cname, {}).get("expect_pass", False))
            got_pass = len(m_errs) == 0 and isinstance(c, dict) and isinstance(c.get("run"), dict)
            t17_checks.append({
                "test": "17_stub",
                "name": cname,
                "shader_sha256": c.get("shader_sha256", "") if isinstance(c, dict) else "",
                "status": "PASS" if got_pass else "FAIL",
                "expected": "PASS" if exp_pass else "FAIL",
                "ok": ok_c,
                "judge_errors": j_errs,
                "meta_errors": m_errs,
                "measured": f"jobs={c.get('jobs')}" + (f"; {'; '.join(m_errs)}" if m_errs else "") if isinstance(c, dict) else "missing",
                "limit": "exact job size, y=z=1, settings, recorder integrity, and order (stub, NOT test 17 itself)",
            })

    raw_harness_muts = resp.get("harness_mutants")
    harness_mut_checks = []
    harness_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_harness_muts if isinstance(m, dict)] if isinstance(raw_harness_muts, list) else [],
        tuple(STUB_HARNESS_MUTANT_SPECS.keys()),
    )
    if isinstance(raw_harness_muts, list):
        for m in raw_harness_muts:
            ok_h, j_errs = judge_stub_harness_mutant(m, exp_t3_hashes)
            harness_mut_checks.append({
                "test": "harness_scopes",
                "name": m.get("name", "") if isinstance(m, dict) else "",
                "added": bool(m.get("added", True)) if isinstance(m, dict) else True,
                "deviceLost": m.get("deviceLost") if isinstance(m, dict) else None,
                "scopeErrors": m.get("scopeErrors") if isinstance(m, dict) else None,
                "shader_hashes": m.get("shader_hashes", []) if isinstance(m, dict) else [],
                "status": "FAIL" if ok_h else "PASS",
                "expected": "FAIL",
                "ok": ok_h,
                "judge_errors": j_errs,
                "measured": (
                    f"deviceLost={m.get('deviceLost')}, scopeErrors={m.get('scopeErrors')}, "
                    f"shaders={len(m.get('shader_hashes')) if isinstance(m.get('shader_hashes'), list) else m.get('shader_hashes')}"
                ) if isinstance(m, dict) else "missing",
                "limit": "3 error scopes and post-mapAsync device.lost catch GPU errors",
            })

    t22r = resp.get("t22_right", {})
    t22_ok, t22_right_errs = verify_test22_right_result(t22r)
    raw_t22_muts = resp.get("t22_mutants")
    t22_mut_name_errs = verify_expected_case_names(
        [str(m.get("name", "")) for m in raw_t22_muts if isinstance(m, dict)] if isinstance(raw_t22_muts, list) else [],
        tuple(STUB_T22_MUTANT_SPECS.keys()),
    )
    st_ok, st_errs = judge_stub_shader_text_checks(resp.get("shader_text_checks"), stub_eng_sha)
    jtst_ok, jtst_errs = judge_stub_job_time_shader_text_checks(resp.get("job_time_shader_text_checks"))
    rre_ok, rre_errs = judge_stub_record_read_error_checks(resp.get("record_read_error_checks"), stub_eng_sha)
    t22_mut_checks = []
    if isinstance(raw_t22_muts, list):
        for m in raw_t22_muts:
            ok_22, j_errs = judge_stub_t22_mutant(m, stub_eng_sha)
            unrefused = [c["name"] for c in (m.get("cases") or []) if isinstance(c, dict) and c.get("refused") is False] if isinstance(m, dict) else []
            t22_mut_checks.append({
                "test": "22",
                "name": m.get("name", "") if isinstance(m, dict) else "",
                "shader_sha256": m.get("shader_sha256", "") if isinstance(m, dict) else "",
                "status": "FAIL" if ok_22 else "PASS",
                "expected": "FAIL",
                "ok": ok_22,
                "judge_errors": j_errs,
                "measured": f"unrefused={unrefused}",
                "limit": f"exact intended refusal(s) missing; all {len(STUB_T22_RIGHT_CASES)} cases present and all others refused",
            })

    sm_mut = resp.get("small_mutants") or {}
    stub_mut_checks: dict[str, list[dict[str, Any]]] = {}
    stub_mut_name_errs: dict[str, list[str]] = {}
    for tk, exp_names, judge_fn in (
        ("t2", tuple(STUB_T2_MUTANT_SPECS.keys()), judge_stub_t2_mutant),
        ("t6", tuple(STUB_T6_MUTANT_SPECS.keys()), judge_stub_t6_mutant),
        ("t7", tuple(STUB_T7_MUTANT_SPECS.keys()), judge_stub_t7_mutant),
        ("t10", tuple(STUB_T10_MUTANT_SPECS.keys()), judge_stub_t10_mutant),
        ("t11a", tuple(STUB_T11A_MUTANT_SPECS.keys()), judge_stub_t11a_mutant),
    ):
        ctrl_sha = str(resp.get("small", {}).get(tk, {}).get("shader_sha256", ""))
        items: list[dict[str, Any]] = []
        raw_list = sm_mut.get(tk)
        n_errs = verify_expected_case_names(
            [str(m.get("name", "")) for m in raw_list if isinstance(m, dict)] if isinstance(raw_list, list) else [],
            exp_names,
        )
        stub_mut_name_errs[tk] = n_errs
        if isinstance(raw_list, list):
            for m in raw_list:
                ok_sm, j_errs, cr = judge_fn(m, ctrl_sha)
                m_res = m.get("result") if isinstance(m, dict) else None
                m_sha = m_res.get("shader_sha256", "") if isinstance(m_res, dict) else ""
                items.append({
                    "test": tk[1:],
                    "name": m.get("name", "") if isinstance(m, dict) else "",
                    "added": bool(m.get("added", False)) if isinstance(m, dict) else False,
                    "shader_sha256": m_sha,
                    "status": "FAIL" if (not cr.passed and ok_sm) else "PASS",
                    "expected": "FAIL",
                    "ok": ok_sm,
                    "judge_errors": j_errs,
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
        and st_ok
        and jtst_ok
        and rre_ok
        and t17_all_ok
        and t22_all_ok
    )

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
        if r.test == "11a" and isinstance(r.details, dict) and "near_nz_chi2" in r.details:
            extra["near_nz_chi2"] = r.details["near_nz_chi2"]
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
        "control_shader_sha256": t3_sha,
        "control_shader_hashes": t3_hashes,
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
            "control_shader_sha256": resp.get("small", {}).get(tk, {}).get("shader_sha256", ""),
            "name_errors": stub_mut_name_errs[tk],
            "results": items,
            "status": "PASS" if tk_ok else "FAIL",
            "expected": "all mutants FAIL",
        })
    _emit_and_save("stub_harness_mutants", {
        **meta,
        "test": "harness_scopes",
        "name": "Harness and device_test 3-error-scope & device-lost checks (point 8)",
        "seed": 0,
        "control_shader_sha256": t3_sha,
        "control_shader_hashes": t3_hashes,
        "name_errors": harness_name_errs,
        "results": harness_mut_checks,
        "status": "PASS" if harness_muts_ok else "FAIL",
        "expected": "all mutants FAIL",
    })
    _emit_and_save("stub_t17", {
        **meta,
        "test": "17_stub",
        "name": "Stub job size/order and uniform-recorder checks (NOT Test 17 itself)",
        "seed": planned_seed(17),
        "control_shader_sha256": stub_eng_sha,
        "name_errors": t17_name_errs,
        "results": t17_checks,
        "status": "PASS" if t17_all_ok else "FAIL",
        "expected": "right PASS, mutants FAIL",
    })
    _emit_and_save("stub_shader_text", {
        **meta,
        "test": "shader_text",
        "name": "shaderText() exact match and failure checks (gap 25)",
        "seed": 0,
        "control_shader_sha256": stub_eng_sha,
        "errors": st_errs,
        "results": resp.get("shader_text_checks"),
        "status": "PASS" if st_ok else "FAIL",
        "expected": "right PASS, extra LF FAIL, throws FAIL",
    })
    _emit_and_save("stub_job_time_shader_text", {
        **meta,
        "test": "job_time_shader_text",
        "name": "job_time shaderText() exact match and run() call count checks (gap 25)",
        "seed": planned_seed(9),
        "control_shader_sha256": stub_eng_sha,
        "errors": jtst_errs,
        "results": resp.get("job_time_shader_text_checks"),
        "status": "PASS" if jtst_ok else "FAIL",
        "expected": "right run_calls=1 ok=True, extra LF run_calls=0 ok=False, throws run_calls=0 ok=False",
    })
    _emit_and_save("stub_record_read_errors", {
        **meta,
        "test": "record_read_errors",
        "name": "runEngineJob record read error with and without filler (point 2)",
        "seed": planned_seed(9),
        "control_shader_sha256": stub_eng_sha,
        "errors": rre_errs,
        "results": resp.get("record_read_error_checks"),
        "status": "PASS" if rre_ok else "FAIL",
        "expected": "result + scopeError present, no record, fillerFound null/true",
    })
    _emit_and_save("stub_t22", {
        **meta,
        "test": "22",
        "name": "Refusals, error scopes, and 0xDEADBEEF filler",
        "seed": planned_seed(22),
        "control_shader_sha256": stub_eng_sha,
        "shader_sha256": stub_eng_sha,
        "right_pass": t22_ok,
        "right_errors": t22_right_errs,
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
        if (REPO_ROOT / ".git").exists() and _has_harness_locked_tag():
            print(f"lock 1 wrote {len(rows)} entries to {LOCK_CSV.relative_to(REPO_ROOT)} — harness-locked exists: run lock 2 next before running any locked command")
        else:
            print(f"lock 1 wrote {len(rows)} entries to {LOCK_CSV.relative_to(REPO_ROOT)}")
        return 0
    if level == "2":
        if not LOCK_CSV.exists():
            print("lock 2 refused: missing tests/LOCK.csv", file=sys.stderr)
            return 1
        if not (REPO_ROOT / ".git").exists():
            print("lock 2 refused: not a git repository", file=sys.stderr)
            return 1
        # E4 (section 10 step 5b): before harness-locked exists, LOCK.csv MUST equal the newest tests-locked* tag
        if not _has_harness_locked_tag():
            t_tag = _newest_tests_locked_tag()
            if t_tag is None:
                print("lock 2 refused: no tests-locked tag found", file=sys.stderr)
                return 1
            r_show = _git("show", f"{t_tag}:tests/LOCK.csv")
            if r_show.returncode != 0:
                print(f"lock 2 refused: failed to read tests/LOCK.csv from tag {t_tag}", file=sys.stderr)
                return 1
            if LOCK_CSV.read_text(encoding="utf-8") != r_show.stdout:
                print(f"lock 2 refused: tests/LOCK.csv differs from tag {t_tag}", file=sys.stderr)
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
    items = list(COPY_ITEMS)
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
    # Gap 6: record last commit time that touched engine/ so `page` can check dose.json freshness without .git
    r_eng_ct = _git("log", "-1", "--format=%ct", "--", "engine")
    if r_eng_ct.returncode != 0 or not r_eng_ct.stdout.strip().isdigit():
        shutil.rmtree(dest, ignore_errors=True)
        print("copy refused: could not read last commit timestamp for engine/", file=sys.stderr)
        return 1
    eng_ct = r_eng_ct.stdout.strip()
    lines = [f"commit:{commit}", f"commit_time:{eng_ct}"]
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
        layout = load_layout_json(REPO_ROOT / "engine" / "layout.json")
        fn_wgsl = _read_engine_text("functions.wgsl")
    except Exception as exc:
        _emit_and_save(f"{prefix}_ERROR", {
            "command": prefix, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "error": str(exc),
            "status": "FAIL",
        })
        return 1, False
    mode = "small_one" if only is not None else "small"
    plan, bin_routes = _build_small_plan(
        mode, fn_wgsl, gpu_table, layout=layout, t1_seed_override=t1_seed_override, small_only=only
    )
    resp = _run_in_chrome(plan, timeout_s=600, binary_routes=bin_routes)
    chrome = resp.get("chrome")
    h_errs = check_harness_response_ok(resp)
    if h_errs or not validate_chrome_version(chrome):
        _emit_and_save(f"{prefix}_ERROR", {
            "command": prefix, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "gpu": resp.get("gpu"),
            "chrome": chrome,
            "error": resp.get("error") or ("; ".join(h_errs) if h_errs else "invalid/shortened Chrome version"),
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
        if r.test == "11a" and isinstance(r.details, dict) and "near_nz_chi2" in r.details:
            extra["near_nz_chi2"] = r.details["near_nz_chi2"]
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
    *,
    jt_settings_override: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any]]:
    if isinstance(jt_settings_override, dict):
        base_st = _mk_engine_spec_settings(command, planned_seed(9), j_size, j_size, photonsPerJob=j_size)
        for k, v in jt_settings_override.items():
            if k != "runNumber":
                base_st[k] = v
        validate_seed_allowed(int(base_st["seed"]), command)
        j_eff = int(base_st.get("photonsPerJob", base_st.get("photons", j_size)))
        jt_spec = {"id": "job_time", "settings": base_st}
    else:
        j_eff = j_size
        jt_spec = {
            "id": "job_time",
            "settings": _mk_engine_spec_settings(command, planned_seed(9), j_eff, j_eff, photonsPerJob=j_eff),
        }
    jt_seed = int(jt_spec["settings"]["seed"])
    jt_plan = {
        "mode": "job_time",
        "table": gpu_table.tolist(),
        "table_sha256": table_sha256(gpu_table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "photons_per_job": j_eff,
        "job_time_spec": jt_spec,
    }
    jt_resp = _run_in_chrome(jt_plan, timeout_s=300)
    chrome = jt_resp.get("chrome")
    jt_ok, jt_errs, jt_s, inv_res = judge_job_time_result(jt_spec, jt_resp, exp_shader_sha)
    if not validate_chrome_version(chrome):
        jt_ok = False
        jt_errs.append(f"invalid/shortened Chrome version: {chrome!r}")
    saved_inputs = {"settings": jt_spec["settings"], "photons_per_job": j_eff, "suite": command}
    _emit_and_save(f"{prefix}_job_time", {
        "command": command,
        "test": "job_time",
        "name": "Single job timing (section 7.5)",
        "seed": jt_seed,
        "shader_sha256": exp_shader_sha,
        "commit": commit,
        "engine_js_sha256": eng_js_sha,
        "gpu": jt_resp.get("gpu"),
        "driver": driver,
        "chrome": chrome,
        "photons_per_job": j_eff,
        "job_time_s": jt_s if math.isfinite(jt_s) else None,
        "inputs": saved_inputs,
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
            "seed": jt_seed,
            "shader_sha256": exp_shader_sha,
            "commit": commit,
            "engine_js_sha256": eng_js_sha,
            "gpu": jt_resp.get("gpu"),
            "driver": driver,
            "chrome": chrome,
            "photons_per_job": j_eff,
            "limit": inv_res.limit,
            "measured": inv_res.measured,
            "inputs": saved_inputs,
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
        layout = load_layout_json(REPO_ROOT / "engine" / "layout.json")
        fn_wgsl = _read_engine_text("functions.wgsl")
        eng_wgsl = _read_engine_text("engine.wgsl")
    except Exception as exc:
        _emit_and_save(f"{tests_to_run}_ERROR", {
            "command": tests_to_run, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "error": str(exc),
            "status": "FAIL",
        })
        return 1
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    results: list[tuple[CheckResult, int, dict[str, Any]]] = []  # (CheckResult, seed, inputs)
    # Static checks (Gap 1: full also requires page.ts and index.html; E10: save suite in inputs)
    results.append((check_engine_wgsl_checks(eng_wgsl), 0, {}))
    results.append((check_engine_constants(REPO_ROOT / "engine", require_core_files=True, require_page_files=(tests_to_run == "full")), 0, {"suite": tests_to_run}))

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
    h_errs = check_harness_response_ok(resp)
    if h_errs or not validate_chrome_version(chrome):
        _emit_and_save(f"{tests_to_run}_ERROR", {
            "command": tests_to_run, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "shader_sha256": exp_shader_sha,
            "gpu": resp.get("gpu"), "chrome": chrome,
            "error": resp.get("error") or ("; ".join(h_errs) if h_errs else "invalid/shortened Chrome version"),
            "uncapturedError": resp.get("uncapturedError"),
            "scopeError": resp.get("scopeError"),
            "deviceLost": resp.get("deviceLost"),
            "externalViolation": resp.get("externalViolation"),
            "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    inv_passed: dict[str, bool] = {}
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
        # Point 39: check decimal words 1..7 and 10..13 of record for NaN/Inf
        rf_errs = check_record_finite(ro.record)
        if rf_errs:
            results.append((CheckResult(f"meta_{sid}", f"record finite ({sid})", False, "finite float32 words 1..7, 10..13", "; ".join(rf_errs), "0 errors"), int(sp["settings"]["seed"]), {"settings": sp["settings"], "suite": tests_to_run}))
            continue
        # Point 31: verify BigInt counters_text from harness matches raw words
        ct_errs = check_counters_text_match(data.get("counters_text"), ro.counters)
        if ct_errs:
            results.append((CheckResult(f"meta_{sid}", f"counters text ({sid})", False, "1112 BigInt text counters match raw words", "; ".join(ct_errs), "0 errors"), int(sp["settings"]["seed"]), {"settings": sp["settings"], "suite": tests_to_run}))
            continue
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            rs = spec_to_run_settings(sp, run_number_override=int(data["requested_run_number"]))
            inv_r = check_run_invariants(ro, rs, label=f"14_{sid}")
            inv_passed[sid] = inv_r.passed
            results.append((inv_r, rs.seed, {"settings": sp["settings"], "suite": tests_to_run}))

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
        fh_errs = check_harness_response_ok(fresh_resp)
        if fh_errs or not validate_chrome_version(fresh_resp.get("chrome")):
            results.append((CheckResult("14_17_fresh", "fresh Chrome profile run", False, "ok", str(fresh_resp.get("error") or ("; ".join(fh_errs) if fh_errs else "invalid Chrome version")), "ok"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
        else:
            fd = fresh_resp.get("engine", {}).get("17_fresh")
            fm_errs = verify_engine_run_meta(fresh_spec, fd, exp_shader_sha)
            if fm_errs:
                results.append((CheckResult("meta_17_fresh", "run metadata (17_fresh)", False, "presence, shader hash, jobs, settings", "; ".join(fm_errs), "0 errors"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
            else:
                try:
                    fro = decode_run_output_b64(fd["result_b64"], fd["record_b64"], bool(fd.get("fillerFound")))
                    fct_errs = check_record_finite(fro.record) + check_counters_text_match(fd.get("counters_text"), fro.counters)
                except Exception as exc:
                    fro = None
                    fct_errs = [f"decode_error:{type(exc).__name__}"]
                if fro is None or fct_errs:
                    results.append((CheckResult("meta_17_fresh", "counters text (17_fresh)", False, "valid buffers, finite record, and 1112 BigInt text counters", "; ".join(fct_errs), "0 errors"), planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))
                else:
                    decoded["17_fresh"] = fro
                    inv_f = check_run_invariants(fro, spec_to_run_settings(fresh_spec, run_number_override=int(fd["requested_run_number"])), label="14_17_fresh")
                    inv_passed["17_fresh"] = inv_f.passed
                    results.append((inv_f, planned_seed(17), {"settings": fresh_spec["settings"], "suite": "full"}))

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
            rs15b_d12 = spec_to_run_settings(spec_map["15b_d12"])
            ref15b_d12 = simulate(rs15b_d12, exp_table, mode="f64")
            results.append((check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"], ref15b_d12, start_energy_d12=rs15b_d12.start_energy), planned_seed(15), {}))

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
                "status": test9_counters_status(r9.passed, inv_passed.get("9", False)),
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
        t22_h_errs = check_harness_response_ok(t22_resp)
        t22r = t22_resp.get("t22_right", {})
        t22_r_ok, t22_r_errs = verify_test22_right_result(t22r)
        t22_ok = (not t22_h_errs) and t22_r_ok and validate_chrome_version(t22_resp.get("chrome"))
        results.append((CheckResult(
            "22", "Refusals", t22_ok,
            "all 37 refusals and 6 error scopes enforced",
            "OK" if t22_ok else str(t22_h_errs or t22_r_errs or t22r.get("failures") or t22_resp.get("error") or t22_resp.get("scopeError") or "invalid Chrome version"),
            "0 failures",
        ), planned_seed(22), {}))

    for r, r_seed, r_inputs in results:
        extra_fields: dict[str, Any] = {}
        if r.test == "constants" and isinstance(r.details, dict):
            extra_fields["page_ts_unsourced_numbers"] = r.details.get("page_ts_unsourced_numbers", [])
            extra_fields["index_html_unsourced_numbers"] = r.details.get("index_html_unsourced_numbers", [])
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


def _supported_again_sub_ids() -> set[str]:
    """All engine spec IDs emitted by quick, big, and full (for 14_<id> and meta_<id> replay in `again`)."""
    specs_full, _, _, fresh_spec = _build_engine_specs(
        "again",
        "full",
        200_000,
        secret8=4_000_000,
        t18_params=(100.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    )
    ids = {sp["id"] for sp in specs_full}
    if fresh_spec is not None:
        ids.add(fresh_spec["id"])
    return ids


def all_emittable_suite_test_names() -> tuple[str, ...]:
    """Every `test` name that small, quick, big, or full can write to results/tests/ (E7)."""
    small_names = ["1", "2", "3", "4", "5", "6", "7", "10", "11a", "15a", "small"]
    static_names = ["15_static", "constants"]
    timing_names = ["job_time", "14_job_time", "meta_job_time"]
    engine_names = [
        "8", "8a", "8b", "8c", "9", "11b", "12", "13",
        "15b", "15c", "16a", "16b", "16c", "16d",
        "17s", "17f", "17_wg_info", "18", "20", "22",
    ]
    sub_ids = sorted(_supported_again_sub_ids())
    per_run = [f"meta_{sid}" for sid in sub_ids] + [
        f"14_{sid}" for sid in sub_ids if sid not in ("15b_e5", "15b_t5", "15b_d12")
    ]
    return tuple(small_names + static_names + timing_names + engine_names + per_run)


def resolve_again_route(test_id: str) -> str:
    """Return routing category for `again`, or raise RuntimeError if unsupported (E7)."""
    if test_id in ("1", "2", "3", "4", "5", "6", "7", "10", "11a", "15a"):
        return "small_one"
    if test_id == "small":
        return "small_all"
    if test_id in ("15_static", "constants"):
        return test_id
    if test_id in ("job_time", "14_job_time", "meta_job_time"):
        return "job_time"
    if test_id == "22":
        return "22"
    if test_id == "17_wg_info":
        return "17_wg_info"
    if test_id in ("8", "8a", "8b", "8c", "9", "11b", "12", "13", "15b", "15c", "16a", "16b", "16c", "16d", "17s", "17f", "18", "20"):
        return "engine"
    if test_id.startswith("14_") or test_id.startswith("meta_"):
        sub_id = test_id[3:] if test_id.startswith("14_") else test_id[5:]
        if sub_id in _supported_again_sub_ids():
            return "engine_per_run"
    raise RuntimeError(f"Unsupported test id for again: {test_id!r}")


def _run_single_engine_again(test_id: str, seed: int, inputs: dict[str, Any], *, prefix: str) -> int:
    """Run one engine test (or Test 22 / job_time / 17_wg_info / meta_* / 14_*) for `again` using the shared spec builder."""
    route = resolve_again_route(test_id)
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    exp_table = load_table()
    try:
        gpu_table = _load_engine_table_bin()
        layout = load_layout_json(REPO_ROOT / "engine" / "layout.json")
        fn_wgsl = _read_engine_text("functions.wgsl")
        eng_wgsl = _read_engine_text("engine.wgsl")
    except Exception as exc:
        _emit_and_save(f"{prefix}_t{test_id}_ERROR", {
            "command": prefix, "test": test_id, "seed": seed,
            "commit": commit, "driver": driver, "engine_js_sha256": eng_js_sha,
            "error": str(exc), "status": "FAIL",
        })
        return 1
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    if route == "15_static":
        r = check_engine_wgsl_checks(eng_wgsl)
        _emit_and_save(f"{prefix}_t{test_id}", {
            "command": prefix, "test": test_id, "name": r.name, "seed": 0,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "driver": driver, "limit": r.limit, "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
        })
        return 0 if r.passed else 1
    if route == "constants":
        orig_suite = str(inputs.get("suite") or "")
        req_page = orig_suite in ("full", "page")
        r = check_engine_constants(REPO_ROOT / "engine", require_core_files=True, require_page_files=req_page)
        _emit_and_save(f"{prefix}_t{test_id}", {
            "command": prefix, "test": test_id, "name": r.name, "seed": 0,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "driver": driver, "limit": r.limit, "measured": r.measured,
            "inputs": {"suite": orig_suite},
            "page_ts_unsourced_numbers": (r.details or {}).get("page_ts_unsourced_numbers", []),
            "index_html_unsourced_numbers": (r.details or {}).get("index_html_unsourced_numbers", []),
            "status": "PASS" if r.passed else "FAIL",
        })
        return 0 if r.passed else 1
    if route == "job_time":
        # E7: measure 1 job again with the saved settings, including saved photons_per_job and seed
        saved_st = inputs.get("settings") if isinstance(inputs.get("settings"), dict) else None
        raw_j = (
            inputs.get("photons_per_job")
            if inputs.get("photons_per_job") is not None
            else (saved_st.get("photonsPerJob") if isinstance(saved_st, dict) and saved_st.get("photonsPerJob") is not None else j_size)
        )
        saved_j = int(raw_j)
        if saved_j < 1:
            raise RuntimeError(f"Invalid saved photons_per_job for again: {raw_j!r}")
        if saved_st is not None:
            jt_override = dict(saved_st)
            jt_override.setdefault("seed", seed)
            jt_override.setdefault("photons", saved_j)
            jt_override.setdefault("photonsPerJob", saved_j)
        else:
            jt_override = _mk_engine_spec_settings("again", seed, saved_j, saved_j, photonsPerJob=saved_j)
        jt_ok, _ = _run_job_time_check(
            "again", prefix, gpu_table, layout, fn_wgsl, eng_wgsl,
            exp_shader_sha, commit, eng_js_sha, driver, saved_j,
            jt_settings_override=jt_override,
        )
        return 0 if jt_ok else 1
    if route == "22":
        t22_resp = _run_in_chrome({
            "mode": "t22", "table": gpu_table.tolist(), "table_sha256": table_sha256(gpu_table),
            "layout": layout, "functions_wgsl": fn_wgsl, "shaders": {},
        }, timeout_s=300)
        t22_h_errs = check_harness_response_ok(t22_resp)
        t22r = t22_resp.get("t22_right", {})
        t22_r_ok, t22_r_errs = verify_test22_right_result(t22r)
        ok = (not t22_h_errs) and t22_r_ok and validate_chrome_version(t22_resp.get("chrome"))
        _emit_and_save(f"{prefix}_t22", {
            "command": prefix, "test": "22", "name": "Refusals", "seed": seed,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": t22_resp.get("gpu"), "driver": driver, "chrome": t22_resp.get("chrome"),
            "limit": "all 37 refusals and 6 error scopes enforced",
            "measured": "OK" if ok else str(t22_h_errs or t22_r_errs or t22r.get("failures") or t22_resp.get("error") or t22_resp.get("scopeError") or t22_resp.get("externalViolation") or "invalid Chrome version"),
            "status": "PASS" if ok else "FAIL",
        })
        return 0 if ok else 1

    # Single source of truth: pull specs from _build_engine_specs!
    suite_kind = str(inputs.get("suite") or ("full" if test_id in ("17f", "17_wg_info") else ("quick" if test_id == "17s" else "full")))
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
    elif test_id in ("17s", "17f", "17_wg_info"):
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
    elif test_id == "17_wg_info":
        specs = [spec_by_id["17_J"], spec_by_id["17_wg32"], spec_by_id["17_wg128"]]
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
    h_errs = check_harness_response_ok(resp)
    if h_errs or not validate_chrome_version(chrome):
        _emit_and_save(f"{prefix}_t{test_id}_ERROR", {
            "command": prefix, "test": test_id, "seed": seed, "inputs": inputs,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": chrome,
            "error": resp.get("error") or ("; ".join(h_errs) if h_errs else "invalid/shortened Chrome version"),
            "scopeError": resp.get("scopeError"),
            "externalViolation": resp.get("externalViolation"),
            "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    inv_passed: dict[str, bool] = {}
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
        # Point 39: check decimal words 1..7 and 10..13 of record for NaN/Inf
        rf_errs = check_record_finite(ro.record)
        if rf_errs:
            checks.append(CheckResult(test_id, f"record finite ({sid})", False, "finite float32 words 1..7, 10..13", "; ".join(rf_errs), "0 errors"))
            continue
        ct_errs = check_counters_text_match(d.get("counters_text"), ro.counters)
        if ct_errs:
            checks.append(CheckResult(test_id, f"counters_text ({sid})", False, "1112 BigInt text counters match raw words", "; ".join(ct_errs), "0 errors"))
            continue
        decoded[sid] = ro
        if test_id == f"meta_{sid}":
            checks.append(CheckResult(test_id, f"run metadata ({sid})", True, "presence, shader hash, jobs, settings, finite record", "OK", "0 errors"))
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            inv_r = check_run_invariants(ro, spec_to_run_settings(sp, run_number_override=int(d["requested_run_number"])), label=f"14_{sid}")
            inv_passed[sid] = inv_r.passed
            checks.append(inv_r)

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
        fh_errs = check_harness_response_ok(fresh_resp)
        if fh_errs or not validate_chrome_version(fresh_resp.get("chrome")):
            checks.append(CheckResult("14_17_fresh", "fresh Chrome profile run", False, "ok", str(fresh_resp.get("error") or ("; ".join(fh_errs) if fh_errs else "invalid Chrome version")), "ok"))
        else:
            fd = fresh_resp.get("engine", {}).get("17_fresh")
            fm_errs = verify_engine_run_meta(fresh_spec, fd, exp_shader_sha)
            if fm_errs:
                checks.append(CheckResult("meta_17_fresh", "run metadata (17_fresh)", False, "valid run", "; ".join(fm_errs), "0 errors"))
            else:
                try:
                    fro = decode_run_output_b64(fd["result_b64"], fd["record_b64"], bool(fd.get("fillerFound")))
                    fct_errs = check_record_finite(fro.record) + check_counters_text_match(fd.get("counters_text"), fro.counters)
                except Exception as exc:
                    fro = None
                    fct_errs = [f"decode_error:{type(exc).__name__}"]
                if fro is None or fct_errs:
                    checks.append(CheckResult("meta_17_fresh", "counters text (17_fresh)", False, "valid buffers, finite record, and 1112 BigInt text counters", "; ".join(fct_errs), "0 errors"))
                else:
                    decoded["17_fresh"] = fro
                    if test_id == "meta_17_fresh":
                        checks.append(CheckResult(test_id, "run metadata (17_fresh)", True, "presence, shader hash, jobs, settings, finite record", "OK", "0 errors"))
                    inv_f = check_run_invariants(fro, spec_to_run_settings(fresh_spec, run_number_override=int(fd["requested_run_number"])), label="14_17_fresh")
                    inv_passed["17_fresh"] = inv_f.passed
                    checks.append(inv_f)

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
                "status": test9_counters_status(r9.passed, inv_passed.get("9", False)),
            })
        elif test_id == "11b":
            checks.append(check_test11b_engine(decoded["11b"], tuple(specs[0]["settings"]["direction"])))
        elif test_id == "12":
            checks.append(check_test12_hits(decoded["12"]))
        elif test_id == "13":
            checks.append(check_test13_cutoff(decoded["13"]))
        elif test_id == "15b":
            sp_d12 = next(sp for sp in specs if sp["id"] == "15b_d12")
            rs15b_d12 = spec_to_run_settings(sp_d12)
            ref15b_d12 = simulate(rs15b_d12, exp_table, mode="f64")
            checks.append(check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"], ref15b_d12, start_energy_d12=rs15b_d12.start_energy))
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
        elif test_id == "17_wg_info":
            wg_info: dict[str, Any] = {}
            for wk in ("17_wg32", "17_wg128"):
                wr = check_test17_same_bits(decoded["17_J"], [(wk, decoded[wk])], label=wk)
                wg_info[wk] = {"identical": wr.passed, "note": wr.measured}
            _emit_and_save(f"{prefix}_t17_wg_info", {
                "command": prefix,
                "test": "17_wg_info",
                "name": "Workgroup size 32 and 128 (info only, NOT pass/fail)",
                "seed": seed,
                "shader_sha256": exp_shader_sha,
                "commit": commit,
                "engine_js_sha256": eng_js_sha,
                "gpu": resp.get("gpu"),
                "driver": driver,
                "chrome": resp.get("chrome"),
                "info": wg_info,
                "status": "INFO",
            })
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
    if test_id == "constants" and "suite" not in inputs and data.get("command"):
        inputs["suite"] = str(data.get("command"))
    if test_id in ("job_time", "14_job_time", "meta_job_time") and "photons_per_job" not in inputs and data.get("photons_per_job") is not None:
        inputs["photons_per_job"] = data.get("photons_per_job")
    print(f"again: re-running test {test_id} with saved seed={seed}")

    route = resolve_again_route(test_id)
    if route == "small_all":
        return cmd_small(prefix="again")
    if route == "small_one":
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
    dose_mtime = dose_path.stat().st_mtime
    dose_time_iso = datetime.fromtimestamp(dose_mtime).isoformat(timespec="seconds")
    dose_sha256 = sha256_file(dose_path)

    # Gap 1: page runs engine constants check requiring both core and page files (page.ts, index.html)
    const_res = check_engine_constants(REPO_ROOT / "engine", require_core_files=True, require_page_files=True)
    if not const_res.passed:
        errs.append(f"constants check failed: {const_res.measured}")

    # Gap 6: verify dose.json is NOT older than the last commit that changed engine/
    engine_commit_time: int | None = None
    if (REPO_ROOT / ".git").exists():
        r_ct = _git("log", "-1", "--format=%ct", "--", "engine")
        if r_ct.returncode != 0 or not r_ct.stdout.strip().isdigit():
            errs.append("could not determine last commit timestamp for engine/")
        else:
            engine_commit_time = int(r_ct.stdout.strip())
    else:
        if not COMMIT_TXT.exists():
            errs.append("missing commit.txt in clean copy")
        else:
            for line in COMMIT_TXT.read_text(encoding="utf-8").splitlines():
                if line.startswith("commit_time:"):
                    val_t = line.split(":", 1)[1].strip()
                    if val_t.isdigit():
                        engine_commit_time = int(val_t)
                    break
            if engine_commit_time is None:
                errs.append("commit.txt missing valid commit_time")
    if engine_commit_time is not None and dose_mtime < float(engine_commit_time):
        errs.append("dose.json is older than the last commit that changed engine/")

    # Gap 6: compute current shader_sha256 and engine_js_sha256 to match test9_counters
    exp_shader_sha = ""
    eng_js_sha = ""
    try:
        layout_p = REPO_ROOT / "engine" / "layout.json"
        fn_p = REPO_ROOT / "engine" / "functions.wgsl"
        eng_p = REPO_ROOT / "engine" / "engine.wgsl"
        if layout_p.is_file() and fn_p.is_file() and eng_p.is_file():
            exp_shader_sha = _expected_final_shader_sha256(
                json.loads(layout_p.read_text(encoding="utf-8")),
                fn_p.read_text(encoding="utf-8"),
                eng_p.read_text(encoding="utf-8"),
            )
        else:
            errs.append("missing engine shader/layout files for hash check")
        eng_js_sha = _rebuild_ts()
        if not eng_js_sha or eng_js_sha == "missing":
            errs.append("missing build/engine/engine.js for hash check")
    except Exception as exc:
        errs.append(f"failed to compute current engine hashes: {exc}")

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
    c_int: list[int] = []
    if (
        not isinstance(counters, list) or len(counters) != 1112
        or not isinstance(curve, list) or len(curve) != 30
        or not isinstance(picture, list) or len(picture) != 900
    ):
        errs.append("wrong array lengths")
    else:
        # Point 35 (section 7.5): each of the 1,112 counters MUST be canonical decimal text (never plain JSON numbers)
        bad_counter_idx: list[int] = []
        for idx, x in enumerate(counters):
            parsed = parse_canonical_uint_str(x)
            if parsed is None:
                bad_counter_idx.append(idx)
            else:
                c_int.append(parsed)
        if bad_counter_idx:
            errs.append(f"non-canonical or non-text counter(s) at idx {bad_counter_idx[:5]}")
        elif photons > 0:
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
        t9_counters = t9.get("counters")
        t9_parsed = [parse_canonical_uint_str(x) for x in t9_counters] if isinstance(t9_counters, list) and len(t9_counters) == 1112 else None
        t9_shader = t9.get("shader_sha256")
        t9_js = t9.get("engine_js_sha256")
        if t9.get("status") != "PASS":
            errs.append("latest test9_counters file did not PASS")
        elif t9.get("seed") != planned_seed(9) or t9.get("photons") != 14_000_000:
            errs.append("latest test9_counters file has wrong seed or photons")
        elif not isinstance(t9_shader, str) or not t9_shader or t9_shader != exp_shader_sha:
            errs.append("latest test9_counters shader_sha256 missing or differs from current shader")
        elif not isinstance(t9_js, str) or not t9_js or t9_js != eng_js_sha:
            errs.append("latest test9_counters engine_js_sha256 missing or differs from current engine.js")
        elif t9_parsed is None or any(x is None for x in t9_parsed):
            errs.append("latest test9_counters file has invalid counters")
        elif len(c_int) == 1112 and (t9_parsed != c_int or t9_counters != counters):
            errs.append("counters differ from test 9")
    ok = len(errs) == 0
    page_details = const_res.details if isinstance(const_res.details, dict) else {}
    _emit_and_save("page", {
        "command": "page",
        "file": str(dose_path),
        "dose_time": dose_time_iso,
        "dose_mtime": dose_mtime,
        "dose_sha256": dose_sha256,
        "engine_commit_time": engine_commit_time,
        "shader_sha256": exp_shader_sha,
        "engine_js_sha256": eng_js_sha,
        "seed": raw_seed,
        "photons": raw_photons,
        "page_ts_unsourced_numbers": page_details.get("page_ts_unsourced_numbers", []),
        "index_html_unsourced_numbers": page_details.get("index_html_unsourced_numbers", []),
        "status": "PASS" if ok else "FAIL",
        "errors": errs,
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
    if "recorder_error" in joined:
        return "recorder_error"
    if "job_count" in joined or "job_order" in joined or "job_photons" in joined or "job_workgroups" in joined or "job_dispatch" in joined or "no_jobs" in joined:
        return "job_mismatch"
    if "settings" in joined or "requested_run_number" in joined:
        return "settings_mismatch"
    if "device_lost" in joined or "devicelost" in joined:
        return "device_lost"
    if "scope_error" in joined or "scopeerror" in joined:
        return "scope_error"
    if "uncaptured_error" in joined or "uncapturederror" in joined:
        return "uncaptured_error"
    if "external_request" in joined:
        return "external_request"
    if "filler" in joined:
        return "missing_filler_status"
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

        # Point 2 & 38: classify GPU/external errors strictly (never coerce missing to False)
        dev_lost_raw = data.get("deviceLost")
        scope_err_raw = data.get("scopeError")
        uncap_err_raw = data.get("uncapturedError")
        ext_err_raw = data.get("externalViolation")
        has_dev_lost = dev_lost_raw is True
        has_scope_err = isinstance(scope_err_raw, str) and bool(scope_err_raw.strip())
        has_uncap_err = isinstance(uncap_err_raw, str) and bool(uncap_err_raw.strip())
        has_gpu_err = has_dev_lost or has_scope_err or has_uncap_err
        has_ext_err = isinstance(ext_err_raw, str) and bool(ext_err_raw.strip())
        if has_dev_lost:
            other_err_kind: str | None = "device_lost"
        elif has_uncap_err:
            other_err_kind = "uncaptured_error"
        elif has_scope_err:
            other_err_kind = "scope_error"
        elif has_ext_err:
            other_err_kind = "external_request"
        else:
            other_err_kind = None

        filler_raw = data.get("fillerFound")
        filler_is_bool = isinstance(filler_raw, bool)
        # [Sabian, confirmed 27 Dec] Point 2: filler together with a lost card or WebGPU error means NOT complete -> NOT FINISHED
        if filler_is_bool and filler_raw is True and has_gpu_err:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "device_lost"]
            return 409, {"stop": True, "reason": "incomplete_gpu_error"}

        # Point 2: check EVERY rule of 9.2 that can be checked with what is there FIRST!
        broken_92_tags: list[str] = []
        if filler_is_bool and filler_raw is True and not has_gpu_err:
            broken_92_tags.append(f"run {i}: rule_92:filler_left")

        req_rn = data.get("requested_run_number")
        req_rn_valid = isinstance(req_rn, int) and not isinstance(req_rn, bool) and (0 <= req_rn <= 0xFFFFFFFF)

        ro_res: RunOutput | None = None
        res_b64 = data.get("result_b64")
        if isinstance(res_b64, str):
            try:
                ro_res = decode_result_only_b64(res_b64, filler_found=(filler_raw is True))
            except Exception:
                ro_res = None

        if ro_res is not None:
            inv = check_run_invariants(
                ro_res,
                spec_to_run_settings(sp, run_number_override=(req_rn if req_rn_valid else 0)),
                label=f"{command}_{sid}",
                check_run_number=req_rn_valid,
                check_filler=False,
            )
            if not inv.passed:
                m_txt = inv.measured.lower()
                for key, tag in (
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
                        broken_92_tags.append(f"run {i}: {tag}")
                if not broken_92_tags:
                    broken_92_tags.append(f"run {i}: rule_92:invariant_failed")

        if broken_92_tags:
            _write_attempt_failed(eng_dir, i, broken_92_tags)
            state["outcome"] = "failed"
            state["rules"] = broken_92_tags
            return 422, {"stop": True, "reason": "rule_92_failed"}

        # No checkable 9.2 rule was broken; if anything needed by 9.2 or completeness is missing -> NOT FINISHED, no failed.json, run NOT saved
        if ro_res is None:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "decode_error"}

        rec_b64 = data.get("record_b64")
        if not isinstance(rec_b64, str):
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "missing_record"}
        try:
            ro_res.record = decode_record_b64(rec_b64)
        except Exception:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "decode_error"]
            return 409, {"stop": True, "reason": "decode_error"}
        ro = ro_res

        if not filler_is_bool:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "missing_filler_status"]
            return 409, {"stop": True, "reason": "missing_filler_status"}

        if not req_rn_valid:
            state["outcome"] = "not_finished"
            state["rules"] = [other_err_kind or "missing_requested_run_number"]
            return 409, {"stop": True, "reason": "missing_requested_run_number"}

        # Section 11.1 (point 39, Sabian 2 Jan 2027): NaN or Inf in record decimal words of a complete result -> attempt failed, even if another error also occurred (no numbers in rule text)
        if check_record_finite(ro.record):
            fail_tag = f"run {i}: record_non_finite"
            _write_attempt_failed(eng_dir, i, [fail_tag])
            state["outcome"] = "failed"
            state["rules"] = [fail_tag]
            return 422, {"stop": True, "reason": "record_non_finite"}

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

        # Section 9.1 (points 10 & 38): shader hash, jobs/workgroups, settings, and strict status fields while 9.2 holds -> NOT FINISHED without failed.json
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
    if check_harness_response_ok(resp):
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


class _ComparisonReservedError(RuntimeError):
    pass


def _make_commit_validator(tag: str, paths: list[str]) -> Any:
    """Point 4 (§11.1): verify each saved commit is hex-only, uniquely one commit in this repo,
    and has no difference from `tag` in `paths` (log commits in between are allowed)."""
    hex_re = re.compile(r"[0-9a-fA-F]{4,40}")
    oid_re = re.compile(r"[0-9a-f]{40}")
    cache: dict[str, str | None] = {}

    def _validate(commit_str: str) -> str | None:
        if commit_str in cache:
            return cache[commit_str]
        if not hex_re.fullmatch(commit_str):
            cache[commit_str] = "invalid_commit_hex"
            return cache[commit_str]
        r_rev = _git("rev-parse", "--verify", "--quiet", "--end-of-options", f"{commit_str}^{{commit}}")
        full_oid = r_rev.stdout.strip().lower()
        if r_rev.returncode != 0 or not oid_re.fullmatch(full_oid) or not full_oid.startswith(commit_str.lower()):
            cache[commit_str] = "commit_not_found_or_ambiguous"
            return cache[commit_str]
        r_diff = _git("diff", "--quiet", tag, full_oid, "--", *paths)
        if r_diff.returncode != 0:
            cache[commit_str] = "commit_paths_differ_from_tag"
            return cache[commit_str]
        cache[commit_str] = None
        return None

    return _validate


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

        # Point 1 (§11.4, [Sabian]): check BOTH finished comparison and unresolved start reservation BEFORE running or touching any file!
        comp_path = REPO_ROOT / "results" / "b1" / f"comparison_attempt_{attempt}.json"
        start_path = REPO_ROOT / "results" / "b1" / f"comparison_started_attempt_{attempt}.json"
        if comp_path.exists():
            print("b1 refused: comparison file already exists (never overwritten)", file=sys.stderr)
            return 1
        if start_path.exists():
            print("b1 refused: comparison already started for this attempt (unresolved reservation)", file=sys.stderr)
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

        # Point 1 (§11.4): atomically and exclusively reserve the attempt AFTER all pre-checks pass, BEFORE first interval!
        def _reserve_b1_comparison() -> None:
            if comp_path.exists():
                raise _ComparisonReservedError("comparison file already exists (never overwritten)")
            start_obj = {
                "attempt": attempt,
                "tag": tag,
                "commit": commit,
                "date": datetime.now().isoformat(timespec="seconds"),
            }
            try:
                _save_json_exclusive(start_path, start_obj)
            except FileExistsError:
                raise _ComparisonReservedError("comparison already started for this attempt")

        try:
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
                commit_validator=_make_commit_validator(tag, B1_PATHS),
                on_before_intervals=_reserve_b1_comparison,
                check_g4_beam_cm=False,
                check_geometry=True,
                check_92_full=True,
            )
        except _ComparisonReservedError as exc:
            print(f"b1 refused: {exc}", file=sys.stderr)
            return 1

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
            _emit_and_save_text("hidden", "FAIL\nNoise rule: FAIL\n")
            return 1

        g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
        if g4_errs:
            _print_rules_only("hidden refused (Geant4)", g4_errs)
            _emit_and_save_text("hidden", "FAIL\nNoise rule: FAIL\n")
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
                _emit_and_save_text("hidden", "FAIL\nNoise rule: FAIL\n")
                return 1

        eng_runs: list[dict[str, Any]] = []
        for i in range(10):
            try:
                eng_runs.append(load_json_strict(eng_dir / f"run_{i}.json"))
            except Exception as exc:
                rules = [f"run {i}: load_error:{type(exc).__name__}"]
                _print_rules_only("hidden failed", rules)
                _emit_and_save_text("hidden", "FAIL\nNoise rule: FAIL\n")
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
            commit_validator=_make_commit_validator(tag, ["engine"]),
            check_geometry=True,
            check_92_full=True,
        )
        if res.get("pre_errors"):
            rules = [str(x) for x in res["pre_errors"]]
            if any("rule_92:" in r for r in rules):
                _write_attempt_failed(eng_dir, None, rules[:10])
            _print_rules_only("hidden pre-comparison failed", rules)
            _emit_and_save_text("hidden", "FAIL\nNoise rule: FAIL\n")
            return 1

        # Section 10 & 13 (Gap 8): ONLY PASS or FAIL for each slice + Noise rule line (no numbers!)
        lines = ["PASS" if res["pass"] else "FAIL"]
        for s in res.get("slices", []):
            lines.append("PASS" if s["pass"] else "FAIL")
        lines.append("Noise rule: " + ("PASS" if res["noise_ok"] else "FAIL"))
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
