"""Test runner for Project 3 WebDose (METHODOLOGY.md §3, §4, §9, §10, §11, §13).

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
import struct
import subprocess
import sys
import threading
import time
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
    check_engine_runs_list,
    check_geant4_folder,
    compare_b1,
    load_json_strict,
    run_selftest as run_b1_stats_selftest,
)
from checks import (
    CheckResult,
    check_engine_constants,
    check_engine_wgsl_checks,
    check_run_invariants,
    check_test1_philox,
    check_test2_unit,
    check_test4_table,
    check_test5_add64,
    check_test6_photon_numbers,
    check_test7_start_square,
    check_test8_record,
    check_test9_no_hit,
    check_test10_scatter,
    check_test11a_turn,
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
    planned_seed,
    validate_seed_allowed,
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
    RECORD_PHOTONS,
    RECORD_WORDS,
    RESULT_WORDS,
    SLICE_MASS_G,
    SLICES,
    W_COMPTON,
    W_CUTOFF,
    W_ERRORS,
    W_FINISHED,
    W_FIRST_HITS,
    W_LEFT,
    W_NO_HIT,
    W_PHOTOELECTRIC,
    W_PHOTONS,
    W_RUN_NUMBER,
    W_SEED,
    RunOutput,
    RunSettings,
    draws_vec,
    in_range_vec,
    load_table,
    sha256_file,
    simulate,
    table_sha256,
)
from wrong_versions import run_all_selftests

RESULTS_TESTS_DIR = REPO_ROOT / "results" / "tests"
LOCK_CSV = REPO_ROOT / "tests" / "LOCK.csv"
COMMIT_TXT = REPO_ROOT / "commit.txt"
CHROME_EXE = "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"
NVIDIA_SMI = "/mnt/c/Windows/System32/nvidia-smi.exe"
PORT = 8765

# Section 10: files excluded from lock 1 (added in lock 2)
LOCK2_EXCLUDED_TOP = {"harness.ts", "harness.html", "device_test.ts", "shaders", "LOCK.csv"}


# ---------------------------------------------------------------------------
# Helpers: git, hashing, lock, clean-copy, Chrome, tsc
# ---------------------------------------------------------------------------

def _ts() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _write_result_file(prefix: str, data: dict[str, Any]) -> Path:
    """Write a unique result file in results/tests/, never overwriting."""
    RESULTS_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = _ts()
    safe_prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", prefix)
    cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}.json"
    idx = 1
    while cand.exists():
        cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}_{idx}.json"
        idx += 1
    text = json.dumps(data, indent=2) + "\n"
    cand.write_text(text, encoding="utf-8")
    print(f"[saved] {cand.relative_to(REPO_ROOT)}")
    return cand


def _emit_and_save(prefix: str, payload: dict[str, Any]) -> Path:
    """Print identical text to screen and file (section 10)."""
    RESULTS_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = _ts()
    safe_prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", prefix)
    cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}.json"
    idx = 1
    while cand.exists():
        cand = RESULTS_TESTS_DIR / f"{safe_prefix}_{ts}_{idx}.json"
        idx += 1
    text = json.dumps(payload, indent=2) + "\n"
    cand.write_text(text, encoding="utf-8")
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
    for cmd in (NVIDIA_SMI, "nvidia-smi"):
        try:
            r = subprocess.run(
                [cmd, "--query-gpu=driver_version", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip().splitlines()[0].strip()
        except Exception:
            continue
    return "unknown"


def _read_photons_per_job() -> int:
    c_csv = REPO_ROOT / "engine" / "constants.csv"
    if c_csv.exists():
        with open(c_csv, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if (row.get("name") or "").strip() == "photons_per_job":
                    return int(float(row["value"]))
    return 200_000


def _collect_lock1_files() -> list[Path]:
    files: list[Path] = []
    tests_dir = REPO_ROOT / "tests"
    for p in sorted(tests_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel_tests = p.relative_to(tests_dir)
        if rel_tests.parts[0] in LOCK2_EXCLUDED_TOP:
            continue
        files.append(p)
    for extra in ("METHODOLOGY.md", "B1_TEST.md", "geant4-reference/tables/water.csv"):
        ep = REPO_ROOT / extra
        if ep.exists():
            files.append(ep)
    return sorted(set(files))


def _collect_lock2_extra_files() -> list[Path]:
    files: list[Path] = []
    tests_dir = REPO_ROOT / "tests"
    for nm in ("harness.ts", "harness.html", "device_test.ts"):
        p = tests_dir / nm
        if p.exists():
            files.append(p)
    shaders_dir = tests_dir / "shaders"
    if shaders_dir.is_dir():
        for p in sorted(shaders_dir.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                files.append(p)
    return sorted(set(files))


def _read_lock_csv() -> dict[str, str]:
    if not LOCK_CSV.exists():
        raise RuntimeError(f"Missing {LOCK_CSV}")
    out: dict[str, str] = {}
    with open(LOCK_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["file"]] = row["sha256"]
    return out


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

    if COMMIT_TXT.exists() and not (REPO_ROOT / ".git").exists():
        lines = COMMIT_TXT.read_text(encoding="utf-8").splitlines()
        for line in lines[1:]:
            if not line.strip():
                continue
            exp_sha, rel = line.split("  ", 1)
            p = REPO_ROOT / rel
            if not p.exists() or sha256_file(p) != exp_sha:
                raise RuntimeError(f"commit.txt mismatch: {rel}")
        return

    # In git repo: verify LOCK.csv equals newest lock tag if one exists
    newest_tag = _newest_lock_tag()
    if newest_tag is not None:
        r = _git("show", f"{newest_tag}:tests/LOCK.csv")
        if r.returncode != 0:
            raise RuntimeError(f"Failed to read LOCK.csv from tag {newest_tag}")
        if r.stdout != LOCK_CSV.read_text(encoding="utf-8"):
            raise RuntimeError(f"tests/LOCK.csv differs from newest lock tag {newest_tag}")


def _newest_lock_tag() -> str | None:
    r = _git("tag", "--sort=-committerdate", "--list", "tests-locked*", "harness-locked*")
    if r.returncode != 0:
        return None
    tags = [t.strip() for t in r.stdout.splitlines() if t.strip()]
    return tags[0] if tags else None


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


# ---------------------------------------------------------------------------
# Local web server (CSP: default-src 'self') + Chrome launcher
# ---------------------------------------------------------------------------

def _run_in_chrome(plan: dict[str, Any], *, timeout_s: int = 300) -> dict[str, Any]:
    received: dict[str, Any] = {}
    external_violation: list[str] = []
    done = threading.Event()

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
    try:
        if not done.wait(timeout=timeout_s):
            raise RuntimeError(f"Timed out after {timeout_s}s waiting for Chrome harness result")
    finally:
        httpd.shutdown()
        httpd.server_close()
        try:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)
        except Exception:
            pass

    if external_violation:
        raise RuntimeError(f"External request attempted: {external_violation}")
    return received["data"]


def _b64_to_u32(s: str) -> np.ndarray:
    raw = base64.b64decode(s)
    return np.frombuffer(raw, dtype="<u4").copy()


def _decode_run_output(res_b64: str, rec_b64: str, filler_found: bool) -> RunOutput:
    w = _b64_to_u32(res_b64)
    if w.size != RESULT_WORDS:
        raise ValueError(f"Expected {RESULT_WORDS} result words, got {w.size}")
    lo = w[0:2224:2].astype(np.uint64)
    hi = w[1:2224:2].astype(np.uint64)
    counters = lo + (hi << np.uint64(32))
    rec = _b64_to_u32(rec_b64).reshape(RECORD_PHOTONS, RECORD_WORDS)
    return RunOutput(
        counters=counters,
        first_hits=w[W_FIRST_HITS : W_FIRST_HITS + SLICES].copy(),
        no_hit=int(w[W_NO_HIT]),
        finished=int(w[W_FINISHED]),
        compton=int(w[W_COMPTON]),
        photoelectric=int(w[W_PHOTOELECTRIC]),
        cutoff=int(w[W_CUTOFF]),
        left=int(w[W_LEFT]),
        errors=w[W_ERRORS : W_ERRORS + 9].copy(),
        seed=int(w[W_SEED]),
        run_number=int(w[W_RUN_NUMBER]),
        photons=int(w[W_PHOTONS]),
        record=rec,
        filler_ok=not filler_found,
    )


def _load_small_shaders() -> dict[str, str]:
    sd = REPO_ROOT / "tests" / "shaders"
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(sd.glob("*.wgsl"))}


def _build_small_plan(mode: str, functions_wgsl: str, table: np.ndarray) -> dict[str, Any]:
    rng = np.random.default_rng(planned_seed(1))
    t1_inputs = []
    for c, k, _ in OFFICIAL_PHILOX_VECTORS:
        t1_inputs.append({"c": list(c), "k": list(k)})
    for _ in range(4096):
        c = [int(v) for v in rng.integers(0, 2**32, size=4, dtype=np.uint64)]
        k = [int(v) for v in rng.integers(0, 2**32, size=2, dtype=np.uint64)]
        t1_inputs.append({"c": c, "k": k})

    def f2u(val: float) -> int:
        return int(np.float32(val).view(np.uint32))

    # Good, bad, boundary, NaN, +Inf, -Inf, sentinel 0
    t15a_bits = [
        0,
        f2u(10.0), f2u(512.0), f2u(100.0), f2u(5.0), f2u(600.0),
        f2u(0.09), f2u(6.0), f2u(0.01), f2u(7.0),
        f2u(0.0), f2u(1000.0), f2u(-1.0), f2u(1500.0),
        f2u(0.99), f2u(1.01), f2u(0.9999), f2u(1.0001),
        1, 29, 30, 0xFFFFFFFF,
        0x7FC00000,  # NaN
        0x7F800000,  # +Inf
        0xFF800000,  # -Inf
    ]
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    return {
        "mode": mode,
        "table": table.tolist(),
        "table_sha256": table_sha256(table),
        "layout": layout,
        "functions_wgsl": functions_wgsl,
        "shaders": _load_small_shaders(),
        "t1_inputs": t1_inputs,
        "seed_t5": planned_seed(5),
        "seed_t7": planned_seed(7),
        "seed_t10": planned_seed(10),
        "seed_t11": planned_seed(11),
        "t15a_bits": t15a_bits,
    }


def _verify_small_results(resp: dict[str, Any], plan: dict[str, Any], table: np.ndarray) -> list[CheckResult]:
    out: list[CheckResult] = []
    # Test 3
    t3 = resp["t3_right"]
    worst_str = ", ".join(f"{k}={v:.3g}" for k, v in t3["worst"].items())
    out.append(CheckResult("3", "Math of the card", bool(t3["pass"]), "device_test.ts limits", worst_str, "pass=true"))

    sm = resp["small"]
    # Test 1
    t1_raw = _b64_to_u32(sm["t1"]["outputs_b64"]).reshape(-1, 4)
    off_got = [tuple(int(x) for x in t1_raw[i]) for i in range(3)]
    rand_in = [(tuple(x["c"]), tuple(x["k"])) for x in plan["t1_inputs"][3:]]
    rand_got = [tuple(int(x) for x in t1_raw[3 + i]) for i in range(len(rand_in))]
    out.append(check_test1_philox(off_got, rand_in, rand_got))

    # Test 2
    out.append(check_test2_unit(float(sm["t2"]["u0"]), float(sm["t2"]["umax"])))

    # Test 4
    t4_tab = _b64_to_u32(sm["t4"]["table_b64"]).view(np.float32)
    t4_mu = _b64_to_u32(sm["t4"]["mu_b64"]).view(np.float32).reshape(257, 2)
    out.append(check_test4_table(t4_tab, table, t4_mu[:255], t4_mu[255:]))

    # Test 5: compute exact expected sums for 2^20 x 64
    seed5 = plan["seed_t5"]
    threads = np.arange(1 << 20, dtype=np.uint32)
    t_mod30 = (threads % np.uint32(30)).astype(np.int32)
    mod_val = np.uint32(2_143_284_737)
    exp_one = 0
    exp_mod30 = np.zeros(30, dtype=np.uint64)
    for b in range(64):
        w0, _, _, _ = draws_vec(threads, 1, b, seed5)
        vals = (w0 % mod_val).astype(np.uint64)
        exp_one += int(np.sum(vals))
        for k in range(30):
            exp_mod30[k] += np.uint64(np.sum(vals[t_mod30 == k]))
    t5 = sm["t5"]
    got_m30 = np.array([int(x) for x in t5["mod30"]], dtype=np.uint64)
    out.append(check_test5_add64(
        int(t5["overflow"]), int(t5["zero"]), int(t5["three_x"]),
        int(t5["one_counter"]), exp_one, got_m30, exp_mod30, int(t5["jobs"]),
    ))

    # Test 6
    t6 = sm["t6"]
    ok6 = (t6["size"] == 4_194_304) and (t6["bad"] == 0) and (not t6["fillerFound"])
    out.append(CheckResult("6", "Photon numbers", ok6, "size=4194304, bad=0", f"size={t6['size']}, bad={t6['bad']}", "size=4194304, bad=0"))

    # Test 7
    t7 = sm["t7"]
    ok7 = (t7["outside"] == 0) and (float(t7["chi2"]) < 180.8) and (not t7["fillerFound"])
    out.append(CheckResult("7", "Start square", ok7, "outside=0; chi2<180.8", f"outside={t7['outside']}, chi2={t7['chi2']:.2f}", "outside=0, chi2<180.8"))

    # Test 10
    t10 = sm["t10"]
    worst_chi2 = max(float(e["chi2"]) for e in t10["energyStats"])
    worst_erel = max(float(e["maxERel"]) for e in t10["energyStats"])
    bad_ok = sum(int(e["badOk"]) for e in t10["energyStats"])
    ok10 = (bad_ok == 0) and (worst_chi2 < 111.1) and (worst_erel <= 0.000005)
    out.append(CheckResult("10", "Scatter angle", ok10, "chi2<111.1; e_rel<=0.0005%; bad_ok=0", f"chi2={worst_chi2:.2f}, e_rel={worst_erel*100:.6f}%, bad_ok={bad_ok}", "all within limits"))

    # Test 11a
    t11 = sm["t11a"]
    ok11 = (float(t11["worstDot"]) <= 0.0005) and (float(t11["worstComp"]) <= 0.001) and (float(t11["worstChi2"]) < 89.9)
    out.append(CheckResult("11a", "Direction (small)", ok11, "dot<=0.0005; comp<=0.001; chi2<89.9", f"dot={t11['worstDot']:.6f}, comp={t11['worstComp']:.6f}, chi2={t11['worstChi2']:.2f}", "all within limits"))

    # Test 15a
    bits = np.array(plan["t15a_bits"], dtype=np.uint32)
    fvals = bits.view(np.float32)
    ivals = bits.view(np.int32)
    exp_e = np.array([
        int(np.sum(~in_range_vec(fvals, 10.0, 512.0))),
        int(np.sum(~in_range_vec(fvals, 0.09, 6.0))),
        int(np.sum(~in_range_vec(fvals, 0.0, 1000.0))),
        int(np.sum(~((ivals >= 0) & (ivals <= 29)))),
        int(np.sum(bits == 0)),
        int(np.sum(~in_range_vec(fvals, 1.0, 512.0))),
        int(np.sum(~in_range_vec(fvals, 0.99, 1.01))),
        int(np.sum(~in_range_vec(fvals, 0.9999, 1.0001))),
        int(np.sum(bits == 0)),
    ], dtype=np.uint32)
    got_e = np.array(sm["t15a"]["errors"], dtype=np.uint32)
    out.append(check_test15a_errors(got_e, exp_e))
    return out


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_selftest() -> int:
    print("Running selftest (9.4 wrong versions + 11.2 b1_statistics)...")
    commit = _current_commit()
    slipped, outcomes = run_all_selftests()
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

    # Also write one result file per test group with full records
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
        t_seed = planned_seed(int(re.match(r"\d+", t_key).group(0))) if re.match(r"\d+", t_key) else 0
        _write_result_file(f"selftest_t{t_key}", {
            "command": "selftest",
            "test": t_key,
            "seed": t_seed,
            "commit": commit,
            "wrong_versions_passed": sum(1 for x in items if not x["ok"]),
            "b1_stats_wrong_answers": b1_wrong,
            "results": items,
        })
    print(f"selftest: {len(outcomes)} version checks, slipped={slipped}, b1_stats_wrong={b1_wrong} -> {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


def cmd_stub() -> int:
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    fn_wgsl = (REPO_ROOT / "tests" / "stub" / "functions.wgsl").read_text(encoding="utf-8")
    plan = _build_small_plan("stub", fn_wgsl, table)
    resp = _run_in_chrome(plan, timeout_s=600)
    if not resp.get("ok"):
        _emit_and_save("stub_ERROR", {
            "counts_as_pass": False,
            "note": "STUB RUN - NEVER COUNTS AS A PASS",
            "commit": commit,
            "driver": driver,
            "engine_js_sha256": eng_js_sha,
            "error": resp.get("error"),
            "uncapturedError": resp.get("uncapturedError"),
            "deviceLost": resp.get("deviceLost"),
            "gpu": resp.get("gpu"),
            "chrome": resp.get("chrome"),
        })
        return 1

    gpu = resp.get("gpu", {})
    chrome = resp.get("chrome", "unknown")
    small_checks = _verify_small_results(resp, plan, table)

    # Check Test 3 mutants (must all say pass: false)
    t3_mut_checks = []
    for m in resp.get("t3_mutants", []):
        caught = not bool(m["pass"])
        t3_mut_checks.append({
            "test": "3",
            "name": m["name"],
            "added": bool(m["added"]),
            "status": "FAIL" if not m["pass"] else "PASS",
            "expected": "FAIL",
            "ok": caught,
            "measured": ", ".join(f"{k}={v:.3g}" for k, v in m["worst"].items()),
            "limit": "device_test.ts limits",
        })

    # Check Test 17 stub checks
    t17_checks = []
    for c in resp.get("t17_stub", []):
        exp_pass = c["name"].startswith("RIGHT")
        t17_checks.append({
            "test": "17_stub",
            "name": c["name"],
            "status": "PASS" if c["pass"] else "FAIL",
            "expected": "PASS" if exp_pass else "FAIL",
            "ok": bool(c["pass"]) == exp_pass,
            "measured": f"jobs={c['jobs']}",
            "limit": "exact job size and order (stub, NOT test 17 itself)",
        })

    # Check Test 22 right + mutants
    t22r = resp.get("t22_right", {})
    t22_ok = bool(t22r.get("pass"))
    t22_mut_checks = []
    for m in resp.get("t22_mutants", []):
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

    all_ok = (
        all(r.passed for r in small_checks)
        and all(m["ok"] for m in t3_mut_checks)
        and all(c["ok"] for c in t17_checks)
        and t22_ok
        and all(m["ok"] for m in t22_mut_checks)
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
        sh_hash = resp.get("small", {}).get(sh_key, {}).get("shader_sha256", "device_test.ts")
        _emit_and_save(f"stub_t{r.test}", {
            **meta,
            "test": r.test,
            "name": r.name,
            "seed": planned_seed(int(re.match(r"\d+", r.test).group(0))),
            "shader_sha256": sh_hash,
            "limit": r.limit,
            "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
            "expected": "PASS",
        })
    _emit_and_save("stub_t3_mutants", {
        **meta,
        "test": "3",
        "name": "Test 3 shader-injection wrong versions",
        "seed": planned_seed(3),
        "shader_sha256": "injected_mutants",
        "results": t3_mut_checks,
        "status": "PASS" if all(m["ok"] for m in t3_mut_checks) else "FAIL",
        "expected": "all mutants FAIL",
    })
    _emit_and_save("stub_t17", {
        **meta,
        "test": "17_stub",
        "name": "Stub job size/order checks (NOT Test 17 itself)",
        "seed": planned_seed(17),
        "shader_sha256": "empty_stub_shader",
        "results": t17_checks,
        "status": "PASS" if all(c["ok"] for c in t17_checks) else "FAIL",
        "expected": "right PASS, mutants FAIL",
    })
    _emit_and_save("stub_t22", {
        **meta,
        "test": "22",
        "name": "Refusals, error scopes, and 0xDEADBEEF filler",
        "seed": planned_seed(22),
        "shader_sha256": "empty_stub_shader",
        "right_pass": t22_ok,
        "right_failures": t22r.get("failures", []),
        "right_cases": t22r.get("cases", []),
        "mutants": t22_mut_checks,
        "status": "PASS" if (t22_ok and all(m["ok"] for m in t22_mut_checks)) else "FAIL",
        "expected": "right PASS, mutants FAIL",
    })
    return 0 if all_ok else 1


def cmd_lock(level: str) -> int:
    if level == "1":
        files = _collect_lock1_files()
        rows = [(p.relative_to(REPO_ROOT).as_posix(), sha256_file(p)) for p in files]
        LOCK_CSV.parent.mkdir(parents=True, exist_ok=True)
        with open(LOCK_CSV, "w", newline="\n", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "sha256"])
            for rel, h in rows:
                w.writerow([rel, h])
        print(f"lock 1 wrote {len(rows)} entries to {LOCK_CSV.relative_to(REPO_ROOT)}")
        return 0
    if level == "2":
        existing = _read_lock_csv()
        for rel, h in existing.items():
            p = REPO_ROOT / rel
            if not p.exists() or sha256_file(p) != h:
                print(f"lock 2 failed: lock 1 file changed or missing: {rel}", file=sys.stderr)
                return 1
        extras = _collect_lock2_extra_files()
        for p in extras:
            rel = p.relative_to(REPO_ROOT).as_posix()
            existing[rel] = sha256_file(p)
        with open(LOCK_CSV, "w", newline="\n", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "sha256"])
            for rel in sorted(existing):
                w.writerow([rel, existing[rel]])
        print(f"lock 2 updated {LOCK_CSV.relative_to(REPO_ROOT)} to {len(existing)} entries")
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
    for item in items:
        src = REPO_ROOT / item
        if not src.exists():
            continue
        dst = dest / item
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            for p in dst.rglob("*"):
                if p.is_file() and "node_modules" not in p.parts:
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


def cmd_small() -> int:
    _verify_lock_and_copy()
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    plan = _build_small_plan("small", fn_wgsl, table)
    resp = _run_in_chrome(plan, timeout_s=600)
    if not resp.get("ok"):
        _emit_and_save("small_ERROR", {"command": "small", "commit": commit, "error": resp.get("error")})
        return 1
    checks = _verify_small_results(resp, plan, table)
    for r in checks:
        _emit_and_save(f"small_t{r.test}", {
            "command": "small", "test": r.test, "name": r.name,
            "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": resp.get("chrome"),
            "limit": r.limit, "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
        })
    return 0 if all(r.passed for r in checks) else 1


def _run_engine_suite(tests_to_run: str) -> int:
    """Shared implementation for quick, big, and full."""
    _verify_lock_and_copy()
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    eng_wgsl_path = REPO_ROOT / "engine" / "engine.wgsl"
    fn_wgsl_path = REPO_ROOT / "engine" / "functions.wgsl"
    if not eng_wgsl_path.exists() or not fn_wgsl_path.exists():
        print("Missing engine/functions.wgsl or engine/engine.wgsl", file=sys.stderr)
        return 1
    eng_wgsl = eng_wgsl_path.read_text(encoding="utf-8")
    fn_wgsl = fn_wgsl_path.read_text(encoding="utf-8")
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    j_size = _read_photons_per_job()

    results: list[CheckResult] = []
    # Static checks
    results.append(check_engine_wgsl_checks(eng_wgsl))
    results.append(check_engine_constants(REPO_ROOT / "engine"))

    if tests_to_run in ("quick", "full"):
        rc_small = cmd_small()
        if rc_small != 0:
            results.append(CheckResult("small", "small suite", False, "PASS", "FAIL", "PASS"))

    # Build engine specs
    specs: list[dict[str, Any]] = []
    def mk_s(seed: int, photons: int, **kw: Any) -> dict[str, Any]:
        validate_seed_allowed(seed, tests_to_run)
        d = {
            "seed": seed,
            "runNumber": secrets.randbits(32),
            "photons": photons,
            "photonsPerJob": kw.get("photonsPerJob", j_size),
            "startEnergy": kw.get("startEnergy", ELECTRON_MASS_KEV),
            "cutoff": kw.get("cutoff", 10.0),
            "beamSize": kw.get("beamSize", 10.0),
            "face": list(kw.get("face", (0.0, 0.0, 0.0))),
            "direction": list(kw.get("direction", (0.0, 0.0, 1.0))),
            "reverseJobs": kw.get("reverseJobs", False),
        }
        return d

    secret8 = 4_000_000 + secrets.randbelow(2**32 - 4_000_000)
    rand_e18 = 50.0 + secrets.randbelow(1_000_000) / 1_000_000 * (511.0 - 50.0)
    if tests_to_run in ("quick", "full"):
        specs += [
            {"id": "8a", "settings": mk_s(secret8, 1000, startEnergy=ELECTRON_MASS_KEV, beamSize=10.0)},
            {"id": "8b", "settings": mk_s(secret8, 1000, startEnergy=30.0, beamSize=4.0)},
            {"id": "8c", "settings": mk_s(secret8, 1000, startEnergy=511.0, beamSize=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)},
            {"id": "11b", "settings": mk_s(planned_seed(11), 200_000, beamSize=0.0, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0))},
            {"id": "15b_e5", "skip_run_wrapper": True, "settings": mk_s(planned_seed(15), 1000, startEnergy=5.0)},
            {"id": "15b_t5", "skip_run_wrapper": True, "custom_table": [5.0] * 512, "settings": mk_s(planned_seed(15), 1000)},
            {"id": "15b_d12", "skip_run_wrapper": True, "settings": mk_s(planned_seed(15), 1000, direction=(0.0, 0.0, 1.2))},
            {"id": "15c", "skip_run_wrapper": True, "settings": {**mk_s(planned_seed(15), 20_000, startEnergy=511.0), "firstPhoton": 399_980_000}},
            {"id": "16a", "settings": mk_s(planned_seed(16, 0), 200_000, face=(2.0, -1.0, 0.0))},
            {"id": "16b", "settings": mk_s(planned_seed(16, 1), 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(1.9, -1.9, 0.0))},
            {"id": "16c", "settings": mk_s(planned_seed(16, 2), 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(2.1, -2.1, 0.0))},
        ]
        n17 = 14_000_000 if tests_to_run == "full" else 1_000_000
        specs += [
            {"id": "17_J", "settings": mk_s(planned_seed(17), n17, photonsPerJob=j_size)},
            {"id": "17_J2", "settings": mk_s(planned_seed(17), n17, photonsPerJob=max(1, j_size // 2))},
            {"id": "17_65536", "settings": mk_s(planned_seed(17), n17, photonsPerJob=65_536)},
        ]
        if tests_to_run == "full":
            specs.append({"id": "17_rev", "settings": mk_s(planned_seed(17), n17, photonsPerJob=j_size, reverseJobs=True)})

    if tests_to_run in ("big", "full"):
        # Random direction uniformly on unit sphere for Test 18
        u1 = secrets.randbelow(10**9) / 10**9
        u2 = secrets.randbelow(10**9) / 10**9
        dz18 = 2.0 * u1 - 1.0
        r18 = math.sqrt(max(0.0, 1.0 - dz18 * dz18))
        ph18 = 2.0 * math.pi * u2
        d18 = (r18 * math.cos(ph18), r18 * math.sin(ph18), dz18)
        ax = max(range(3), key=lambda i: abs(d18[i]))
        if ax == 2:
            f18 = (0.0, 0.0, 0.0 if d18[2] > 0 else 30.0)
        elif ax == 0:
            f18 = (-15.0 if d18[0] > 0 else 15.0, 0.0, 15.5)
        else:
            f18 = (0.0, -15.0 if d18[1] > 0 else 15.0, 15.5)
        specs += [
            {"id": "9", "settings": mk_s(planned_seed(9), 14_000_000)},
            {"id": "12", "settings": mk_s(planned_seed(12), 14_000_000)},
            {"id": "13", "settings": mk_s(planned_seed(13), 14_000_000, cutoff=100.0)},
            {"id": "18", "settings": mk_s(planned_seed(18), 14_000_000, startEnergy=rand_e18, beamSize=0.0, face=f18, direction=d18)},
            {"id": "20_pz", "settings": mk_s(planned_seed(20, 0), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 0.0), direction=(0.0, 0.0, 1.0))},
            {"id": "20_nz", "settings": mk_s(planned_seed(20, 1), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 30.0), direction=(0.0, 0.0, -1.0))},
            {"id": "20_px", "settings": mk_s(planned_seed(20, 2), 14_000_000, beamSize=0.0, face=(-15.0, 0.0, 15.0), direction=(1.0, 0.0, 0.0))},
            {"id": "20_nx", "settings": mk_s(planned_seed(20, 3), 14_000_000, beamSize=0.0, face=(15.0, 0.0, 15.0), direction=(-1.0, 0.0, 0.0))},
            {"id": "20_py", "settings": mk_s(planned_seed(20, 4), 14_000_000, beamSize=0.0, face=(0.0, -15.0, 15.0), direction=(0.0, 1.0, 0.0))},
            {"id": "20_ny", "settings": mk_s(planned_seed(20, 5), 14_000_000, beamSize=0.0, face=(0.0, 15.0, 15.0), direction=(0.0, -1.0, 0.0))},
        ]

    plan = {
        "mode": "engine",
        "table": table.tolist(),
        "table_sha256": table_sha256(table),
        "layout": layout,
        "functions_wgsl": fn_wgsl,
        "engine_wgsl": eng_wgsl,
        "shaders": {},
        "engine_runs": specs,
    }
    resp = _run_in_chrome(plan, timeout_s=1800)
    if not resp.get("ok"):
        _emit_and_save(f"{tests_to_run}_ERROR", {"command": tests_to_run, "commit": commit, "error": resp.get("error")})
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    spec_map = {sp["id"]: sp for sp in specs}
    for sid, data in eng.items():
        ro = _decode_run_output(data["result_b64"], data["record_b64"], bool(data.get("fillerFound")))
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            st = spec_map[sid]["settings"]
            rs = RunSettings(
                seed=st["seed"], photons=st["photons"], start_energy=st["startEnergy"],
                cutoff=st["cutoff"], beam_size=st["beamSize"], face=tuple(st["face"]),
                direction=tuple(st["direction"]), run_number=st["runNumber"],
                photons_per_job=st["photonsPerJob"], first_photon=st.get("firstPhoton", 0),
            )
            results.append(check_run_invariants(ro, rs, label=f"14_{sid}"))

    # Evaluate tests present
    for sid in ("8a", "8b", "8c"):
        if sid in decoded:
            st = spec_map[sid]["settings"]
            rs = RunSettings(seed=st["seed"], photons=st["photons"], start_energy=st["startEnergy"], cutoff=st["cutoff"], beam_size=st["beamSize"], face=tuple(st["face"]), direction=tuple(st["direction"]), run_number=st["runNumber"])
            ref, dbg = simulate(rs, table, mode="f64", record_step1_debug=True)
            results.append(check_test8_record(decoded[sid], ref, dbg, label=sid))

    if "11b" in decoded:
        results.append(check_test11b_engine(decoded["11b"], tuple(spec_map["11b"]["settings"]["direction"])))

    if all(k in decoded for k in ("15b_e5", "15b_t5", "15b_d12")):
        results.append(check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"]))

    if "15c" in decoded:
        st = spec_map["15c"]["settings"]
        rs15c = RunSettings(seed=st["seed"], photons=st["photons"], first_photon=st["firstPhoton"], start_energy=st["startEnergy"])
        ref15c = simulate(rs15c, table, mode="f64")
        results.append(check_test15c_high_photon(decoded["15c"], ref15c))

    if "16a" in decoded:
        results.append(check_test16a_axes(decoded["16a"]))
        st = spec_map["16a"]["settings"]
        rs = RunSettings(seed=st["seed"], photons=st["photons"], face=tuple(st["face"]), run_number=st["runNumber"])
        ref16a = simulate(rs, table, mode="f64")
        results.append(check_test16d_vs_f64(decoded["16a"], ref16a))
    if "16b" in decoded:
        results.append(check_test16b_point(decoded["16b"]))
    if "16c" in decoded:
        results.append(check_test16c_point(decoded["16c"]))
    if "17_J" in decoded:
        others = [(k, decoded[k]) for k in ("17_J2", "17_65536", "17_rev") if k in decoded]
        results.append(check_test17_same_bits(decoded["17_J"], others, label="17f" if tests_to_run == "full" else "17s"))

    if "9" in decoded:
        rs9 = RunSettings(seed=planned_seed(9), photons=14_000_000)
        ref9 = simulate(rs9, table, mode="f64", chunk_size=1_000_000)
        r9 = check_test9_no_hit(decoded["9"], ref9)
        results.append(r9)
        # Save all 1112 counters as text for `page` command (section 9.3 Test 9)
        _emit_and_save("test9_counters", {
            "command": tests_to_run, "test": "9", "seed": planned_seed(9),
            "photons": 14_000_000, "commit": commit, "driver": driver,
            "gpu": resp.get("gpu"), "chrome": resp.get("chrome"),
            "engine_js_sha256": eng_js_sha,
            "counters": [str(int(c)) for c in decoded["9"].counters],
            "status": "PASS" if r9.passed else "FAIL",
        })
    if "12" in decoded:
        results.append(check_test12_hits(decoded["12"]))
    if "13" in decoded:
        results.append(check_test13_cutoff(decoded["13"]))
    if "18" in decoded:
        st = spec_map["18"]["settings"]
        rs18 = RunSettings(seed=st["seed"], photons=st["photons"], start_energy=st["startEnergy"], beam_size=0.0, face=tuple(st["face"]), direction=tuple(st["direction"]))
        results.append(check_test18_random_beam(decoded["18"], rs18, table))
    if all(k in decoded for k in ("20_pz", "20_nz", "20_px", "20_nx", "20_py", "20_ny")):
        results.append(check_test20_six_axes([decoded[k] for k in ("20_pz", "20_nz", "20_px", "20_nx", "20_py", "20_ny")]))

    if tests_to_run in ("quick", "full"):
        t22_plan = {
            "mode": "t22",
            "table": table.tolist(),
            "table_sha256": table_sha256(table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "shaders": {},
        }
        t22_resp = _run_in_chrome(t22_plan, timeout_s=300)
        t22r = t22_resp.get("t22_right", {})
        t22_ok = bool(t22_resp.get("ok")) and bool(t22r.get("pass"))
        results.append(CheckResult(
            "22", "Refusals", t22_ok,
            "all refusals and 3 error scopes enforced",
            "OK" if t22_ok else str(t22r.get("failures") or t22_resp.get("error")),
            "0 failures",
        ))

    for r in results:
        _emit_and_save(f"{tests_to_run}_t{r.test}", {
            "command": tests_to_run, "test": r.test, "name": r.name,
            "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": resp.get("chrome"),
            "limit": r.limit, "measured": r.measured,
            "status": "PASS" if r.passed else "FAIL",
        })
    return 0 if all(r.passed for r in results) else 1


def cmd_again(result_file: str) -> int:
    _verify_lock_and_copy()
    p = Path(result_file)
    if not p.exists():
        print(f"Missing result file: {p}", file=sys.stderr)
        return 1
    data = load_json_strict(p)
    test_id = str(data.get("test", ""))
    seed = data.get("seed")
    if seed is not None:
        validate_seed_allowed(int(seed), "again")
    print(f"again: re-running test {test_id} with saved seed={seed}")
    if test_id in ("1", "2", "3", "4", "5", "6", "7", "10", "11a", "15a"):
        return cmd_small()
    if test_id in ("9", "12", "13", "18", "20"):
        return _run_engine_suite("big")
    return _run_engine_suite("quick")


def cmd_serve() -> int:
    handler_cls = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO_ROOT))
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
    seed = int(d["seed"])
    validate_seed_allowed(seed, "page")
    photons = int(d["photons"])
    counters = d["counters"]
    curve = d["curve"]
    picture = d["picture"]
    if len(counters) != 1112 or len(curve) != 30 or len(picture) != 900:
        print("page FAIL: wrong array lengths", file=sys.stderr)
        return 1
    c_int = [int(x) for x in counters]
    # Check curve & picture formulas within 0.001%
    errs = []
    for k in range(30):
        exp_c = (c_int[k] / COUNTS_PER_KEV) / (SLICE_MASS_G * photons)
        got_c = float(curve[k])
        if not math.isfinite(got_c) or (exp_c > 0 and abs(got_c - exp_c) / exp_c > 0.00001):
            errs.append(f"curve[{k}] mismatch")
    for idx in range(900):
        exp_p = (c_int[C_PICTURE + idx] / COUNTS_PER_KEV) / (CELL_MASS_G * photons)
        got_p = float(picture[idx])
        if not math.isfinite(got_p) or (exp_p > 0 and abs(got_p - exp_p) / exp_p > 0.00001):
            errs.append(f"picture[{idx}] mismatch")
    # Compare with latest saved test9_counters if present
    t9_files = sorted(RESULTS_TESTS_DIR.glob("test9_counters_*.json")) if RESULTS_TESTS_DIR.exists() else []
    if not t9_files:
        errs.append("no saved test9_counters file in results/tests/")
    else:
        t9 = load_json_strict(t9_files[-1])
        if t9.get("counters") != [str(x) for x in counters]:
            errs.append("counters differ from test 9")
    ok = len(errs) == 0
    _emit_and_save("page", {
        "command": "page", "file": str(dose_path), "seed": seed,
        "status": "PASS" if ok else "FAIL", "errors": errs,
    })
    return 0 if ok else 1


def cmd_b1(attempt_str: str) -> int:
    _verify_lock_and_copy()
    attempt = int(attempt_str)
    tag = f"engine-v0.1-a{attempt}"
    # Check tag exists and tracked files match tag
    r_tag = _git("rev-parse", "--verify", f"refs/tags/{tag}")
    if r_tag.returncode != 0:
        print(f"b1 refused: tag {tag} does not exist", file=sys.stderr)
        return 1
    diff_paths = [
        "engine", "tests", "tsconfig.json", "package.json", "package-lock.json",
        "environment.yml", "geant4-reference/tables/water.csv",
        "geant4-reference/check_runs.py", "results/b1/geant4",
    ]
    r_diff = _git("diff", "--quiet", tag, "HEAD", "--", *diff_paths)
    if r_diff.returncode != 0:
        print(f"b1 refused: files differ from tag {tag}", file=sys.stderr)
        return 1

    g4_dir = REPO_ROOT / "results" / "b1" / "geant4" if attempt == 0 else REPO_ROOT / "results" / "b1" / "geant4" / f"attempt_{attempt}"
    eng_dir = REPO_ROOT / "results" / "b1" / "engine" / f"attempt_{attempt}"
    eng_dir.mkdir(parents=True, exist_ok=True)
    g4_seeds = [1_000_000 + 100 * attempt + 50 + i for i in range(10)]
    eng_seeds = [1_000_000 + 100 * attempt + i for i in range(10)]
    g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
    if g4_errs:
        _emit_and_save(f"b1_a{attempt}", {"command": "b1", "attempt": attempt, "status": "FAIL"})
        return 1
    missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    if missing:
        print(f"b1: {len(missing)} engine runs missing in {eng_dir.relative_to(REPO_ROOT)}; run in Chrome when engine is built")
        _emit_and_save(f"b1_a{attempt}", {"command": "b1", "attempt": attempt, "status": "FAIL"})
        return 1
    eng_runs = [load_json_strict(eng_dir / f"run_{i}.json") for i in range(10)]
    res = compare_b1(eng_runs, g4_runs, expected_engine_seeds=eng_seeds, expected_g4_seeds=g4_seeds)
    # Section 11.4: NEVER print or write doses/differences to results/tests/ or stdout!
    status = "PASS" if res.get("pass") else "FAIL"
    _emit_and_save(f"b1_a{attempt}", {"command": "b1", "attempt": attempt, "status": status})
    return 0 if status == "PASS" else 1


def cmd_hidden(tag: str, energy_s: str, width_s: str, photons_s: str) -> int:
    _verify_lock_and_copy()
    r_tag = _git("rev-parse", "--verify", f"refs/tags/{tag}")
    if r_tag.returncode != 0:
        print(f"hidden refused: tag {tag} does not exist", file=sys.stderr)
        return 1
    r_diff = _git("diff", "--quiet", tag, "HEAD", "--", "engine")
    if r_diff.returncode != 0:
        print(f"hidden refused: engine/ differs from tag {tag}", file=sys.stderr)
        return 1
    g4_dir = REPO_ROOT / "results" / "hidden" / "geant4"
    eng_dir = REPO_ROOT / "results" / "hidden" / "engine"
    g4_seeds = [3_900_050 + i for i in range(10)]
    eng_seeds = [3_900_000 + i for i in range(10)]
    g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
    if g4_errs:
        _emit_and_save("hidden", {"command": "hidden", "tag": tag, "status": "FAIL"})
        return 1
    missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    if missing:
        _emit_and_save("hidden", {"command": "hidden", "tag": tag, "status": "FAIL"})
        return 1
    eng_runs = [load_json_strict(eng_dir / f"run_{i}.json") for i in range(10)]
    res = compare_b1(
        eng_runs, g4_runs,
        expected_engine_seeds=eng_seeds,
        expected_g4_seeds=g4_seeds,
        expected_beam_cm=float(width_s),
    )
    # Section 10 & 13: ONLY PASS or FAIL per slice, no doses or differences!
    slice_statuses = ["PASS" if s["pass"] else "FAIL" for s in res.get("slices", [])]
    status = "PASS" if res.get("pass") else "FAIL"
    _emit_and_save("hidden", {
        "command": "hidden",
        "tag": tag,
        "status": status,
        "slices": slice_statuses,
    })
    return 0 if status == "PASS" else 1


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 1
    cmd = argv[1]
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
