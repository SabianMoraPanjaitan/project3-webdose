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
    check_engine_constants,
    check_engine_wgsl_checks,
    check_run_invariants,
    check_settings_match_plan,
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
    counts_vec,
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


def _write_result_file(prefix: str, data: dict[str, Any]) -> Path:
    """Write a unique result file in results/tests/, never overwriting."""
    cand = _unique_result_path(prefix, ".json")
    cand.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[saved] {cand.relative_to(REPO_ROOT)}")
    return cand


def _emit_and_save(prefix: str, payload: dict[str, Any]) -> Path:
    """Print identical text to screen and file (section 10)."""
    cand = _unique_result_path(prefix, ".json")
    text = json.dumps(payload, indent=2) + "\n"
    cand.write_text(text, encoding="utf-8")
    print(text, end="")
    return cand


def _emit_and_save_text(prefix: str, text: str) -> Path:
    """Print identical plain text to screen and file (used by b1 and hidden)."""
    cand = _unique_result_path(prefix, ".txt")
    if not text.endswith("\n"):
        text += "\n"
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


def _expected_final_shader_sha256(layout: dict[str, int], fn_wgsl: str, eng_wgsl: str) -> str:
    """Section 5: final shader = const lines from layout.json + functions.wgsl + engine.wgsl."""
    consts = "".join(f"const {k} = {v};\n" for k, v in layout.items())
    return hashlib.sha256((consts + fn_wgsl + eng_wgsl).encode("utf-8")).hexdigest()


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


def _build_small_plan(
    mode: str,
    functions_wgsl: str,
    table: np.ndarray,
    *,
    t1_seed_override: int | None = None,
    small_only: list[str] | None = None,
) -> dict[str, Any]:
    t1_secret_seed = t1_seed_override if t1_seed_override is not None else _draw_t1_seed()
    rng = np.random.default_rng(t1_secret_seed)
    t1_inputs = []
    for c, k, _ in OFFICIAL_PHILOX_VECTORS:
        t1_inputs.append({"c": list(c), "k": list(k)})
    for _ in range(4096):
        c = [int(v) for v in rng.integers(0, 2**32, size=4, dtype=np.uint64)]
        k = [int(v) for v in rng.integers(0, 2**32, size=2, dtype=np.uint64)]
        t1_inputs.append({"c": c, "k": k})

    def f2u(val: float) -> int:
        return int(np.float32(val).view(np.uint32))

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
    plan: dict[str, Any] = {
        "mode": mode,
        "table": table.tolist(),
        "table_sha256": table_sha256(table),
        "layout": layout,
        "functions_wgsl": functions_wgsl,
        "shaders": _load_small_shaders(),
        "t1_inputs": t1_inputs,
        "t1_secret_seed": t1_secret_seed,
        "seed_t5": planned_seed(5),
        "seed_t7": planned_seed(7),
        "seed_t10": planned_seed(10),
        "seed_t11": planned_seed(11),
        "t15a_bits": t15a_bits,
    }
    if small_only is not None:
        plan["small_only"] = small_only
    return plan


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

    if want("3"):
        t3 = resp.get("t3_right")
        if not t3:
            out.append(CheckResult("3", "Math of the card", False, "device_test.ts limits", "missing t3_right", "pass=true"))
        else:
            worst_str = ", ".join(f"{k}={v:.3g}" for k, v in t3["worst"].items())
            out.append(CheckResult("3", "Math of the card", bool(t3["pass"]), "device_test.ts limits", worst_str, "pass=true"))

    if want("1"):
        if "t1" not in sm:
            out.append(CheckResult("1", "Philox", False, "0 mismatches", "missing t1", "pass"))
        else:
            t1_raw = _b64_to_u32(sm["t1"]["outputs_b64"]).reshape(-1, 4)
            off_got = [tuple(int(x) for x in t1_raw[i]) for i in range(3)]
            rand_in = [(tuple(x["c"]), tuple(x["k"])) for x in plan["t1_inputs"][3:]]
            rand_got = [tuple(int(x) for x in t1_raw[3 + i]) for i in range(len(rand_in))]
            out.append(check_test1_philox(off_got, rand_in, rand_got))

    if want("2"):
        if "t2" not in sm:
            out.append(CheckResult("2", "Decimal unit()", False, "exact", "missing t2", "pass"))
        else:
            out.append(check_test2_unit(float(sm["t2"]["u0"]), float(sm["t2"]["umax"])))

    if want("4"):
        if "t4" not in sm:
            out.append(CheckResult("4", "Table", False, "exact", "missing t4", "pass"))
        else:
            t4_tab = _b64_to_u32(sm["t4"]["table_b64"]).view(np.float32)
            t4_mu = _b64_to_u32(sm["t4"]["mu_b64"]).view(np.float32).reshape(257, 2)
            out.append(check_test4_table(t4_tab, table, t4_mu[:255], t4_mu[255:]))

    if want("5"):
        if "t5" not in sm:
            out.append(CheckResult("5", "Dose counter", False, "exact", "missing t5", "pass"))
        else:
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

    if want("6"):
        if "t6" not in sm:
            out.append(CheckResult("6", "Photon numbers", False, "size=4194304, bad=0", "missing t6", "pass"))
        else:
            t6 = sm["t6"]
            ok6 = (t6["size"] == 4_194_304) and (t6["bad"] == 0) and (not t6["fillerFound"])
            out.append(CheckResult("6", "Photon numbers", ok6, "size=4194304, bad=0", f"size={t6['size']}, bad={t6['bad']}", "size=4194304, bad=0"))

    if want("7"):
        if "t7" not in sm:
            out.append(CheckResult("7", "Start square", False, "outside=0; chi2<180.8", "missing t7", "pass"))
        else:
            t7 = sm["t7"]
            ok7 = (t7["outside"] == 0) and (float(t7["chi2"]) < 180.8) and (not t7["fillerFound"])
            out.append(CheckResult("7", "Start square", ok7, "outside=0; chi2<180.8", f"outside={t7['outside']}, chi2={t7['chi2']:.2f}", "outside=0, chi2<180.8"))

    if want("10"):
        if "t10" not in sm:
            out.append(CheckResult("10", "Scatter angle", False, "chi2<111.1; e_rel<=0.0005%; bad_ok=0", "missing t10", "pass"))
        else:
            t10 = sm["t10"]
            worst_chi2 = max(float(e["chi2"]) for e in t10["energyStats"])
            worst_erel = max(float(e["maxERel"]) for e in t10["energyStats"])
            bad_ok = sum(int(e["badOk"]) for e in t10["energyStats"])
            ok10 = (bad_ok == 0) and (worst_chi2 < 111.1) and (worst_erel <= 0.000005)
            out.append(CheckResult("10", "Scatter angle", ok10, "chi2<111.1; e_rel<=0.0005%; bad_ok=0", f"chi2={worst_chi2:.2f}, e_rel={worst_erel*100:.6f}%, bad_ok={bad_ok}", "all within limits"))

    if want("11a"):
        if "t11a" not in sm:
            out.append(CheckResult("11a", "Direction (small)", False, "dot<=0.0005; comp<=0.001; chi2<89.9", "missing t11a", "pass"))
        else:
            t11 = sm["t11a"]
            ok11 = (float(t11["worstDot"]) <= 0.0005) and (float(t11["worstComp"]) <= 0.001) and (float(t11["worstChi2"]) < 89.9)
            out.append(CheckResult("11a", "Direction (small)", ok11, "dot<=0.0005; comp<=0.001; chi2<89.9", f"dot={t11['worstDot']:.6f}, comp={t11['worstComp']:.6f}, chi2={t11['worstChi2']:.2f}", "all within limits"))

    if want("15a"):
        if "t15a" not in sm:
            out.append(CheckResult("15a", "Error counters (small)", False, "all 9 words exact", "missing t15a", "pass"))
        else:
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


def _spec_to_run_settings(spec: dict[str, Any]) -> RunSettings:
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


def _expected_jobs_for_spec(spec: dict[str, Any]) -> list[tuple[int, int, int]]:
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


def _verify_engine_run_meta(
    spec: dict[str, Any],
    data: dict[str, Any] | None,
    expected_shader_sha256: str,
) -> list[str]:
    """Section 9.1: verify presence, deviceLost, filler, shader hash, jobs/workgroups, and settings BEFORE dose."""
    sid = spec["id"]
    if data is None:
        return [f"{sid}: missing from harness response"]
    errs: list[str] = []
    if data.get("deviceLost"):
        errs.append(f"{sid}: device lost during run")
    if data.get("fillerFound"):
        errs.append(f"{sid}: 0xDEADBEEF filler left in reading buffer")

    # Shader hash check
    if spec.get("skip_run_wrapper"):
        got_sha = data.get("shader_sha256")
        if got_sha != expected_shader_sha256:
            errs.append(f"{sid}: shader hash mismatch ({got_sha} != {expected_shader_sha256})")
    else:
        sh_list = data.get("shaders")
        if not isinstance(sh_list, list) or len(sh_list) == 0:
            errs.append(f"{sid}: no shader created/logged")
        elif any(h != expected_shader_sha256 for h in sh_list):
            errs.append(f"{sid}: shader hash mismatch ({sh_list} != {expected_shader_sha256})")

    # Jobs & workgroups check
    jobs = data.get("jobs")
    exp_jobs = _expected_jobs_for_spec(spec)
    if not isinstance(jobs, list) or len(jobs) == 0:
        errs.append(f"{sid}: no jobs submitted")
    elif len(jobs) != len(exp_jobs):
        errs.append(f"{sid}: job count {len(jobs)} != {len(exp_jobs)}")
    else:
        for i, (g, (ef, ec, ew)) in enumerate(zip(jobs, exp_jobs)):
            if (
                g.get("first_photon") != ef
                or g.get("job_photons") != ec
                or g.get("workgroups") != ew
            ):
                errs.append(f"{sid}: job[{i}] mismatch got={g} exp=({ef},{ec},{ew})")
                break

    # Settings match plan BEFORE inspecting any dose
    actual_settings = data.get("actual_settings")
    if not isinstance(actual_settings, dict):
        errs.append(f"{sid}: missing actual_settings from uniform buffer")
    else:
        exp_rs = _spec_to_run_settings(spec)
        sr = check_settings_match_plan(actual_settings, exp_rs)
        if not sr.passed:
            errs.append(f"{sid}: settings mismatch ({sr.measured})")
    return errs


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
    slice_keV = (slice_counts.astype(np.float64) / COUNTS_PER_KEV).tolist()
    absorbed_keV = float(np.sum(slice_counts.astype(np.float64)) / COUNTS_PER_KEV)
    escaped_keV = float(left_cnt / COUNTS_PER_KEV)
    pic_keV = (pic_counts.astype(np.float64) / COUNTS_PER_KEV).tolist()

    def _prof(idx: int) -> list[float]:
        return (prof_counts[idx * BINS : (idx + 1) * BINS].astype(np.float64) / COUNTS_PER_KEV).tolist()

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


def _save_json_exclusive(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2) + "\n")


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
        extra: dict[str, Any] = {}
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


def cmd_small(*, prefix: str = "small", only: list[str] | None = None, t1_seed_override: int | None = None) -> int:
    _verify_lock_and_copy()
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    mode = "small_one" if only is not None else "small"
    plan = _build_small_plan(mode, fn_wgsl, table, t1_seed_override=t1_seed_override, small_only=only)
    resp = _run_in_chrome(plan, timeout_s=600)
    if not resp.get("ok"):
        _emit_and_save(f"{prefix}_ERROR", {
            "command": prefix, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "gpu": resp.get("gpu"),
            "chrome": resp.get("chrome"), "error": resp.get("error"),
            "uncapturedError": resp.get("uncapturedError"),
            "deviceLost": resp.get("deviceLost"),
            "status": "FAIL",
        })
        return 1
    checks = _verify_small_results(resp, plan, table, only=only)
    for r in checks:
        sh_key = f"t{r.test}"
        sh_hash = resp.get("small", {}).get(sh_key, {}).get("shader_sha256", "device_test.ts")
        seed_val = int(plan["t1_secret_seed"]) if r.test == "1" else planned_seed(int(re.match(r"\d+", r.test).group(0)))
        inputs: dict[str, Any] = {}
        if r.test == "1":
            inputs["t1_secret_seed"] = int(plan["t1_secret_seed"])
        _emit_and_save(f"{prefix}_t{r.test}", {
            "command": prefix, "test": r.test, "name": r.name,
            "seed": seed_val, "shader_sha256": sh_hash,
            "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": resp.get("chrome"),
            "limit": r.limit, "measured": r.measured,
            "inputs": inputs,
            "status": "PASS" if r.passed else "FAIL",
        })
    return 0 if all(r.passed for r in checks) else 1


def _mk_engine_spec_settings(command: str, seed: int, photons: int, j_size: int, **kw: Any) -> dict[str, Any]:
    validate_seed_allowed(seed, command)
    d: dict[str, Any] = {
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
    if "workgroupSize" in kw:
        d["workgroupSize"] = kw["workgroupSize"]
    if "firstPhoton" in kw:
        d["firstPhoton"] = kw["firstPhoton"]
    return d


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
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    results: list[tuple[CheckResult, int, dict[str, Any]]] = []  # (CheckResult, seed, inputs)
    # Static checks
    results.append((check_engine_wgsl_checks(eng_wgsl), 0, {}))
    results.append((check_engine_constants(REPO_ROOT / "engine"), 0, {}))

    if tests_to_run in ("quick", "full"):
        rc_small = cmd_small(prefix="small")
        if rc_small != 0:
            results.append((CheckResult("small", "small suite", False, "PASS", "FAIL", "PASS"), 0, {}))

    # Section 7.5: `big` first measures one job, waiting for onSubmittedWorkDone()
    if tests_to_run == "big":
        jt_plan = {
            "mode": "job_time",
            "table": table.tolist(),
            "table_sha256": table_sha256(table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "engine_wgsl": eng_wgsl,
            "shaders": {},
            "photons_per_job": j_size,
        }
        jt_resp = _run_in_chrome(jt_plan, timeout_s=300)
        jt = jt_resp.get("job_time") if jt_resp.get("ok") else None
        jt_errs: list[str] = []
        jt_s = float("nan")
        if not isinstance(jt, dict):
            jt_errs.append(f"job_time run failed: {jt_resp.get('error')}")
        else:
            jt_s = float(jt.get("job_time_s", float("nan")))
            if not math.isfinite(jt_s):
                jt_errs.append("job_time_s is not finite")
            elif jt_s > 0.5:
                jt_errs.append(f"job_time_s={jt_s:.4f}s > 0.5s limit")
            if jt.get("deviceLost"):
                jt_errs.append("device lost during job_time")
            sh_list = jt.get("shaders")
            if not isinstance(sh_list, list) or not sh_list or any(h != exp_shader_sha for h in sh_list):
                jt_errs.append("shader hash mismatch during job_time")
            if not jt.get("jobs"):
                jt_errs.append("no jobs logged during job_time")
        jt_ok = len(jt_errs) == 0
        _emit_and_save("big_job_time", {
            "command": "big",
            "test": "job_time",
            "name": "Single job timing (section 7.5)",
            "seed": planned_seed(9),
            "shader_sha256": exp_shader_sha,
            "commit": commit,
            "engine_js_sha256": eng_js_sha,
            "gpu": jt_resp.get("gpu"),
            "driver": driver,
            "chrome": jt_resp.get("chrome"),
            "photons_per_job": j_size,
            "job_time_s": jt_s if math.isfinite(jt_s) else None,
            "limit": "job_time_s <= 0.5",
            "measured": f"{jt_s:.4f}s" if math.isfinite(jt_s) else "; ".join(jt_errs),
            "errors": jt_errs,
            "status": "PASS" if jt_ok else "FAIL",
        })
        if not jt_ok:
            return 1

    def mk_s(seed: int, photons: int, **kw: Any) -> dict[str, Any]:
        return _mk_engine_spec_settings(tests_to_run, seed, photons, j_size, **kw)

    specs: list[dict[str, Any]] = []
    secret8 = _draw_secret8_seed()
    rand_e18, f18, d18 = _draw_t18_params()

    if tests_to_run in ("quick", "full"):
        specs += [
            {"id": "8a", "settings": mk_s(secret8, 1000, startEnergy=ELECTRON_MASS_KEV, beamSize=10.0)},
            {"id": "8b", "settings": mk_s(secret8, 1000, startEnergy=30.0, beamSize=4.0)},
            {"id": "8c", "settings": mk_s(secret8, 1000, startEnergy=511.0, beamSize=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)},
            {"id": "11b", "settings": mk_s(planned_seed(11), 200_000, beamSize=0.0, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0))},
            {"id": "15b_e5", "skip_run_wrapper": True, "settings": mk_s(planned_seed(15), 1000, startEnergy=5.0)},
            {"id": "15b_t5", "skip_run_wrapper": True, "custom_table": [5.0] * 512, "settings": mk_s(planned_seed(15), 1000)},
            {"id": "15b_d12", "skip_run_wrapper": True, "settings": mk_s(planned_seed(15), 1000, direction=(0.0, 0.0, 1.2))},
            {"id": "15c", "skip_run_wrapper": True, "settings": mk_s(planned_seed(15), 20_000, startEnergy=511.0, firstPhoton=399_980_000)},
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
            specs.append({"id": "17_wg32", "settings": mk_s(planned_seed(17), n17, photonsPerJob=j_size, workgroupSize=32)})
            specs.append({"id": "17_wg128", "settings": mk_s(planned_seed(17), n17, photonsPerJob=j_size, workgroupSize=128)})

    if tests_to_run in ("big", "full"):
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
        _emit_and_save(f"{tests_to_run}_ERROR", {
            "command": tests_to_run, "commit": commit, "driver": driver,
            "engine_js_sha256": eng_js_sha, "shader_sha256": exp_shader_sha,
            "gpu": resp.get("gpu"), "chrome": resp.get("chrome"),
            "error": resp.get("error"),
            "uncapturedError": resp.get("uncapturedError"),
            "deviceLost": resp.get("deviceLost"),
            "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    spec_map = {sp["id"]: sp for sp in specs}
    meta_errs_by_id: dict[str, list[str]] = {}

    # Section 9.1: check presence, shader hash, jobs/workgroups, and settings BEFORE any dose is read!
    for sp in specs:
        sid = sp["id"]
        m_errs = _verify_engine_run_meta(sp, eng.get(sid), exp_shader_sha)
        if m_errs:
            meta_errs_by_id[sid] = m_errs
            results.append((CheckResult(f"meta_{sid}", f"run metadata ({sid})", False, "presence, shader hash, jobs, settings", "; ".join(m_errs), "0 errors"), int(sp["settings"]["seed"]), {"settings": sp["settings"]}))
            continue
        data = eng[sid]
        ro = _decode_run_output(data["result_b64"], data["record_b64"], bool(data.get("fillerFound")))
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            rs = _spec_to_run_settings(sp)
            results.append((check_run_invariants(ro, rs, label=f"14_{sid}"), rs.seed, {"settings": sp["settings"]}))

    # Section 9.3 Test 17 full: fresh Chrome start with a new profile
    if tests_to_run == "full":
        fresh_spec = {"id": "17_fresh", "settings": mk_s(planned_seed(17), 14_000_000, photonsPerJob=j_size)}
        fresh_plan = {
            "mode": "engine",
            "table": table.tolist(),
            "table_sha256": table_sha256(table),
            "layout": layout,
            "functions_wgsl": fn_wgsl,
            "engine_wgsl": eng_wgsl,
            "shaders": {},
            "engine_runs": [fresh_spec],
        }
        fresh_resp = _run_in_chrome(fresh_plan, timeout_s=1200)
        if not fresh_resp.get("ok"):
            results.append((CheckResult("14_17_fresh", "fresh Chrome profile run", False, "ok", str(fresh_resp.get("error")), "ok"), planned_seed(17), {}))
        else:
            fd = fresh_resp.get("engine", {}).get("17_fresh")
            fm_errs = _verify_engine_run_meta(fresh_spec, fd, exp_shader_sha)
            if fm_errs:
                meta_errs_by_id["17_fresh"] = fm_errs
                results.append((CheckResult("meta_17_fresh", "run metadata (17_fresh)", False, "presence, shader hash, jobs, settings", "; ".join(fm_errs), "0 errors"), planned_seed(17), {}))
            else:
                decoded["17_fresh"] = _decode_run_output(fd["result_b64"], fd["record_b64"], bool(fd.get("fillerFound")))
                results.append((check_run_invariants(decoded["17_fresh"], _spec_to_run_settings(fresh_spec), label="14_17_fresh"), planned_seed(17), {}))

    # Evaluate planned tests (missing -> FAIL, never silently skipped!)
    if tests_to_run in ("quick", "full"):
        for sid in ("8a", "8b", "8c"):
            st = spec_map[sid]["settings"]
            if sid not in decoded:
                results.append((CheckResult(sid, "Photon by photon", False, "valid run", "missing or invalid run", "PASS"), secret8, {"secret8": secret8, "settings": st}))
            else:
                rs = _spec_to_run_settings(spec_map[sid])
                ref, dbg = simulate(rs, table, mode="f64", record_step1_debug=True)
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
            rs15c = _spec_to_run_settings(spec_map["15c"])
            ref15c = simulate(rs15c, table, mode="f64")
            results.append((check_test15c_high_photon(decoded["15c"], ref15c), planned_seed(15), {"firstPhoton": 399_980_000}))

        if "16a" not in decoded:
            results.append((CheckResult("16a", "Axes (200k shifted)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 0), {}))
            results.append((CheckResult("16d", "Axes (vs 64-bit Python)", False, "valid run", "missing or invalid run", "PASS"), planned_seed(16, 0), {}))
        else:
            results.append((check_test16a_axes(decoded["16a"]), planned_seed(16, 0), {}))
            rs16a = _spec_to_run_settings(spec_map["16a"])
            ref16a = simulate(rs16a, table, mode="f64")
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
                ref9 = simulate(rs9, table, mode="f64", chunk_size=1_000_000)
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
            rs18 = _spec_to_run_settings(spec_map["18"])
            results.append((check_test18_random_beam(decoded["18"], rs18, table), planned_seed(18), t18_inputs))

        req20 = ["20_pz", "20_nz", "20_px", "20_nx", "20_py", "20_ny"]
        if not all(k in decoded for k in req20):
            miss20 = [k for k in req20 if k not in decoded]
            results.append((CheckResult("20", "Six axes", False, "6 runs", f"missing: {miss20}", "PASS"), planned_seed(20, 0), {}))
        else:
            results.append((check_test20_six_axes([decoded[k] for k in req20]), planned_seed(20, 0), {}))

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
        results.append((CheckResult(
            "22", "Refusals", t22_ok,
            "all refusals and 3 error scopes enforced",
            "OK" if t22_ok else str(t22r.get("failures") or t22_resp.get("error")),
            "0 failures",
        ), planned_seed(22), {}))

    for r, r_seed, r_inputs in results:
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
            "status": "PASS" if r.passed else "FAIL",
        })
    return 0 if all(r.passed for r, _, _ in results) else 1


def _run_single_engine_again(test_id: str, seed: int, inputs: dict[str, Any], *, prefix: str) -> int:
    """Run one engine test (or Test 22) for `again` using saved seed and inputs."""
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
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
            "status": "PASS" if r.passed else "FAIL",
        })
        return 0 if r.passed else 1
    if test_id == "22":
        t22_resp = _run_in_chrome({
            "mode": "t22", "table": table.tolist(), "table_sha256": table_sha256(table),
            "layout": layout, "functions_wgsl": fn_wgsl, "shaders": {},
        }, timeout_s=300)
        t22r = t22_resp.get("t22_right", {})
        ok = bool(t22_resp.get("ok")) and bool(t22r.get("pass"))
        _emit_and_save(f"{prefix}_t22", {
            "command": prefix, "test": "22", "name": "Refusals", "seed": seed,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": t22_resp.get("gpu"), "driver": driver, "chrome": t22_resp.get("chrome"),
            "limit": "all refusals and 3 error scopes enforced",
            "measured": "OK" if ok else str(t22r.get("failures") or t22_resp.get("error")),
            "status": "PASS" if ok else "FAIL",
        })
        return 0 if ok else 1

    def mk_s(sd: int, photons: int, **kw: Any) -> dict[str, Any]:
        return _mk_engine_spec_settings("again", sd, photons, j_size, **kw)

    specs: list[dict[str, Any]] = []
    if test_id.startswith("14_") and isinstance(inputs.get("settings"), dict):
        st = dict(inputs["settings"])
        st["runNumber"] = secrets.randbits(32)
        validate_seed_allowed(int(st["seed"]), "again")
        specs = [{"id": test_id[3:], "settings": st}]
    elif test_id in ("8", "8a", "8b", "8c"):
        s8 = int(inputs.get("secret8", seed))
        if test_id in ("8", "8a"):
            specs.append({"id": "8a", "settings": mk_s(s8, 1000, startEnergy=ELECTRON_MASS_KEV, beamSize=10.0)})
        if test_id in ("8", "8b"):
            specs.append({"id": "8b", "settings": mk_s(s8, 1000, startEnergy=30.0, beamSize=4.0)})
        if test_id in ("8", "8c"):
            specs.append({"id": "8c", "settings": mk_s(s8, 1000, startEnergy=511.0, beamSize=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)})
    elif test_id == "9":
        specs = [{"id": "9", "settings": mk_s(seed, 14_000_000)}]
    elif test_id == "11b":
        specs = [{"id": "11b", "settings": mk_s(seed, 200_000, beamSize=0.0, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0))}]
    elif test_id == "12":
        specs = [{"id": "12", "settings": mk_s(seed, 14_000_000)}]
    elif test_id == "13":
        specs = [{"id": "13", "settings": mk_s(seed, 14_000_000, cutoff=100.0)}]
    elif test_id == "15b":
        specs = [
            {"id": "15b_e5", "skip_run_wrapper": True, "settings": mk_s(seed, 1000, startEnergy=5.0)},
            {"id": "15b_t5", "skip_run_wrapper": True, "custom_table": [5.0] * 512, "settings": mk_s(seed, 1000)},
            {"id": "15b_d12", "skip_run_wrapper": True, "settings": mk_s(seed, 1000, direction=(0.0, 0.0, 1.2))},
        ]
    elif test_id == "15c":
        fp = int(inputs.get("firstPhoton", 399_980_000))
        specs = [{"id": "15c", "skip_run_wrapper": True, "settings": mk_s(seed, 20_000, startEnergy=511.0, firstPhoton=fp)}]
    elif test_id in ("16a", "16d"):
        specs = [{"id": "16a", "settings": mk_s(seed, 200_000, face=(2.0, -1.0, 0.0))}]
    elif test_id == "16b":
        specs = [{"id": "16b", "settings": mk_s(seed, 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(1.9, -1.9, 0.0))}]
    elif test_id == "16c":
        specs = [{"id": "16c", "settings": mk_s(seed, 1_000_000, startEnergy=30.0, cutoff=100.0, beamSize=0.0, face=(2.1, -2.1, 0.0))}]
    elif test_id in ("17s", "17f"):
        n17 = 14_000_000 if test_id == "17f" else 1_000_000
        specs = [
            {"id": "17_J", "settings": mk_s(seed, n17, photonsPerJob=j_size)},
            {"id": "17_J2", "settings": mk_s(seed, n17, photonsPerJob=max(1, j_size // 2))},
            {"id": "17_65536", "settings": mk_s(seed, n17, photonsPerJob=65_536)},
        ]
        if test_id == "17f":
            specs.append({"id": "17_rev", "settings": mk_s(seed, n17, photonsPerJob=j_size, reverseJobs=True)})
    elif test_id == "18":
        if not all(k in inputs for k in ("startEnergy", "face", "direction")):
            raise RuntimeError("again test 18 requires saved startEnergy, face, and direction in result file")
        specs = [{"id": "18", "settings": mk_s(seed, 14_000_000, startEnergy=float(inputs["startEnergy"]), beamSize=0.0, face=tuple(inputs["face"]), direction=tuple(inputs["direction"]))}]
    elif test_id == "20":
        specs = [
            {"id": "20_pz", "settings": mk_s(planned_seed(20, 0), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 0.0), direction=(0.0, 0.0, 1.0))},
            {"id": "20_nz", "settings": mk_s(planned_seed(20, 1), 14_000_000, beamSize=0.0, face=(0.0, 0.0, 30.0), direction=(0.0, 0.0, -1.0))},
            {"id": "20_px", "settings": mk_s(planned_seed(20, 2), 14_000_000, beamSize=0.0, face=(-15.0, 0.0, 15.0), direction=(1.0, 0.0, 0.0))},
            {"id": "20_nx", "settings": mk_s(planned_seed(20, 3), 14_000_000, beamSize=0.0, face=(15.0, 0.0, 15.0), direction=(-1.0, 0.0, 0.0))},
            {"id": "20_py", "settings": mk_s(planned_seed(20, 4), 14_000_000, beamSize=0.0, face=(0.0, -15.0, 15.0), direction=(0.0, 1.0, 0.0))},
            {"id": "20_ny", "settings": mk_s(planned_seed(20, 5), 14_000_000, beamSize=0.0, face=(0.0, 15.0, 15.0), direction=(0.0, -1.0, 0.0))},
        ]
    else:
        raise RuntimeError(f"Unsupported test id for again: {test_id!r}")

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
        _emit_and_save(f"{prefix}_t{test_id}_ERROR", {
            "command": prefix, "test": test_id, "seed": seed, "inputs": inputs,
            "shader_sha256": exp_shader_sha, "commit": commit, "engine_js_sha256": eng_js_sha,
            "gpu": resp.get("gpu"), "driver": driver, "chrome": resp.get("chrome"),
            "error": resp.get("error"), "status": "FAIL",
        })
        return 1

    eng = resp.get("engine", {})
    decoded: dict[str, RunOutput] = {}
    checks: list[CheckResult] = []
    for sp in specs:
        sid = sp["id"]
        m_errs = _verify_engine_run_meta(sp, eng.get(sid), exp_shader_sha)
        if m_errs:
            checks.append(CheckResult(test_id, f"metadata ({sid})", False, "valid run", "; ".join(m_errs), "0 errors"))
            continue
        d = eng[sid]
        ro = _decode_run_output(d["result_b64"], d["record_b64"], bool(d.get("fillerFound")))
        decoded[sid] = ro
        if sid not in ("15b_e5", "15b_t5", "15b_d12"):
            checks.append(check_run_invariants(ro, _spec_to_run_settings(sp), label=f"14_{sid}"))

    if len(decoded) == len(specs):
        if test_id.startswith("14_"):
            pass  # already checked by check_run_invariants above
        elif test_id in ("8", "8a", "8b", "8c"):
            for sp in specs:
                rs = _spec_to_run_settings(sp)
                ref, dbg = simulate(rs, table, mode="f64", record_step1_debug=True)
                checks.append(check_test8_record(decoded[sp["id"]], ref, dbg, label=sp["id"]))
        elif test_id == "9":
            if decoded["9"].photons <= 0:
                checks.append(CheckResult("9", "Photons without a hit", False, "chi2<82.0; share_rel<=0.55%; bin_diff<=100", f"photons={decoded['9'].photons}", "photons>0 and all within limits"))
            else:
                ref9 = simulate(RunSettings(seed=seed, photons=14_000_000), table, mode="f64", chunk_size=1_000_000)
                checks.append(check_test9_no_hit(decoded["9"], ref9))
        elif test_id == "11b":
            checks.append(check_test11b_engine(decoded["11b"], tuple(specs[0]["settings"]["direction"])))
        elif test_id == "12":
            checks.append(check_test12_hits(decoded["12"]))
        elif test_id == "13":
            checks.append(check_test13_cutoff(decoded["13"]))
        elif test_id == "15b":
            checks.append(check_test15b_engine(decoded["15b_e5"], decoded["15b_t5"], decoded["15b_d12"]))
        elif test_id == "15c":
            rs15c = _spec_to_run_settings(specs[0])
            checks.append(check_test15c_high_photon(decoded["15c"], simulate(rs15c, table, mode="f64")))
        elif test_id == "16a":
            checks.append(check_test16a_axes(decoded["16a"]))
        elif test_id == "16d":
            rs16a = _spec_to_run_settings(specs[0])
            checks.append(check_test16d_vs_f64(decoded["16a"], simulate(rs16a, table, mode="f64")))
        elif test_id == "16b":
            checks.append(check_test16b_point(decoded["16b"]))
        elif test_id == "16c":
            checks.append(check_test16c_point(decoded["16c"]))
        elif test_id in ("17s", "17f"):
            others = [(sp["id"], decoded[sp["id"]]) for sp in specs[1:]]
            checks.append(check_test17_same_bits(decoded["17_J"], others, label=test_id))
        elif test_id == "18":
            checks.append(check_test18_random_beam(decoded["18"], _spec_to_run_settings(specs[0]), table))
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
    if rc == 0 and test_id in ("8", "8a", "8b", "8c"):
        new_s8 = _draw_secret8_seed()
        print(f"again: test {test_id} passed; running once with new secret seed={new_s8}")
        rc = _run_single_engine_again(test_id, new_s8, {"secret8": new_s8}, prefix="again_new")
    elif rc == 0 and test_id == "18":
        ne, nf, nd = _draw_t18_params()
        print("again: test 18 passed; running once with new random energy and direction")
        rc = _run_single_engine_again("18", seed, {"startEnergy": ne, "face": list(nf), "direction": list(nd)}, prefix="again_new")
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
    errs = []
    for k in range(30):
        exp_c = (c_int[k] / COUNTS_PER_KEV) / (SLICE_MASS_G * photons)
        got_c = float(curve[k])
        if not math.isfinite(got_c) or (got_c != 0.0 if exp_c == 0.0 else abs(got_c - exp_c) / exp_c > 0.00001):
            errs.append(f"curve[{k}] mismatch")
    for idx in range(900):
        exp_p = (c_int[C_PICTURE + idx] / COUNTS_PER_KEV) / (CELL_MASS_G * photons)
        got_p = float(picture[idx])
        if not math.isfinite(got_p) or (got_p != 0.0 if exp_p == 0.0 else abs(got_p - exp_p) / exp_p > 0.00001):
            errs.append(f"picture[{idx}] mismatch")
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


def _run_missing_b1_or_hidden(
    *,
    command: str,
    eng_dir: Path,
    missing: list[int],
    seeds: list[int],
    photons: int,
    energy_keV: float,
    beam_size_cm: float,
) -> tuple[bool, str, str]:
    """Run ONLY missing engine runs in a single Chrome start. Never overwrite existing run files."""
    _ensure_clean_for_chrome()
    eng_js_sha = _rebuild_ts()
    commit = _current_commit()
    driver = _driver_version()
    table = load_table()
    fn_wgsl = (REPO_ROOT / "engine" / "functions.wgsl").read_text(encoding="utf-8")
    eng_wgsl = (REPO_ROOT / "engine" / "engine.wgsl").read_text(encoding="utf-8")
    layout = json.loads((REPO_ROOT / "engine" / "layout.json").read_text(encoding="utf-8"))
    exp_shader_sha = _expected_final_shader_sha256(layout, fn_wgsl, eng_wgsl)
    j_size = _read_photons_per_job()

    specs: list[dict[str, Any]] = []
    for i in missing:
        specs.append({
            "id": f"run_{i}",
            "settings": {
                "seed": seeds[i],
                "runNumber": secrets.randbits(32),
                "photons": photons,
                "photonsPerJob": j_size,
                "startEnergy": energy_keV,
                "cutoff": 10.0,
                "beamSize": beam_size_cm,
                "face": [0.0, 0.0, 0.0],
                "direction": [0.0, 0.0, 1.0],
                "reverseJobs": False,
            },
        })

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
    resp = _run_in_chrome(plan, timeout_s=3600)
    if not resp.get("ok"):
        return False, commit, exp_shader_sha

    eng = resp.get("engine", {})
    gpu = resp.get("gpu", {})
    chrome = resp.get("chrome", "unknown")
    for sp, i in zip(specs, missing):
        sid = sp["id"]
        out_path = eng_dir / f"run_{i}.json"
        if out_path.exists():
            raise RuntimeError(f"Refusing to overwrite existing run file: {out_path}")
        m_errs = _verify_engine_run_meta(sp, eng.get(sid), exp_shader_sha)
        if m_errs:
            return False, commit, exp_shader_sha
        d = eng[sid]
        ro = _decode_run_output(d["result_b64"], d["record_b64"], bool(d.get("fillerFound")))
        inv = check_run_invariants(ro, _spec_to_run_settings(sp), label=f"{command}_{sid}")
        if not inv.passed:
            return False, commit, exp_shader_sha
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
            chrome=chrome,
            photons_per_job=j_size,
        )
        _save_json_exclusive(out_path, obj)
    return True, commit, exp_shader_sha


def cmd_b1(attempt_str: str) -> int:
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
        print(f"b1 refused: uncommitted changes in B1 paths:\n{r_stat.stdout.strip()}", file=sys.stderr)
        return 1

    g4_dir = REPO_ROOT / "results" / "b1" / "geant4" if attempt == 0 else REPO_ROOT / "results" / "b1" / "geant4" / f"attempt_{attempt}"
    eng_dir = REPO_ROOT / "results" / "b1" / "engine" / f"attempt_{attempt}"
    eng_dir.mkdir(parents=True, exist_ok=True)
    g4_seeds = [1_000_000 + 100 * attempt + 50 + i for i in range(10)]
    eng_seeds = [1_000_000 + 100 * attempt + i for i in range(10)]

    g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
    if g4_errs:
        print(f"b1 refused: Geant4 check failed ({len(g4_errs)} errors)", file=sys.stderr)
        _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
        return 1

    missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    commit = _current_commit()
    shader_sha = "unknown"
    if missing:
        ok_run, commit, shader_sha = _run_missing_b1_or_hidden(
            command="b1",
            eng_dir=eng_dir,
            missing=missing,
            seeds=eng_seeds,
            photons=14_000_000,
            energy_keV=ELECTRON_MASS_KEV,
            beam_size_cm=10.0,
        )
        if not ok_run:
            _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
            return 1

    try:
        eng_runs = [load_json_strict(eng_dir / f"run_{i}.json") for i in range(10)]
    except Exception:
        _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
        return 1
    if shader_sha == "unknown":
        shader_sha = str(eng_runs[0].get("shader_sha256", "unknown"))

    res = compare_b1(
        eng_runs,
        g4_runs,
        expected_engine_seeds=eng_seeds,
        expected_g4_seeds=g4_seeds,
        expected_photons=14_000_000,
        expected_energy_keV=ELECTRON_MASS_KEV,
        expected_beam_cm=10.0,
        check_g4_beam_cm=False,
        check_geometry=True,
        check_92_full=True,
    )
    if res.get("pre_errors"):
        # Pre-comparison failed (e.g., duplicate slice_counts, 9.2 error, metadata mismatch)
        print("b1 pre-comparison failed: " + "; ".join(str(x) for x in res["pre_errors"][:5]), file=sys.stderr)
        _emit_and_save_text(f"b1_a{attempt}", "B1: FAIL\nNoise rule: FAIL\n")
        return 1

    comp_path = REPO_ROOT / "results" / "b1" / f"comparison_attempt_{attempt}.json"
    if comp_path.exists():
        print(f"b1 refused: comparison file already exists (never overwritten): {comp_path.relative_to(REPO_ROOT)}", file=sys.stderr)
        return 1
    comp_obj = {
        "attempt": attempt,
        "tag": tag,
        "commit": commit,
        "shader_sha256": shader_sha,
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
    r_stat = _git("status", "--porcelain", "--", "engine")
    if r_stat.returncode != 0 or r_stat.stdout.strip():
        print(f"hidden refused: uncommitted changes in engine/:\n{r_stat.stdout.strip()}", file=sys.stderr)
        return 1

    energy = float(energy_s)
    width = float(width_s)
    if not math.isfinite(energy) or not math.isfinite(width):
        print("hidden refused: energy or width is not finite", file=sys.stderr)
        return 1
    photons_f = float(photons_s)
    if not math.isfinite(photons_f) or not photons_f.is_integer() or int(photons_f) < 1000:
        print(f"hidden refused: invalid photons={photons_s}", file=sys.stderr)
        return 1
    photons = int(photons_f)

    g4_dir = REPO_ROOT / "results" / "hidden" / "geant4"
    eng_dir = REPO_ROOT / "results" / "hidden" / "engine"
    eng_dir.mkdir(parents=True, exist_ok=True)
    g4_seeds = [3_900_050 + i for i in range(10)]
    eng_seeds = [3_900_000 + i for i in range(10)]

    g4_runs, g4_errs = check_geant4_folder(g4_dir, g4_seeds)
    if g4_errs:
        print(f"hidden refused: Geant4 check failed ({len(g4_errs)} errors)", file=sys.stderr)
        _emit_and_save_text("hidden", "FAIL\n")
        return 1

    missing = [i for i in range(10) if not (eng_dir / f"run_{i}.json").exists()]
    if missing:
        ok_run, _, _ = _run_missing_b1_or_hidden(
            command="hidden",
            eng_dir=eng_dir,
            missing=missing,
            seeds=eng_seeds,
            photons=photons,
            energy_keV=energy,
            beam_size_cm=width,
        )
        if not ok_run:
            _emit_and_save_text("hidden", "FAIL\n")
            return 1

    try:
        eng_runs = [load_json_strict(eng_dir / f"run_{i}.json") for i in range(10)]
    except Exception:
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
        check_geometry=True,
        check_92_full=True,
    )
    if res.get("pre_errors"):
        print("hidden pre-comparison failed: " + "; ".join(str(x) for x in res["pre_errors"][:5]), file=sys.stderr)
        _emit_and_save_text("hidden", "FAIL\n")
        return 1

    # Section 10 & 13: ONLY PASS or FAIL for each slice (no doses or differences!)
    lines = ["PASS" if res["pass"] else "FAIL"]
    for s in res.get("slices", []):
        lines.append("PASS" if s["pass"] else "FAIL")
    _emit_and_save_text("hidden", "\n".join(lines) + "\n")
    return 0 if res["pass"] else 1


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
