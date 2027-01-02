"""Pass/fail checks for all tests of METHODOLOGY.md section 9 and 7.4/7.5."""
from __future__ import annotations

import base64
import copy
import csv
import functools
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy import integrate, optimize, stats

from reference import (
    BINS,
    C_LEFT,
    C_PHOTON_SUM,
    C_PICTURE,
    C_PROFILE,
    C_SLICE,
    COUNTS_PER_KEV,
    ELECTRON_MASS_KEV,
    OFFICIAL_PHILOX_VECTORS,
    RECORD_PHOTONS,
    RECORD_WORDS,
    RESULT_WORDS,
    SLICES,
    W_COMPTON,
    W_CUTOFF,
    W_ERRORS,
    W_FINISHED,
    counts_vec,
    W_FIRST_HITS,
    W_LEFT,
    W_NO_HIT,
    W_PHOTOELECTRIC,
    W_PHOTONS,
    W_RUN_NUMBER,
    W_SEED,
    RunOutput,
    RunSettings,
    compute_gap,
    counts_vec,
    in_range_vec,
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
TEST16_NO_HIT_LIMIT = 130  # Sabian, 2 Jan 2027 (9.3, 9.4)
TEST16D_SLICE_L1_LIMIT = 0.001  # 0.1%
TEST16D_PROFILE_L1_LIMIT = 0.005  # 0.5%
TEST16D_PICTURE_L1_LIMIT = 0.005  # 0.5%
TEST20_COMPTON_REL_LIMIT = 0.0017  # 0.17%
TEST20_PE_REL_LIMIT = 0.006  # 0.6%
TEST20_LEFT_REL_LIMIT = 0.0017  # 0.17%

TEST3_WORST_LIMITS: dict[str, float] = {
    "log_unit_abs_mid": 2.0 ** -21,
    "log_unit_ulp_out": 4.0,
    "log_energy_ulp": 4.0,
    "exp_ulp_ratio": 1.0,
    "sin_abs": 2.0 ** -11,
    "cos_abs": 2.0 ** -11,
    "div_ulp": 2.5,
    "invsqrt_ulp": 2.0,
}
TEST10_REQUIRED_ENERGIES: tuple[float, ...] = (511.0, 200.0, 60.0, 20.0)
DEVICE_TEST_SHADER_NAMES: tuple[str, ...] = (
    "SHADER_LOG",
    "SHADER_SINCOS",
    "SHADER_EXP",
    "SHADER_DIV",
    "SHADER_INVSQRT",
)
_CANONICAL_UINT_STR_RE = re.compile(r"0|[1-9][0-9]*")
_HEX64_RE = re.compile(r"[0-9a-f]{64}")


def parse_canonical_uint_str(v: Any) -> int | None:
    """Points 35 & 36: non-negative whole number as canonical ASCII decimal text (no leading zeros, sign, space, or _)."""
    if not isinstance(v, str) or not _CANONICAL_UINT_STR_RE.fullmatch(v):
        return None
    return int(v)


def extract_device_test_shader_hashes(device_test_ts: Path) -> tuple[str, list[str]]:
    """Point 37 (§9.1): derive the 5 shader SHA-256 hashes and combined hash directly from committed device_test.ts."""
    text = device_test_ts.read_text(encoding="utf-8")
    codes: list[str] = []
    hashes: list[str] = []
    for name in DEVICE_TEST_SHADER_NAMES:
        pat = re.compile(rf"const\s+{re.escape(name)}\s*=\s*(?:/\*\s*wgsl\s*\*/\s*)?`([^`]*)`\s*;")
        matches = pat.findall(text)
        if len(matches) != 1:
            raise ValueError(f"Expected exactly 1 definition of {name} in {device_test_ts}, found {len(matches)}")
        code = matches[0]
        codes.append(code)
        hashes.append(hashlib.sha256(code.encode("utf-8")).hexdigest())
    combined = hashlib.sha256("\n".join(codes).encode("utf-8")).hexdigest()
    return combined, hashes


def check_test3_shader_hashes(
    got_combined: Any,
    got_hashes: Any,
    expected_combined: str,
    expected_hashes: list[str],
) -> list[str]:
    """Point 37 (§9.1): compare observed Test 3 shader hashes against committed device_test.ts."""
    errs: list[str] = []
    if not isinstance(got_combined, str) or not _HEX64_RE.fullmatch(got_combined):
        errs.append("invalid test 3 combined shader hash")
    elif got_combined != expected_combined:
        errs.append(f"test 3 combined shader hash mismatch ({got_combined} != {expected_combined})")
    if (
        not isinstance(got_hashes, list)
        or not all(isinstance(h, str) and _HEX64_RE.fullmatch(h) for h in got_hashes)
    ):
        errs.append("invalid test 3 shader hash list")
        return errs
    if len(got_hashes) != len(expected_hashes):
        errs.append(f"test 3 shader count mismatch ({len(got_hashes)} != {len(expected_hashes)})")
    elif len(set(got_hashes)) != len(expected_hashes):
        errs.append("duplicate hash in test 3 shader hash list")
    elif got_hashes != expected_hashes:
        missing = [h for h in expected_hashes if h not in got_hashes]
        extra = [h for h in got_hashes if h not in expected_hashes]
        if missing or extra:
            errs.append(f"test 3 shader hashes mismatch (missing={len(missing)}, extra={len(extra)})")
        else:
            errs.append("test 3 shader hash order mismatch")
    return errs


def _f2u(val: float) -> int:
    return int(np.float32(val).view(np.uint32))


# Shared Test 15a bit-pattern input list (used by both GPU small test and selftest, point 28)
T15A_BITS: tuple[int, ...] = (
    0,
    _f2u(10.0), _f2u(512.0), _f2u(100.0), _f2u(5.0), _f2u(600.0),
    _f2u(0.09), _f2u(6.0), _f2u(0.01), _f2u(7.0),
    _f2u(0.0), _f2u(1000.0), _f2u(-1.0), _f2u(1500.0),
    _f2u(0.99), _f2u(1.01), _f2u(0.9999), _f2u(1.0001),
    1, 29, 30, 0xFFFFFFFF,
    0x7FC00000,  # NaN
    0x7F800000,  # +Inf
    0xFF800000,  # -Inf
)


def expected_t15a_counts(bits_seq: list[int] | tuple[int, ...] = T15A_BITS) -> np.ndarray:
    """Expected 9 error word counts for tests/shaders/t15a_errors.wgsl on bits_seq."""
    bits = np.array(bits_seq, dtype=np.uint32)
    fvals = bits.view(np.float32)
    ivals = bits.view(np.int32)
    return np.array([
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


def validate_chrome_version(chrome: Any) -> bool:
    """Section 4: require full Chrome version (never 'unknown' or shortened x.0.0.0)."""
    if not isinstance(chrome, str):
        return False
    s = chrome.strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", s):
        return False
    if re.fullmatch(r"\d+\.0\.0\.0", s):
        return False
    return True


def validate_driver_version(driver: Any) -> bool:
    """Section 4: require real NVIDIA driver version (never 'unknown' or empty)."""
    if not isinstance(driver, str):
        return False
    s = driver.strip()
    return bool(re.fullmatch(r"\d+(?:\.\d+)+", s))


def verify_expected_case_names(got_names: list[str], expected_names: tuple[str, ...]) -> list[str]:
    """Point 16: FAIL if any expected case is missing, duplicated, or unknown."""
    errs: list[str] = []
    counts = Counter(got_names)
    exp_set = set(expected_names)
    got_set = set(got_names)
    missing = [n for n in expected_names if n not in got_set]
    dups = sorted(n for n, c in counts.items() if c > 1)
    unknown = sorted(n for n in got_set if n not in exp_set)
    if missing:
        errs.append(f"missing({len(missing)}): {', '.join(missing[:5])}")
    if dups:
        errs.append(f"duplicate({len(dups)}): {', '.join(dups[:5])}")
    if unknown:
        errs.append(f"unknown({len(unknown)}): {', '.join(unknown[:5])}")
    return errs


def check_counters_text_match(counters_text: Any, raw_counters: np.ndarray) -> list[str]:
    """Section 7.5 (point 31 & 35/36): compare 1,112 canonical BigInt text counters against raw words."""
    if not isinstance(counters_text, list) or len(counters_text) != 1112:
        got_len = len(counters_text) if isinstance(counters_text, list) else type(counters_text).__name__
        return [f"counters_text_invalid_length:{got_len}"]
    for i in range(1112):
        v = counters_text[i]
        parsed = parse_canonical_uint_str(v)
        if parsed is None or parsed != int(raw_counters[i]):
            return [f"counters_text_mismatch:idx_{i}"]
    return []


def decode_result_only_b64(res_b64: str, filler_found: bool) -> RunOutput:
    """Decode base64 result buffer alone (Point 2: allows checking 9.2 even if record_b64 is missing)."""
    raw_res = base64.b64decode(res_b64, validate=True)
    if len(raw_res) != RESULT_WORDS * 4:
        raise ValueError(f"Expected {RESULT_WORDS * 4} result bytes, got {len(raw_res)}")
    w = np.frombuffer(raw_res, dtype="<u4").copy()
    lo = w[0:2224:2].astype(np.uint64)
    hi = w[1:2224:2].astype(np.uint64)
    counters = lo + (hi << np.uint64(32))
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
        record=np.zeros((RECORD_PHOTONS, RECORD_WORDS), dtype=np.uint32),
        filler_ok=not filler_found,
    )


def decode_record_b64(rec_b64: str) -> np.ndarray:
    """Decode base64 record buffer with exact byte-length validation."""
    raw_rec = base64.b64decode(rec_b64, validate=True)
    if len(raw_rec) != RECORD_PHOTONS * RECORD_WORDS * 4:
        raise ValueError(f"Expected {RECORD_PHOTONS * RECORD_WORDS * 4} record bytes, got {len(raw_rec)}")
    return np.frombuffer(raw_rec, dtype="<u4").copy().reshape(RECORD_PHOTONS, RECORD_WORDS)


RECORD_FLOAT_WORDS: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13)
HARNESS_STATUS_NULL_FIELDS: tuple[str, ...] = (
    "error",
    "deviceLost",
    "scopeError",
    "uncapturedError",
    "externalViolation",
)


def check_record_finite(record: np.ndarray) -> list[str]:
    """Section 9.1 / 11.1 (point 39): verify decimal words 1..7 and 10..13 of all 1,000 record rows are finite.
    Never interprets integer words (0, 8, 9, 14, 15) as decimals."""
    if not isinstance(record, np.ndarray) or record.shape != (RECORD_PHOTONS, RECORD_WORDS) or record.dtype != np.uint32:
        return ["record_invalid_shape"]
    bad_words: list[int] = []
    for w in RECORD_FLOAT_WORDS:
        if not bool(np.all(np.isfinite(record[:, w].view(np.float32)))):
            bad_words.append(w)
    if bad_words:
        return [f"record_non_finite_words:{bad_words}"]
    return []


def check_harness_response_ok(resp: Any) -> list[str]:
    """Point 38 (§9.1): require literal ok===True and all five nullable top-level status fields present and None."""
    if not isinstance(resp, dict):
        return ["missing_harness_response"]
    errs: list[str] = []
    if "ok" not in resp or resp["ok"] is not True:
        errs.append("harness_ok_not_true")
    for k in HARNESS_STATUS_NULL_FIELDS:
        if k not in resp:
            errs.append(f"missing_harness_{k}")
        elif resp[k] is not None:
            errs.append(f"harness_{k}:{resp[k]}")
    return errs


def decode_run_output_b64(res_b64: str, rec_b64: str, filler_found: bool) -> RunOutput:
    """Decode base64 result and record buffers with exact byte-length validation."""
    ro = decode_result_only_b64(res_b64, filler_found)
    ro.record = decode_record_b64(rec_b64)
    return ro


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


def _strip_wgsl_comments(text: str) -> tuple[str, list[str]]:
    """Strip // line comments and nesting-aware /* ... */ block comments (WGSL spec), replacing with spaces."""
    out: list[str] = []
    i = 0
    n = len(text)
    depth = 0
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if depth == 0 and ch == "/" and nxt == "/":
            out.append(" ")
            i += 2
            while i < n and text[i] not in _WGSL_LINE_ENDS:
                i += 1
            continue
        if ch == "/" and nxt == "*":
            if depth == 0:
                out.append(" ")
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
    errs = ["unterminated_wgsl_block_comment"] if depth > 0 else []
    return "".join(out), errs


_TS_REGEX_PRECEDING_KEYWORDS = frozenset({
    "return", "case", "throw", "delete", "void", "typeof", "in",
    "instanceof", "new", "of", "await", "yield", "do", "else",
    "export", "default",
})
_TS_CTRL_PAREN_KEYWORDS = frozenset({"if", "while", "for", "for_await", "with"})
_TS_LINE_ENDS = frozenset({"\n", "\r", "\u2028", "\u2029"})
_TS_STRING_LINE_ENDS = frozenset({"\n", "\r"})
_WGSL_LINE_ENDS = frozenset({"\n", "\x0b", "\x0c", "\r", "\x85", "\u2028", "\u2029"})


def _is_ts_ident_start(ch: str) -> bool:
    return ch in ("_", "$") or ch.isalpha()


def _is_ts_ident_part(ch: str) -> bool:
    return ch in ("_", "$") or ch.isalnum() or ("a" + ch).isidentifier()


def _strip_ts_comments(text: str) -> tuple[str, list[str]]:
    """Strip TypeScript // and /* ... */ comments ONLY outside strings, templates, and regex literals (point 13).

    Numbers inside strings and regex literals are preserved so _NUM_LITERAL_RE searches them.
    Any unterminated string, template, block comment, or regex literal returns a scan error (FAIL).
    """
    out: list[str] = []
    scan_errors: list[str] = []
    i = 0
    n = len(text)
    # Brace stack entries: ("tpl", None) for `${...}` or ("block", None) for `{...}`
    brace_stack: list[str] = []
    # Paren stack entries: True if `(` followed if/while/for/with, else False
    paren_stack: list[bool] = []
    in_quote: str | None = None  # "'", '"', or "`"
    can_start_regex = True
    prev_kw: str | None = None
    prev_was_dot = False

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        if in_quote is not None:
            if ch == "\\" and i + 1 < n:
                out.append(ch)
                out.append(nxt)
                i += 2
                continue
            if in_quote in ("'", '"') and ch in _TS_STRING_LINE_ENDS:
                scan_errors.append("unterminated_ts_string")
                in_quote = None
                out.append(ch)
                i += 1
                continue
            if in_quote == "`" and ch == "$" and nxt == "{":
                out.append(ch)
                out.append(nxt)
                brace_stack.append("tpl")
                in_quote = None
                can_start_regex = True
                prev_kw = None
                prev_was_dot = False
                i += 2
                continue
            out.append(ch)
            if ch == in_quote:
                in_quote = None
                can_start_regex = False
                prev_kw = None
                prev_was_dot = False
            i += 1
            continue

        # Whitespace: preserve without changing token state
        if ch.isspace():
            out.append(ch)
            i += 1
            continue

        # Line comment //
        if ch == "/" and nxt == "/":
            out.append(" ")
            i += 2
            while i < n and text[i] not in _TS_LINE_ENDS:
                i += 1
            continue

        # Block comment /* ... */
        if ch == "/" and nxt == "*":
            out.append(" ")
            i += 2
            closed = False
            while i < n:
                if text[i] == "*" and i + 1 < n and text[i + 1] == "/":
                    i += 2
                    closed = True
                    break
                i += 1
            if not closed:
                scan_errors.append("unterminated_ts_block_comment")
            continue

        # Regex literal vs division operator /
        if ch == "/":
            if can_start_regex:
                out.append(ch)
                i += 1
                in_class = False
                closed = False
                while i < n:
                    rc = text[i]
                    if rc in _TS_LINE_ENDS:
                        break
                    if rc == "\\":
                        if i + 1 < n and text[i + 1] not in _TS_LINE_ENDS:
                            out.append(rc)
                            out.append(text[i + 1])
                            i += 2
                            continue
                        break
                    out.append(rc)
                    i += 1
                    if in_class:
                        if rc == "]":
                            in_class = False
                    else:
                        if rc == "[":
                            in_class = True
                        elif rc == "/":
                            closed = True
                            break
                if not closed:
                    scan_errors.append("unterminated_ts_regex")
                else:
                    # Consume regex flags
                    while i < n and text[i].isalpha():
                        out.append(text[i])
                        i += 1
                can_start_regex = False
                prev_kw = None
                prev_was_dot = False
                continue
            else:
                # Division `/` or `/=`
                out.append(ch)
                i += 1
                if i < n and text[i] == "=":
                    out.append("=")
                    i += 1
                can_start_regex = True
                prev_kw = None
                prev_was_dot = False
                continue

        # String / template start
        if ch in ("'", '"', "`"):
            in_quote = ch
            out.append(ch)
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue

        # Identifiers / keywords
        if _is_ts_ident_start(ch):
            start = i
            i += 1
            while i < n and _is_ts_ident_part(text[i]):
                i += 1
            word = text[start:i]
            out.append(word)
            if not prev_was_dot and prev_kw == "for" and word == "await":
                can_start_regex = False
                prev_kw = "for_await"
            elif not prev_was_dot and word in _TS_REGEX_PRECEDING_KEYWORDS:
                can_start_regex = True
                prev_kw = word
            elif not prev_was_dot and word in _TS_CTRL_PAREN_KEYWORDS:
                can_start_regex = False
                prev_kw = word
            else:
                can_start_regex = False
                prev_kw = None
            prev_was_dot = False
            continue

        # Numeric literal (keep intact and mark division-follows)
        if ch.isdigit() or (ch == "." and nxt.isdigit()):
            start = i
            i += 1
            while i < n and (text[i].isalnum() or text[i] in ("_", ".")):
                if text[i] in ("e", "E", "p", "P") and i + 1 < n and text[i + 1] in ("+", "-"):
                    i += 2
                    continue
                i += 1
            out.append(text[start:i])
            can_start_regex = False
            prev_kw = None
            prev_was_dot = False
            continue

        # Delimiters & operators
        if ch == "{":
            brace_stack.append("block")
            out.append(ch)
            can_start_regex = True
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue
        if ch == "}":
            out.append(ch)
            i += 1
            if brace_stack:
                kind = brace_stack.pop()
                if kind == "tpl":
                    in_quote = "`"
                    prev_kw = None
                    prev_was_dot = False
                    continue
            can_start_regex = True
            prev_kw = None
            prev_was_dot = False
            continue
        if ch == "(":
            paren_stack.append(prev_kw in _TS_CTRL_PAREN_KEYWORDS)
            out.append(ch)
            can_start_regex = True
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue
        if ch == ")":
            is_ctrl = paren_stack.pop() if paren_stack else False
            out.append(ch)
            can_start_regex = is_ctrl
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue
        if ch == "[":
            out.append(ch)
            can_start_regex = True
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue
        if ch == "]":
            out.append(ch)
            can_start_regex = False
            prev_kw = None
            prev_was_dot = False
            i += 1
            continue
        if (ch == "+" and nxt == "+") or (ch == "-" and nxt == "-"):
            out.append(ch)
            out.append(nxt)
            # Postfix ++/-- keeps can_start_regex=False; prefix keeps True
            prev_kw = None
            prev_was_dot = False
            i += 2
            continue
        if ch == "!":
            out.append(ch)
            if nxt == "=":
                out.append("=")
                i += 2
                if i < n and text[i] == "=":
                    out.append("=")
                    i += 1
                can_start_regex = True
            else:
                # Prefix `!x` when can_start_regex is True; TS postfix `x!` when False
                i += 1
            prev_kw = None
            prev_was_dot = False
            continue
        if ch == ".":
            if text[i : i + 3] == "...":
                out.append("...")
                can_start_regex = True
                prev_was_dot = False
                i += 3
            else:
                out.append(".")
                can_start_regex = False
                prev_was_dot = True
                i += 1
            prev_kw = None
            continue

        # Any other punctuation/operator (=, :, ;, ,, ?, +, -, *, %, &, |, ^, ~, <, >)
        out.append(ch)
        can_start_regex = True
        prev_kw = None
        prev_was_dot = False
        i += 1

    if in_quote is not None:
        scan_errors.append("unterminated_ts_string")
    return "".join(out), scan_errors


def _strip_py_comments(text: str) -> tuple[str, list[str]]:
    """Strip Python # comments ONLY outside single, double, and triple-quoted strings (point 13)."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_quote: str | None = None  # "'", '"', "'''", '"""'
    while i < n:
        ch = text[i]
        if in_quote is not None:
            if ch == "\\" and i + 1 < n:
                out.append(ch)
                out.append(text[i + 1])
                i += 2
                continue
            if len(in_quote) == 3 and text[i : i + 3] == in_quote:
                out.append(in_quote)
                in_quote = None
                i += 3
                continue
            if len(in_quote) == 1 and ch == in_quote:
                out.append(ch)
                in_quote = None
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if ch == "#":
            out.append(" ")
            i += 1
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch in ("'", '"'):
            if text[i : i + 3] == ch * 3:
                in_quote = ch * 3
                out.append(in_quote)
                i += 3
            else:
                in_quote = ch
                out.append(ch)
                i += 1
            continue
        out.append(ch)
        i += 1
    errs = ["unterminated_py_string"] if in_quote is not None else []
    return "".join(out), errs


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


_CHECK_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?[a-zA-Z]?|&&|>=|<=|[(),.+]")


def _is_wgsl_ident_continue_or_dot(ch: str) -> bool:
    """Point 12: WGSL identifiers allow Unicode XID_Continue (letters, digits, combining marks like U+0301, _); '.' is member access."""
    if ch in (".", "_"):
        return True
    if ("a" + ch).isidentifier():
        return True
    return unicodedata.category(ch) in ("Lu", "Ll", "Lt", "Lm", "Lo", "Mn", "Mc", "Nd", "Nl", "Pc")


def _compile_wgsl_check_regex(call: str) -> re.Pattern[str]:
    tokens = _CHECK_TOKEN_RE.findall(call)
    assert "".join(tokens) == re.sub(r"\s+", "", call), f"Unmatched token in {call!r}"
    pattern = r"\s*".join(re.escape(t) for t in tokens)
    return re.compile(pattern)


_EXPECTED_ENGINE_CHECK_PATTERNS = [(call, _compile_wgsl_check_regex(call)) for call in EXPECTED_ENGINE_CHECKS]


def check_engine_wgsl_checks(wgsl_text: str) -> CheckResult:
    """Section 9.1 & 7.4: each of the 9 exact check() calls appears exactly once (comments and whitespace ignored)."""
    stripped, scan_errs = _strip_wgsl_comments(wgsl_text)
    if scan_errs:
        return CheckResult(
            test="15_static",
            name="engine.wgsl 9 check() calls",
            passed=False,
            limit="each of 9 calls exactly once",
            measured=f"scan error: {', '.join(scan_errs)}",
            expected="9/9 count=1",
        )
    counts = {}
    bad = []
    for call, pat in _EXPECTED_ENGINE_CHECK_PATTERNS:
        c = 0
        for m in pat.finditer(stripped):
            if m.start() > 0 and _is_wgsl_ident_continue_or_dot(stripped[m.start() - 1]):
                continue
            c += 1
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


EXPECTED_LAYOUT_76: list[tuple[str, int]] = [
    ("SLICES", 30),
    ("BINS", 30),
    ("C_SLICE", 0),
    ("C_PROFILE", 30),
    ("C_PICTURE", 210),
    ("C_LEFT", 1110),
    ("C_PHOTON_SUM", 1111),
    ("W_FIRST_HITS", 2224),
    ("W_NO_HIT", 2254),
    ("W_FINISHED", 2255),
    ("W_COMPTON", 2256),
    ("W_PHOTOELECTRIC", 2257),
    ("W_CUTOFF", 2258),
    ("W_LEFT", 2259),
    ("W_ERRORS", 2260),
    ("W_SEED", 2269),
    ("W_RUN_NUMBER", 2270),
    ("W_PHOTONS", 2271),
    ("RESULT_WORDS", 2272),
    ("RECORD_PHOTONS", 1000),
    ("RECORD_WORDS", 16),
]

CORE_ENGINE_FILES: tuple[str, ...] = (
    "engine.ts",
    "engine.wgsl",
    "functions.wgsl",
    "constants.csv",
    "make_table.py",
)

PAGE_ENGINE_FILES: tuple[str, ...] = (
    "page.ts",
    "index.html",
)


def _find_unsourced_literals(text: str, fname: str, allowed: set[int | float], *, lang: str = "wgsl") -> list[str]:
    if lang == "py":
        stripped, scan_errs = _strip_py_comments(text)
    elif lang == "ts":
        stripped, scan_errs = _strip_ts_comments(text)
    elif lang == "html":
        stripped, scan_errs = text, []
    else:
        stripped, scan_errs = _strip_wgsl_comments(text)
    found: list[str] = [f"{fname}:SCAN_ERROR:{e}" for e in scan_errs]
    for m in _NUM_LITERAL_RE.finditer(stripped):
        raw = m.group(0)
        val = _parse_numeric_token(raw)
        if val is None:
            found.append(f"{fname}:UNPARSEABLE:{raw}")
            continue
        if val not in allowed:
            found.append(f"{fname}:{raw}")
    return found


def load_layout_json(layout_path: Path) -> dict[str, Any]:
    """Read layout.json as a JSON object, or raise ValueError naming only the file (never a full path)."""
    label = f"{layout_path.parent.name}/{layout_path.name}"
    if not layout_path.is_file():
        raise ValueError(f"{label}:missing")
    try:
        pairs = json.loads(layout_path.read_text(encoding="utf-8"), object_pairs_hook=tuple)
    except Exception as exc:
        raise ValueError(f"{label}:parse_error:{type(exc).__name__}") from None
    if not isinstance(pairs, tuple):
        raise ValueError(f"{label}:not_object")
    return dict(pairs)


def check_engine_constants(
    engine_dir: Path,
    *,
    require_core_files: bool = True,
    require_page_files: bool = False,
) -> CheckResult:
    """Section 9.1 (Gaps 1 & 2): every numeric literal in all .ts/.wgsl/.html/.py files under engine/
    (except 0, 1, 2 and listed page.ts/index.html) must match constants.csv or layout.json exactly.
    Every constants.csv row requires non-empty name, value, and source; layout.json must equal §7.6 exactly."""

    constants_csv = engine_dir / "constants.csv"
    layout_json = engine_dir / "layout.json"
    bad: list[str] = []

    if require_core_files:
        for req in CORE_ENGINE_FILES:
            p_req = engine_dir / req
            if not p_req.is_file():
                bad.append(f"missing_required:{req}")
            elif not p_req.read_text(encoding="utf-8").strip():
                bad.append(f"empty_required:{req}")
    if require_page_files:
        for req in PAGE_ENGINE_FILES:
            p_req = engine_dir / req
            if not p_req.is_file():
                bad.append(f"missing_required:{req}")
            elif not p_req.read_text(encoding="utf-8").strip():
                bad.append(f"empty_required:{req}")

    if not constants_csv.is_file() or not layout_json.is_file():
        if not layout_json.is_file():
            bad.append("missing_required:layout.json")
        return CheckResult(
            test="constants",
            name="engine constants check",
            passed=False,
            limit="all literals sourced; required files present; layout==§7.6",
            measured="; ".join(bad) if bad else "missing constants.csv or layout.json",
            expected="present and complete",
        )

    allowed: set[int | float] = {0, 1, 2}
    # Gap 2: layout.json must match section 7.6 EXACTLY (same names, same int values, same order, no duplicates)
    parse_ok = False
    try:
        raw_pairs = json.loads(layout_json.read_text(encoding="utf-8"), object_pairs_hook=tuple)
        parse_ok = True
    except Exception as exc:
        bad.append(f"layout.json:parse_error:{type(exc).__name__}")
        raw_pairs = None
    if isinstance(raw_pairs, tuple):
        layout_keys = [k for k, _ in raw_pairs]
        if len(layout_keys) != len(set(layout_keys)):
            bad.append("layout.json:duplicate_keys")
        ok_types = all(isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool) for k, v in raw_pairs)
        if not ok_types or list(raw_pairs) != EXPECTED_LAYOUT_76:
            bad.append("layout.json:mismatch_section_7_6")
        for _, v in raw_pairs:
            if isinstance(v, int) and not isinstance(v, bool):
                allowed.add(v)
    elif parse_ok:
        bad.append("layout.json:not_object")

    # Gap 2: every row in constants.csv must have non-empty name, value, and source
    with open(constants_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        hdr = set(reader.fieldnames or [])
        if not {"name", "value", "source"}.issubset(hdr):
            bad.append("constants.csv:missing_required_columns")
        else:
            for row_idx, row in enumerate(reader, start=2):
                nm = (row.get("name") or "").strip()
                val_s = (row.get("value") or "").strip()
                src_s = (row.get("source") or "").strip()
                if not nm:
                    bad.append(f"constants.csv:row{row_idx}:missing_name")
                if not val_s:
                    bad.append(f"constants.csv:row{row_idx}:missing_value")
                if not src_s:
                    bad.append(f"constants.csv:row{row_idx}:missing_source")
                if val_s:
                    parsed = _parse_numeric_token(val_s)
                    if parsed is not None:
                        allowed.add(parsed)

    # Gap 1: scan EVERY .ts, .wgsl, .html, and .py file under engine/ recursively
    ext_to_lang = {".ts": "ts", ".wgsl": "wgsl", ".html": "html", ".py": "py"}
    page_unsourced: list[str] = []
    index_unsourced: list[str] = []
    for p in sorted(engine_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        lang = ext_to_lang.get(p.suffix.lower())
        if lang is None:
            continue
        rel = p.relative_to(engine_dir).as_posix()
        text = p.read_text(encoding="utf-8")
        hits = _find_unsourced_literals(text, rel, allowed, lang=lang)
        if rel == "page.ts":
            page_unsourced.extend(hits)
        elif rel == "index.html":
            index_unsourced.extend(hits)
        else:
            bad.extend(hits)

    return CheckResult(
        test="constants",
        name="engine constants check",
        passed=len(bad) == 0,
        limit="only 0, 1, 2, layout.json(§7.6), constants.csv (exact match, all rows sourced)",
        measured=f"{len(bad)} error(s)" + (f" ({', '.join(bad[:10])})" if bad else ""),
        expected="0 errors",
        details={
            "page_ts_unsourced_numbers": page_unsourced,
            "index_html_unsourced_numbers": index_unsourced,
        },
    )


def spec_to_run_settings(spec: dict[str, Any], *, run_number_override: int | None = None) -> RunSettings:
    st = spec["settings"]
    rn = run_number_override if run_number_override is not None else int(st.get("runNumber", 0))
    return RunSettings(
        seed=int(st["seed"]),
        photons=int(st["photons"]),
        start_energy=float(st["startEnergy"]),
        cutoff=float(st["cutoff"]),
        beam_size=float(st["beamSize"]),
        face=tuple(float(x) for x in st["face"]),
        direction=tuple(float(x) for x in st["direction"]),
        run_number=rn,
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


def check_small_status_fields(entry: Any, *, require_filler: bool) -> list[str]:
    """Point 38 (§9.1): require explicit deviceLost (bool False), scopeErrors (list[str] empty),
    and fillerFound (bool False when filler is used); missing or wrong type is ALWAYS FAIL."""
    if not isinstance(entry, dict):
        return ["missing_entry"]
    errs: list[str] = []
    if "deviceLost" not in entry or not isinstance(entry["deviceLost"], bool):
        errs.append("missing_or_invalid_deviceLost")
    elif entry["deviceLost"]:
        errs.append("device_lost")
    if "scopeErrors" not in entry or not isinstance(entry["scopeErrors"], list) or not all(isinstance(x, str) for x in entry["scopeErrors"]):
        errs.append("missing_or_invalid_scopeErrors")
    elif len(entry["scopeErrors"]) > 0:
        errs.append(f"scope_error: {entry['scopeErrors']}")
    if require_filler:
        if "fillerFound" not in entry or not isinstance(entry["fillerFound"], bool):
            errs.append("missing_or_invalid_fillerFound")
        elif entry["fillerFound"]:
            errs.append("filler_left")
    return errs


def verify_engine_run_meta(
    spec: dict[str, Any],
    data: dict[str, Any] | None,
    expected_shader_sha256: str,
    *,
    sanitize_values: bool = False,
) -> list[str]:
    """Section 9.1 / 7.4 / 7.5 (points 10 & 38): verify strict presence/types of status fields,
    shader hash, requested_run_number, recorder integrity, and every job's dispatch (x, 1, 1) + settings BEFORE dose."""
    sid = spec["id"]
    if not isinstance(data, dict):
        return [f"{sid}: missing_run"]
    errs: list[str] = []

    # Point 38: missing or wrong-typed status fields are ALWAYS FAIL (never treated as "no error")
    for key, err_tag in (("deviceLost", "device_lost"), ("fillerFound", "filler_deadbeef_left")):
        if key not in data or not isinstance(data[key], bool):
            errs.append(f"{sid}: missing_or_invalid_{key}")
        elif data[key]:
            errs.append(f"{sid}: {err_tag}")
    for key, err_tag in (
        ("scopeError", "scope_error"),
        ("uncapturedError", "uncaptured_error"),
        ("recorderError", "recorder_error"),
    ):
        if key not in data:
            errs.append(f"{sid}: missing_{key}")
        elif data[key] is None:
            pass
        elif isinstance(data[key], str) and data[key].strip():
            errs.append(f"{sid}: {err_tag}" if sanitize_values else f"{sid}: {err_tag} ({data[key]})")
        else:
            errs.append(f"{sid}: invalid_{key}")
    if "externalViolation" in data and data["externalViolation"] is not None:
        errs.append(f"{sid}: external_request")

    # Point 7: browser-drawn run number must be reported and valid uint32
    req_rn = data.get("requested_run_number")
    if isinstance(req_rn, bool) or not isinstance(req_rn, int) or not (0 <= req_rn <= 0xFFFFFFFF):
        errs.append(f"{sid}: missing_requested_run_number")
        req_rn_int: int | None = None
    else:
        req_rn_int = req_rn

    # Shader hash check (point 29: direct starts use the same wrapDevice recorder -> shaders list)
    sh_list = data.get("shaders")
    if not isinstance(sh_list, list) or len(sh_list) == 0:
        errs.append(f"{sid}: no_shader")
    elif any(h != expected_shader_sha256 for h in sh_list):
        errs.append(f"{sid}: shader_hash_mismatch" if sanitize_values else f"{sid}: shader hash mismatch ({sh_list} != {expected_shader_sha256})")

    exp_rs = spec_to_run_settings(spec, run_number_override=req_rn_int)

    # Jobs, dispatches (x, 1, 1), and per-job settings check (point 10)
    jobs = data.get("jobs")
    exp_jobs = expected_jobs_for_spec(spec)
    if not isinstance(jobs, list) or len(jobs) == 0:
        errs.append(f"{sid}: no_jobs")
    elif len(jobs) != len(exp_jobs):
        errs.append(f"{sid}: job_count_mismatch" if sanitize_values else f"{sid}: job count {len(jobs)} != {len(exp_jobs)}")
    else:
        for i, (g, (ef, ec, ew)) in enumerate(zip(jobs, exp_jobs)):
            if not isinstance(g, dict):
                errs.append(f"{sid}: invalid_job")
                break
            g_fp = g.get("first_photon")
            g_jp = g.get("job_photons")
            if isinstance(g_fp, bool) or not isinstance(g_fp, int) or g_fp != ef:
                errs.append(f"{sid}: job_order_mismatch" if sanitize_values else f"{sid}: job[{i}] first_photon mismatch got={g_fp} exp={ef}")
                break
            if isinstance(g_jp, bool) or not isinstance(g_jp, int) or g_jp != ec:
                errs.append(f"{sid}: job_photons_mismatch" if sanitize_values else f"{sid}: job[{i}] job_photons mismatch got={g_jp} exp={ec}")
                break
            # Point 10: dispatches list MUST be present, length 1, and match x, y, z and (ew, 1, 1)
            dispatches = g.get("dispatches")
            if not isinstance(dispatches, list) or len(dispatches) != 1 or not isinstance(dispatches[0], dict):
                errs.append(f"{sid}: job_dispatch_count_mismatch" if sanitize_values else f"{sid}: job[{i}] missing or invalid dispatches={dispatches}")
                break
            d0 = dispatches[0]
            dx, dy, dz = d0.get("x"), d0.get("y"), d0.get("z")
            wx, wy, wz = g.get("workgroups"), g.get("workgroups_y"), g.get("workgroups_z")
            if (
                any(isinstance(v, bool) or not isinstance(v, int) for v in (dx, dy, dz, wx, wy, wz))
                or (dx, dy, dz) != (wx, wy, wz)
                or (wx, wy, wz) != (ew, 1, 1)
            ):
                errs.append(
                    f"{sid}: job_workgroups_mismatch"
                    if sanitize_values
                    else f"{sid}: job[{i}] dispatch/workgroups mismatch scalar=({wx},{wy},{wz}) dispatch=({dx},{dy},{dz}) exp=({ew},1,1)"
                )
                break
            job_settings = g.get("settings")
            if not isinstance(job_settings, dict):
                errs.append(f"{sid}: missing_job_settings")
                break
            jsr = check_settings_match_plan(job_settings, exp_rs, check_run_number=(req_rn_int is not None))
            if not jsr.passed:
                if sanitize_values:
                    fields = [part.split(":", 1)[0] for part in jsr.measured.split("; ")]
                    errs.append(f"{sid}: settings_mismatch({','.join(fields)})")
                else:
                    errs.append(f"{sid}: job[{i}] settings mismatch ({jsr.measured})")
                break
            js_fp = job_settings.get("first_photon")
            js_jp = job_settings.get("job_photons")
            if isinstance(js_fp, bool) or not isinstance(js_fp, int) or js_fp != ef:
                errs.append(f"{sid}: settings_mismatch(first_photon)" if sanitize_values else f"{sid}: job[{i}] settings first_photon mismatch ({js_fp}!={ef})")
                break
            if isinstance(js_jp, bool) or not isinstance(js_jp, int) or js_jp != ec:
                errs.append(f"{sid}: settings_mismatch(job_photons)" if sanitize_values else f"{sid}: job[{i}] settings job_photons mismatch ({js_jp}!={ec})")
                break

    # Also verify top-level actual_settings (all required fields incl. gap & unused, point 10)
    actual_settings = data.get("actual_settings")
    if not isinstance(actual_settings, dict):
        errs.append(f"{sid}: missing_actual_settings")
    else:
        sr = check_settings_match_plan(actual_settings, exp_rs, check_run_number=(req_rn_int is not None))
        if not sr.passed:
            if sanitize_values:
                fields = [part.split(":", 1)[0] for part in sr.measured.split("; ")]
                errs.append(f"{sid}: settings_mismatch({','.join(fields)})")
            else:
                errs.append(f"{sid}: settings mismatch ({sr.measured})")
    return errs


def check_settings_match_plan(
    actual: dict[str, Any],
    expected: RunSettings,
    *,
    check_run_number: bool = True,
) -> CheckResult:
    """Section 9.1 / 7.1 (point 10): verify ALL run settings (including gap and unused) before inspecting any dose.

    Integer fields (photons, seed, runNumber, unused) must be present and match exactly;
    float fields (startEnergy, cutoff, beamSize, gap, face, direction) must be present and match as IEEE-754 float32.
    """
    mismatches = []
    int_checks: list[tuple[str, Any, int]] = [
        ("photons", actual.get("photons"), expected.photons),
        ("seed", actual.get("seed"), expected.seed),
        ("unused", actual.get("unused"), 0),
    ]
    if check_run_number:
        int_checks.append(("runNumber", actual.get("runNumber"), expected.run_number))
    for name, a, e in int_checks:
        if name not in actual or isinstance(a, bool) or not isinstance(a, int) or a != e:
            mismatches.append(f"{name}:{a}!={e}")
    exp_gap = expected.gap if expected.gap is not None else compute_gap(expected.face, expected.direction)
    float_checks: list[tuple[str, Any, float]] = [
        ("startEnergy", actual.get("startEnergy"), expected.start_energy),
        ("cutoff", actual.get("cutoff"), expected.cutoff),
        ("beamSize", actual.get("beamSize"), expected.beam_size),
        ("gap", actual.get("gap"), exp_gap),
    ]
    for name, a, e in float_checks:
        fa = _as_float(a)
        if name not in actual or not math.isfinite(fa) or float(np.float32(fa)) != float(np.float32(e)):
            mismatches.append(f"{name}:{a}!={e}")
    for key, exp_vec in (("face", expected.face), ("direction", expected.direction)):
        av = actual.get(key)
        if key not in actual or not isinstance(av, (list, tuple)) or len(av) != 3:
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


def judge_job_time_result(
    jt_spec: dict[str, Any],
    jt_resp: dict[str, Any],
    exp_shader_sha: str,
) -> tuple[bool, list[str], float, CheckResult | None]:
    """Section 7.5 & 9.3 test 14 (points 9, 10, 38): judge job_time run including exact 1-job meta, status fields, counters_text, and 9.2."""
    jt_errs: list[str] = []
    jt_s = float("nan")
    inv_res: CheckResult | None = None
    h_errs = check_harness_response_ok(jt_resp)
    if h_errs:
        jt_errs.extend(h_errs)
        return False, jt_errs, jt_s, None
    jt = jt_resp.get("job_time")
    if not isinstance(jt, dict):
        jt_errs.append(f"job_time run failed: missing job_time object")
        return False, jt_errs, jt_s, None

    raw_jt = jt.get("job_time_s")
    jt_s = float(raw_jt) if isinstance(raw_jt, (int, float)) and not isinstance(raw_jt, bool) else float("nan")
    if not math.isfinite(jt_s):
        jt_errs.append("job_time_s is not finite")
    elif jt_s > 0.5:
        jt_errs.append(f"job_time_s={jt_s:.4f}s > 0.5s limit")

    m_errs = verify_engine_run_meta(jt_spec, jt, exp_shader_sha)
    jt_errs.extend(m_errs)

    res_b64 = jt.get("result_b64")
    rec_b64 = jt.get("record_b64")
    if not isinstance(res_b64, str) or not isinstance(rec_b64, str):
        jt_errs.append("missing result_b64 or record_b64")
        return False, jt_errs, jt_s, None

    filler_raw = jt.get("fillerFound")
    filler_flag = filler_raw if isinstance(filler_raw, bool) else True
    try:
        ro = decode_run_output_b64(res_b64, rec_b64, filler_flag)
    except Exception as exc:
        jt_errs.append(f"decode_error: {type(exc).__name__}")
        return False, jt_errs, jt_s, None

    rf_errs = check_record_finite(ro.record)
    if rf_errs:
        jt_errs.extend(rf_errs)

    ct_errs = check_counters_text_match(jt.get("counters_text"), ro.counters)
    jt_errs.extend(ct_errs)

    req_rn = jt.get("requested_run_number")
    rn_ov = req_rn if (isinstance(req_rn, int) and not isinstance(req_rn, bool)) else -1
    rs = spec_to_run_settings(jt_spec, run_number_override=rn_ov)
    inv_res = check_run_invariants(ro, rs, label="14_job_time")
    if not inv_res.passed:
        jt_errs.append(f"rule_92: {inv_res.measured}")

    return len(jt_errs) == 0, jt_errs, jt_s, inv_res


def check_run_invariants(
    out: RunOutput,
    s: RunSettings,
    *,
    label: str = "14",
    check_run_number: bool = True,
    check_filler: bool = True,
) -> CheckResult:
    """Section 9.2: exact invariants required in every engine run except 15 b)."""
    rs = s.rounded_f32()
    n = rs.photons
    errs: list[str] = []

    if check_filler and not out.filler_ok:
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
    fh_sum = sum(int(x) for x in out.first_hits)
    if fh_sum + out.no_hit != n:
        errs.append(f"first_hits+no_hit {fh_sum}+{out.no_hit} != {n}")

    e_counts = int(counts_vec(np.array([rs.start_energy], dtype=np.float32), np.float32)[0])
    exp_e_sum = n * e_counts
    slices_sum = sum(int(x) for x in out.counters[C_SLICE : C_SLICE + SLICES])
    left_e = int(out.counters[C_LEFT])
    if slices_sum + left_e != exp_e_sum:
        errs.append(f"energy {slices_sum}+{left_e} != {exp_e_sum}")

    # Picture column sums equal each slice (Python whole numbers, no uint64 wrap, point 11)
    bad_cols = [
        k
        for k in range(SLICES)
        if sum(int(out.counters[C_PICTURE + k * BINS + bx]) for bx in range(BINS)) != int(out.counters[C_SLICE + k])
    ]
    if bad_cols:
        errs.append(f"picture slice mismatch at slices {bad_cols[:5]}")

    if out.seed != rs.seed:
        errs.append(f"seed {out.seed} != {rs.seed}")
    if check_run_number and out.run_number != rs.run_number:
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
    if not isinstance(t3, dict) or not isinstance(t3.get("worst"), dict):
        return CheckResult("3", "Math of the card", False, "device_test.ts limits", "missing t3", "pass=true")
    worst = t3["worst"]
    missing = [k for k in TEST3_WORST_LIMITS if k not in worst]
    extra = sorted(k for k in worst if k not in TEST3_WORST_LIMITS)
    parts: list[str] = []
    all_finite = True
    within_limits = True
    for k, lim in TEST3_WORST_LIMITS.items():
        if k not in worst:
            parts.append(f"{k}=MISSING")
            all_finite = False
            within_limits = False
            continue
        fv = _as_float(worst[k])
        if not math.isfinite(fv):
            all_finite = False
            within_limits = False
            parts.append(f"{k}=NaN/Inf")
        else:
            parts.append(f"{k}={fv:.3g}")
            if fv > lim:
                within_limits = False
    if extra:
        parts.append(f"extra={','.join(extra)}")
    passed = (t3.get("pass") is True) and not missing and not extra and all_finite and within_limits
    return CheckResult("3", "Math of the card", passed, "device_test.ts limits (all 8 metrics)", ", ".join(parts), "pass=true")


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
    """Section 9.3 Test 8 record comparison against 64-bit Python (points 17 & 18)."""
    errs = []
    gr = got.record
    rr = ref64.record
    if gr.shape != (RECORD_PHOTONS, RECORD_WORDS):
        return CheckResult(label, "Photon by photon", False, "shape (1000,16)", f"shape={gr.shape}", "(1000, 16)")

    # Gap 20 (section 9.3 Test 8): word 0 of the record is the photon number 0..999, exact
    exp_w0 = np.arange(RECORD_PHOTONS, dtype=np.uint32)
    w0_bad = int(np.sum(gr[:, 0] != exp_w0))
    if w0_bad > 0:
        errs.append(f"word0_bad={w0_bad}")

    # Point 17: BEFORE any photon is left out, check ALL float fields finite and words 10..13 == 0 when word 9 != 1
    float_cols = (1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13)
    all_floats = gr[:, float_cols].view(np.float32)
    if not np.all(np.isfinite(all_floats)):
        bad_rows = int(np.sum(~np.all(np.isfinite(all_floats), axis=1)))
        errs.append(f"non_finite_record_floats(rows={bad_rows})")
    no_scat = gr[:, 9] != 1
    if np.any(no_scat):
        nonzero_no_scat = int(np.sum(np.any(gr[no_scat, 10:14] != 0, axis=1)))
        if nonzero_no_scat > 0:
            errs.append(f"no_scatter_words_10_13_nonzero(rows={nonzero_no_scat})")

    # Counter checks (exact Python whole numbers)
    sum_w14 = sum(int(x) for x in gr[:, 14])
    if sum_w14 != got.compton + got.photoelectric:
        errs.append(f"sum(w14)={sum_w14} != compton+pe={got.compton + got.photoelectric}")
    w15_left = int(np.sum(gr[:, 15] == 30))
    if w15_left != got.left:
        errs.append(f"count(w15==30)={w15_left} != left={got.left}")

    # Point 18: use full 64-bit expectations from ref_dbg (never rounded to float32 first)
    g_start = gr[:, 1:4].view(np.float32).astype(np.float64)
    r_start = ref_dbg["start"]
    max_start = float(np.max(np.abs(g_start - r_start)))
    if not math.isfinite(max_start) or max_start > 0.00001:
        errs.append(f"start={max_start:.6g}>0.00001")

    g_path = gr[:, 4].view(np.float32).astype(np.float64)
    r_path = ref_dbg["path1"]
    path_tol = 0.0001 * np.abs(r_path) + 0.00001
    path_ratio = float(np.max(np.abs(g_path - r_path) / path_tol))
    if not math.isfinite(path_ratio) or path_ratio > 1.0:
        errs.append(f"path_ratio={path_ratio:.4f}>1")

    g_place = gr[:, 5:8].view(np.float32).astype(np.float64)
    r_place = ref_dbg["place1"]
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
    r_cos = ref_dbg["cos1"][chk_cos]
    max_cos = float(np.max(np.abs(g_cos - r_cos))) if g_cos.size else 0.0
    if not math.isfinite(max_cos) or max_cos > 0.00001:
        errs.append(f"cos={max_cos:.6g}>0.00001")

    g_dir = gr[chk_cos, 11:14].view(np.float32).astype(np.float64)
    r_dir = ref_dbg["dir1"][chk_cos]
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


def test9_counters_status(r9_passed: bool, inv9_passed: bool) -> str:
    """Gap 6 (§9.2, §7.5): test9_counters is only PASS if BOTH test 9 and its 9.2 check (14_9) passed."""
    return "PASS" if (r9_passed and inv9_passed) else "FAIL"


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


@functools.lru_cache(maxsize=16)
def kn_cdf_edges(energy: float, n_bins: int = 50) -> np.ndarray:
    """50 equiprobable cosine bin edges for Klein-Nishina from exact 64-bit quadrature (point 19)."""
    k = float(energy) / 510.99891

    def pdf(c: float) -> float:
        q = 1.0 / (1.0 + k * (1.0 - c))
        return q * q * (q + 1.0 / q - 1.0 + c * c)

    tot, _ = integrate.quad(pdf, -1.0, 1.0, epsabs=1e-14, epsrel=1e-13)
    edges = np.empty(n_bins + 1, dtype=np.float64)
    edges[0] = -1.0
    edges[n_bins] = 1.0
    prev_c = -1.0
    for b in range(1, n_bins):
        bin_target = tot / n_bins
        cb = float(
            optimize.brentq(
                lambda x: integrate.quad(pdf, prev_c, x, epsabs=1e-14, epsrel=1e-13)[0] - bin_target,
                prev_c,
                1.0,
                xtol=1e-15,
                rtol=1e-14,
            )
        )
        edges[b] = cb
        prev_c = cb
    return edges


def check_test10_summary(energy_stats: list[dict[str, Any]]) -> CheckResult:
    if not isinstance(energy_stats, list) or len(energy_stats) != len(TEST10_REQUIRED_ENERGIES):
        got_n = len(energy_stats) if isinstance(energy_stats, list) else type(energy_stats).__name__
        return CheckResult(
            "10", "Scatter angle", False,
            f"energies 511/200/60/20 once each; chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0",
            f"expected 4 energies, got {got_n}", "4 energies",
        )
    worst_chi2 = 0.0
    worst_e_rel = 0.0
    bad_ok = 0
    seen_energies: list[float] = []
    for item in energy_stats:
        if not isinstance(item, dict):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "invalid energyStats item", "finite")
        e_val = _as_float(item.get("E"))
        chi2 = _as_float(item.get("chi2"))
        erel = _as_float(item.get("maxERel"))
        bok = _as_int_strict(item.get("badOk"))
        if bok is None or bok < 0 or not (math.isfinite(e_val) and math.isfinite(chi2) and math.isfinite(erel)):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "NaN/Inf or invalid badOk", "finite, badOk>=0")
        seen_energies.append(e_val)
        worst_chi2 = max(worst_chi2, chi2)
        worst_e_rel = max(worst_e_rel, erel)
        bad_ok += bok
    if sorted(seen_energies) != sorted(TEST10_REQUIRED_ENERGIES):
        return CheckResult(
            "10", "Scatter angle", False,
            f"energies 511/200/60/20 once each; chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0",
            f"energies mismatch: got {seen_energies}", "511, 200, 60, 20 once each",
        )
    passed = bad_ok == 0 and worst_chi2 < TEST10_CHI2_LIMIT and worst_e_rel <= TEST10_ENERGY_REL_LIMIT
    return CheckResult(
        test="10",
        name="Scatter angle",
        passed=passed,
        limit=f"energies 511/200/60/20 once each; chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0",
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
        if not (np.all(np.isfinite(cf)) and np.all(np.isfinite(ef))):
            return CheckResult("10", "Scatter angle", False, f"chi2<{TEST10_CHI2_LIMIT}; e_rel<={TEST10_ENERGY_REL_LIMIT*100:.4f}%; bad_ok=0", "NaN/Inf", "finite")
        with np.errstate(divide="ignore", invalid="ignore"):
            e_exp = E / (1.0 + (E / ELECTRON_MASS_KEV) * (1.0 - cf))
        bad_dom = (cf < -1.0) | (cf > 1.0) | (~np.isfinite(e_exp)) | (e_exp <= 0.0)
        bad_ok = int(np.sum((~okf) | bad_dom))
        valid = ~bad_dom
        if np.any(valid):
            edges = kn_cdf_edges(float(E), 50)
            hist, _ = np.histogram(cf[valid], bins=edges)
            exp = cf.size / 50.0
            chi2 = float(np.sum((hist - exp) ** 2 / exp))
            rel = float(np.max(np.abs(ef[valid] - e_exp[valid]) / e_exp[valid]))
        else:
            chi2 = float("nan")
            rel = float("nan")
        energy_stats.append({"E": E, "chi2": chi2, "maxERel": rel, "badOk": bad_ok})
    return check_test10_summary(energy_stats)


_MISSING = object()


def check_test11a_summary(
    worst_dot: Any,
    worst_comp: Any,
    worst_chi2: Any,
    *,
    near_nz_chi2: Any = _MISSING,
    allow_no_near_nz: bool = False,
) -> CheckResult:
    limit_str = f"dot<={TEST11_DOT_LIMIT}; comp<={TEST11_COMP_LIMIT}; chi2<{TEST11_PHI_CHI2_LIMIT}"
    wd = _as_float(worst_dot)
    wc = _as_float(worst_comp)
    wchi = _as_float(worst_chi2)
    details: dict[str, Any] = {}
    nz_txt = ""
    if near_nz_chi2 is _MISSING:
        if not allow_no_near_nz:
            return CheckResult("11a", "Direction (small)", False, limit_str, "missing nearNzChi2", "finite")
    elif near_nz_chi2 is None:
        if not allow_no_near_nz:
            return CheckResult("11a", "Direction (small)", False, limit_str, "null/missing nearNzChi2", "finite")
    else:
        nz = _as_float(near_nz_chi2)
        if not math.isfinite(nz):
            return CheckResult("11a", "Direction (small)", False, limit_str, "NaN/Inf/invalid (nearNzChi2)", "finite")
        details["near_nz_chi2"] = nz
        wchi = max(wchi, nz)
        nz_txt = f", near_nz_chi2={nz:.2f}"
    if not (math.isfinite(wd) and math.isfinite(wc) and math.isfinite(wchi)):
        return CheckResult("11a", "Direction (small)", False, limit_str, "NaN/Inf", "finite")
    ok = wd <= TEST11_DOT_LIMIT and wc <= TEST11_COMP_LIMIT and wchi < TEST11_PHI_CHI2_LIMIT
    return CheckResult(
        test="11a",
        name="Direction (small)",
        passed=ok,
        limit=limit_str,
        measured=f"dot={wd:.6f}, comp={wc:.6f}, chi2={wchi:.2f}{nz_txt}",
        expected="all within limits",
        details=details if details else None,
    )


def check_test11a_harness(t11: Any) -> CheckResult:
    """Validate a harness Test 11a answer dict, requiring a valid numeric nearNzChi2."""
    if not isinstance(t11, dict):
        return check_test11a_summary(float("nan"), float("nan"), float("nan"), near_nz_chi2=_MISSING)
    nz = t11["nearNzChi2"] if "nearNzChi2" in t11 else _MISSING
    return check_test11a_summary(t11.get("worstDot"), t11.get("worstComp"), t11.get("worstChi2"), near_nz_chi2=nz)


def check_test11a_turn(
    d_list: list[Any],
    cos_list: list[np.ndarray],
    phi_list: list[np.ndarray],
    got_list: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
    *,
    allow_no_near_nz: bool = False,
) -> CheckResult:
    worst_dot = 0.0
    worst_comp = 0.0
    worst_chi2 = 0.0
    near_nz_chi2: float | None = None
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
        # Reconstruct azimuth angle around old direction using Duff basis (point 20: exclude only exact +-1; point 41: also near -z batch)
        mid = np.abs(c64) < 1.0
        if np.sum(mid) >= 10000:
            if is_const:
                dx0, dy0, dz0 = float(dxa[0]), float(dya[0]), float(dza[0])
                g0 = 1.0 if dz0 >= 0.0 else -1.0
                a0 = -1.0 / (g0 + dz0)
                b0 = dx0 * dy0 * a0
                t1x = 1.0 + g0 * dx0 * dx0 * a0
                t1y = g0 * b0
                t1z = -g0 * dx0
                t2x = b0
                t2y = g0 + dy0 * dy0 * a0
                t2z = -dy0
            else:
                dxm, dym, dzm = dxa[mid], dya[mid], dza[mid]
                gm = np.where(dzm >= 0.0, 1.0, -1.0)
                am = -1.0 / (gm + dzm)
                bm = dxm * dym * am
                t1x = 1.0 + gm * dxm * dxm * am
                t1y = gm * bm
                t1z = -gm * dxm
                t2x = bm
                t2y = gm + dym * dym * am
                t2z = -dym
            p1 = gxf[mid] * t1x + gyf[mid] * t1y + gzf[mid] * t1z
            p2 = gxf[mid] * t2x + gyf[mid] * t2y + gzf[mid] * t2z
            ang = np.arctan2(p2, p1)
            hist, _ = np.histogram(ang, bins=36, range=[-math.pi, math.pi])
            exp = ang.size / 36.0
            chi2 = float(np.sum((hist - exp) ** 2 / exp))
            worst_chi2 = max(worst_chi2, chi2)
            if not is_const:
                near_nz_chi2 = chi2
    return check_test11a_summary(
        worst_dot,
        worst_comp,
        worst_chi2,
        near_nz_chi2=near_nz_chi2,
        allow_no_near_nz=allow_no_near_nz,
    )


def check_test11b_engine(out: RunOutput, direction: tuple[float, float, float]) -> CheckResult:
    dx, dy, dz = (float(np.float32(v)) for v in direction)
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


def check_test15b_engine(
    out_e5: RunOutput,
    out_t5: RunOutput,
    out_d12: RunOutput,
    ref_d12: RunOutput,
    *,
    start_energy_d12: float = ELECTRON_MASS_KEV,
) -> CheckResult:
    """Section 9.3 Test 15 b) (Gaps 14 & 21): full exact checks using Python integers and 64-bit reference for run 3."""
    errs = []

    def _nonzero_words_2224_2259(o: RunOutput) -> list[str]:
        bad: list[str] = []
        fh_sum = sum(int(x) for x in o.first_hits)
        if fh_sum != 0:
            bad.append(f"first_hits_sum={fh_sum}")
        for nm, val in (
            ("no_hit", o.no_hit),
            ("finished", o.finished),
            ("compton", o.compton),
            ("photoelectric", o.photoelectric),
            ("cutoff", o.cutoff),
            ("left", o.left),
        ):
            if int(val) != 0:
                bad.append(f"{nm}={val}")
        return bad

    def _other_errors_nonzero(o: RunOutput, allowed_idx: int) -> dict[int, int]:
        return {2260 + w: int(o.errors[w]) for w in range(9) if w != allowed_idx and int(o.errors[w]) != 0}

    # Run 1: E = 5 keV -> word 2260 = 1000, other 8 error words = 0, all 1112 counters = 0, words 2224..2259 = 0
    c_e5_nz = sum(1 for x in out_e5.counters if int(x) != 0)
    oe_e5 = _other_errors_nonzero(out_e5, 0)
    w_e5 = _nonzero_words_2224_2259(out_e5)
    if int(out_e5.errors[0]) != 1000 or oe_e5 or c_e5_nz != 0 or w_e5:
        parts = [f"w2260={int(out_e5.errors[0])}"]
        if oe_e5:
            parts.append(f"other_errs={oe_e5}")
        if c_e5_nz:
            parts.append(f"nonzero_counters={c_e5_nz}")
        parts.extend(w_e5)
        errs.append("E=5: " + ", ".join(parts))

    # Run 2: table = 5 -> word 2261 = 1000, other 8 error words = 0, all 1112 counters = 0, words 2224..2259 = 0
    c_t5_nz = sum(1 for x in out_t5.counters if int(x) != 0)
    oe_t5 = _other_errors_nonzero(out_t5, 1)
    w_t5 = _nonzero_words_2224_2259(out_t5)
    if int(out_t5.errors[1]) != 1000 or oe_t5 or c_t5_nz != 0 or w_t5:
        parts = [f"w2261={int(out_t5.errors[1])}"]
        if oe_t5:
            parts.append(f"other_errs={oe_t5}")
        if c_t5_nz:
            parts.append(f"nonzero_counters={c_t5_nz}")
        parts.extend(w_t5)
        errs.append("T=5: " + ", ".join(parts))

    # Run 3: direction (0, 0, 1.2) -> word 2266 in [700, 950], other 8 error words = 0,
    # finished + word 2266 = 1000, slices + left = finished * counts(start_energy),
    # record words 14/15 differ from 64-bit Python for at most 20 of 1,000 photons.
    w2266 = int(out_d12.errors[6])
    oe_d12 = _other_errors_nonzero(out_d12, 6)
    e_counts = int(counts_vec(np.array([np.float32(start_energy_d12)], dtype=np.float32), np.float32)[0])
    tot_energy = sum(int(x) for x in out_d12.counters[C_SLICE : C_SLICE + SLICES]) + int(out_d12.counters[C_LEFT])
    exp_energy = int(out_d12.finished) * e_counts
    life_diff = int(np.sum((out_d12.record[:, 14] != ref_d12.record[:, 14]) | (out_d12.record[:, 15] != ref_d12.record[:, 15])))
    d12_parts: list[str] = []
    if not (700 <= w2266 <= 950):
        d12_parts.append(f"w2266={w2266}")
    if out_d12.finished + w2266 != 1000:
        d12_parts.append(f"fin+w2266={out_d12.finished + w2266}")
    if oe_d12:
        d12_parts.append(f"other_errs={oe_d12}")
    if tot_energy != exp_energy:
        d12_parts.append(f"energy_diff={tot_energy - exp_energy}")
    if life_diff > 20:
        d12_parts.append(f"life_diff={life_diff}>20")
    if d12_parts:
        errs.append("dir=1.2: " + ", ".join(d12_parts))

    return CheckResult(
        test="15b",
        name="Error counters (engine)",
        passed=len(errs) == 0,
        limit="E=5/T=5: w=1000, other errs/counters/2224..2259=0; dir=1.2: w2266 in 700..950, other errs=0, fin+w=1000, energy exact, life_diff<=20",
        measured=f"w2266={w2266}, fin={out_d12.finished}, life_diff={life_diff}" if not errs else "; ".join(errs),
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
    if not np.any(hit_m):
        errs.append("no first hits in record")
    else:
        hx = out.record[hit_m, 5].view(np.float32)
        hy = out.record[hit_m, 6].view(np.float32)
        # Note: scattered first hits can spread outside the beam; check range per 9.3 16a literally
        if not (np.all(np.isfinite(hx)) and np.all(np.isfinite(hy))):
            errs.append("first hit contains NaN or Inf")
        elif np.any((hx < -3.0) | (hx > 7.0)) or np.any((hy < -6.0) | (hy > 4.0)):
            errs.append(f"first hit out of range x=[{hx.min():.2f},{hx.max():.2f}] y=[{hy.min():.2f},{hy.max():.2f}]")
        if np.all(np.isfinite(hx)) and np.all(np.isfinite(hy)) and not (float(np.max(hx)) > 5.0 and float(np.min(hy)) < -5.0):
            errs.append(f"first hit missing tails max_x={hx.max():.2f} min_y={hy.min():.2f}")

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
    if out.no_hit > TEST16_NO_HIT_LIMIT:
        errs.append(f"no_hit={out.no_hit}>{TEST16_NO_HIT_LIMIT}")
    fh_sum = sum(int(x) for x in out.first_hits)
    if out.photoelectric + out.cutoff != fh_sum:
        errs.append("pe+cutoff != sum(first_hits)")
    if out.left != out.no_hit:
        errs.append(f"left={out.left} != no_hit={out.no_hit}")
    if any(int(out.counters[C_SLICE + k]) != int(out.first_hits[k]) * 125_829_120 for k in range(SLICES)):
        errs.append("slice != first_hits * 125829120")
    for p_idx, s_idx in enumerate((5, 15, 25)):
        sl_v = int(out.counters[C_SLICE + s_idx])
        px = out.counters[C_PROFILE + BINS * (2 * p_idx) : C_PROFILE + BINS * (2 * p_idx + 1)]
        py = out.counters[C_PROFILE + BINS * (2 * p_idx + 1) : C_PROFILE + BINS * (2 * p_idx + 2)]
        if sum(int(x) for x in px) != sl_v or sum(int(x) for x in py) != sl_v:
            errs.append(f"profile sum mismatch at slice {s_idx}")
        px_bad = sum(1 for bi, x in enumerate(px) if bi != 16 and int(x) != 0)
        py_bad = sum(1 for bi, x in enumerate(py) if bi != 13 and int(x) != 0)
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
        limit=f"exact sums, x bin 16, y bin 13, no_hit<={TEST16_NO_HIT_LIMIT}",
        measured=f"no_hit={out.no_hit}" if not errs else "; ".join(errs),
        expected="all exact",
        details={"no_hit": int(out.no_hit), "no_hit_limit": TEST16_NO_HIT_LIMIT},
    )


def check_test16c_point(out: RunOutput) -> CheckResult:
    errs = []
    if out.no_hit > TEST16_NO_HIT_LIMIT:
        errs.append(f"no_hit={out.no_hit}>{TEST16_NO_HIT_LIMIT}")
    # [Sabian] point 21: also check 16 b) endings, left, and slice == first_hits * 125,829,120
    fh_sum = sum(int(x) for x in out.first_hits)
    if out.photoelectric + out.cutoff != fh_sum:
        errs.append("pe+cutoff != sum(first_hits)")
    if out.left != out.no_hit:
        errs.append(f"left={out.left} != no_hit={out.no_hit}")
    if any(int(out.counters[C_SLICE + k]) != int(out.first_hits[k]) * 125_829_120 for k in range(SLICES)):
        errs.append("slice != first_hits * 125829120")
    if sum(int(x) for x in out.counters[C_PROFILE : C_PICTURE]) != 0:
        errs.append("side profiles not all 0")
    pic = out.counters[C_PICTURE : C_PICTURE + SLICES * BINS].reshape(SLICES, BINS)
    pic_bad = int(np.count_nonzero(np.delete(pic, 17, axis=1)))
    if pic_bad != 0 or not np.array_equal(pic[:, 17], out.counters[C_SLICE : C_SLICE + SLICES]):
        errs.append("picture not all in x bin 17")
    return CheckResult(
        test="16c",
        name="Axes (30 keV point 2.1, -2.1)",
        passed=len(errs) == 0,
        limit=f"exact sums; profiles=0; picture in x bin 17; no_hit<={TEST16_NO_HIT_LIMIT}",
        measured=f"no_hit={out.no_hit}" if not errs else "; ".join(errs),
        expected="all exact",
        details={"no_hit": int(out.no_hit), "no_hit_limit": TEST16_NO_HIT_LIMIT},
    )


def check_test16d_vs_f64(out: RunOutput, ref64: RunOutput) -> CheckResult:
    def l1_rel(a: np.ndarray, b: np.ndarray) -> float:
        af = a.astype(np.float64)
        bf = b.astype(np.float64)
        return float(np.sum(np.abs(af - bf)) / np.sum(bf))

    sl = l1_rel(out.counters[C_SLICE : C_SLICE + SLICES], ref64.counters[C_SLICE : C_SLICE + SLICES])
    pr = l1_rel(out.counters[C_PROFILE : C_PICTURE], ref64.counters[C_PROFILE : C_PICTURE])
    pi = l1_rel(out.counters[C_PICTURE : C_LEFT], ref64.counters[C_PICTURE : C_LEFT])
    # Gap 22 (section 9.3 Test 16 d): any side-profile counter that is 0 while Python's isn't is a FAIL
    prof_g = out.counters[C_PROFILE : C_PICTURE]
    prof_r = ref64.counters[C_PROFILE : C_PICTURE]
    zero_prof_bad = int(np.sum((prof_g == 0) & (prof_r != 0)))
    ok = (
        math.isfinite(sl) and sl <= TEST16D_SLICE_L1_LIMIT
        and math.isfinite(pr) and pr <= TEST16D_PROFILE_L1_LIMIT
        and math.isfinite(pi) and pi <= TEST16D_PICTURE_L1_LIMIT
        and zero_prof_bad == 0
    )
    return CheckResult(
        test="16d",
        name="Axes (vs 64-bit Python)",
        passed=ok,
        limit="slices<=0.1%; profiles<=0.5%; picture<=0.5%; zero_prof_bad==0",
        measured=f"slices={sl*100:.4f}%, profiles={pr*100:.4f}%, picture={pi*100:.4f}%, zero_prof_bad={zero_prof_bad}",
        expected="<=0.1%, <=0.5%, <=0.5%, zero_prof_bad=0",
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


# ---------------------------------------------------------------------------
# Point 16 & E5: Canonical stub wrong-version specifications & strict judges
# ---------------------------------------------------------------------------

STUB_T2_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "unit returns non-finite (NaN)": {"non_finite": ("u0", "umax"), "finite": (), "shader_differs": True},
}

STUB_T3_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "log relative error 0.00001": {"failed_metrics": ("log_unit_abs_mid", "log_unit_ulp_out", "log_energy_ulp"), "nan_metrics": ()},
    "sine wrong by 0.001": {"failed_metrics": ("sin_abs",), "nan_metrics": ()},
    "log [0.5,2] abs error 0.00001": {"failed_metrics": ("log_unit_abs_mid",), "nan_metrics": ()},
    "log unit outside [0.5,2] error": {"failed_metrics": ("log_unit_ulp_out",), "nan_metrics": ()},
    "log energies [10,512] error": {"failed_metrics": ("log_energy_ulp",), "nan_metrics": ()},
    "exp error": {"failed_metrics": ("exp_ulp_ratio",), "nan_metrics": ()},
    "cosine wrong by 0.001": {"failed_metrics": ("cos_abs",), "nan_metrics": ()},
    "division error": {"failed_metrics": ("div_ulp",), "nan_metrics": ()},
    "inverseSqrt error": {"failed_metrics": ("invsqrt_ulp",), "nan_metrics": ()},
    "log returns non-finite (NaN)": {"failed_metrics": (), "nan_metrics": ("log_unit_abs_mid", "log_unit_ulp_out", "log_energy_ulp")},
    "log at unit 3085996 gives -(1 + 2^-22)": {"failed_metrics": ("log_unit_ulp_out",), "nan_metrics": ()},
}

STUB_T6_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "end of job not checked": {"expect_size": TEST6_COUNT_N, "expect_bad_gt0": True, "shader_differs": True},
    "photon number off by 1": {"expect_size": TEST6_COUNT_N, "expect_bad_gt0": True, "shader_differs": True},
    "size mismatch (4194303)": {"expect_size": TEST6_COUNT_N - 1, "expect_bad_gt0": False, "shader_differs": False},
}

STUB_T7_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "beam 10.2 cm wide": {"expect_outside_gt0": True, "expect_chi2_fail": None, "shader_differs": False},
    "x and y from same word": {"expect_outside_gt0": False, "expect_chi2_fail": True, "shader_differs": True},
    "beam 10.01 cm wide (bounds only)": {"expect_outside_gt0": True, "expect_chi2_fail": False, "shader_differs": False},
}

STUB_T10_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "u1 and u2 from same word": {"expect_chi2_fail": True, "expect_erel_fail": False, "expect_badok_gt0": False, "shader_differs": True},
    "gives up after 8 tries": {"expect_chi2_fail": None, "expect_erel_fail": False, "expect_badok_gt0": True, "shader_differs": True},
    "new energy off 0.001%": {"expect_chi2_fail": False, "expect_erel_fail": True, "expect_badok_gt0": False, "shader_differs": True},
    "1 of 16M returns ok=false": {"expect_chi2_fail": False, "expect_erel_fail": False, "expect_badok_gt0": True, "shader_differs": True},
    "1 of 16M returns cos=3, E=511, ok=true": {"expect_chi2_fail": False, "expect_erel_fail": False, "expect_badok_gt0": True, "shader_differs": True},
}

STUB_T11A_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "turns as if always along z": {"dot_fail": True, "comp_fail": True, "chi2_fail": None, "nan_fields": (), "shader_differs": True},
    "g is always 1": {"dot_fail": None, "comp_fail": True, "chi2_fail": None, "nan_fields": (), "shader_differs": True},
    "old dot new off 0.0008 (dot only)": {"dot_fail": True, "comp_fail": False, "chi2_fail": False, "nan_fields": (), "shader_differs": True},
    "phi shifted 0.01 rad (comp only)": {"dot_fail": False, "comp_fail": True, "chi2_fail": False, "nan_fields": (), "shader_differs": True},
    "phi + 0.0009*cos(18*phi)/s (chi2 only)": {"dot_fail": False, "comp_fail": False, "chi2_fail": True, "nan_fields": (), "shader_differs": True},
    "turn returns non-finite (NaN)": {"dot_fail": None, "comp_fail": None, "chi2_fail": None, "nan_fields": ("worstDot", "worstComp", "nearNzChi2"), "shader_differs": True},
}

STUB_HARNESS_MUTANT_SPECS: dict[str, dict[str, Any]] = {
    "harness submit with out-of-bounds copy caught by error scopes": {
        "kind": "harness_scope",
        "device_lost": False,
        "scope_prefix": "stub_bad_submit[validation]:",
        "expect_shaders": "empty",
    },
    "device_test submit with validation error caught by scopes": {
        "kind": "device_test_error",
        "device_lost": False,
        "scope_prefix": "validation:",
        "expect_shaders": "non_empty_committed",
    },
    "device_test device lost during mapAsync caught": {
        "kind": "device_test_error",
        "device_lost": True,
        "scope_prefix": None,
        "expect_shaders": "non_empty_committed",
    },
    "device_test buffer creation error caught by scopes": {
        "kind": "device_test_error",
        "device_lost": False,
        "scope_prefix": "validation:",
        "expect_shaders": "non_empty_committed",
    },
}

_T17_OFFSET_REC_ERR = (
    "uniform_buffer_size_not_64(size=80); "
    + "; ".join(
        [
            "partial_or_offset_uniform_write(offset=16, size=64); "
            "uniform_binding_offset_or_size_invalid; "
            "dispatch_bound_settings_buffer_mismatch_or_unwritten"
        ]
        * 5
    )
)
_T17_COPY_REC_ERR = "; ".join(
    ["copyBufferToBuffer_into_uniform_buffer; dispatch_bound_settings_buffer_mismatch_or_unwritten"] * 5
)
_T17_INDIRECT_REC_ERR = "; ".join(["dispatchWorkgroupsIndirect_forbidden"] * 5)


def _t17_no_settings_wrong(rec_err: str) -> tuple[tuple[tuple[str | int, ...], Any, Any], ...]:
    items: list[tuple[tuple[str | int, ...], Any, Any]] = [
        (("recorderError",), rec_err, None),
        (("actual_settings",), None, ("restore_settings", 0, 200_000)),
    ]
    for i in range(5):
        items.append((("jobs", i, "first_photon"), -1, i * 200_000))
        items.append((("jobs", i, "job_photons"), -1, 200_000))
        items.append((("jobs", i, "settings"), None, ("restore_settings", i * 200_000, 200_000)))
    return tuple(items)


STUB_T17_CASE_SPECS: dict[str, dict[str, Any]] = {
    "RIGHT stub forward": {"expect_pass": True, "reverse": False, "wrong": ()},
    "RIGHT stub reverse": {"expect_pass": True, "reverse": True, "wrong": ()},
    "ignore photonsPerJob": {
        "expect_pass": False, "reverse": False,
        "actual_photons_per_job": 1_000_000, "wrong": (),
    },
    "ignore reverseJobs": {
        "expect_pass": False, "reverse": True,
        "actual_reverse": False, "wrong": (),
    },
    "wrong workgroups count": {
        "expect_pass": False, "reverse": False,
        "wrong": tuple(
            pair
            for i in range(5)
            for pair in (
                (("jobs", i, "workgroups"), 3124, 3125),
                (("jobs", i, "dispatches"), [{"x": 3124, "y": 1, "z": 1}], [{"x": 3125, "y": 1, "z": 1}]),
            )
        ),
    },
    "wrong workgroups y dimension": {
        "expect_pass": False, "reverse": False,
        "wrong": (
            (("jobs", 1, "workgroups_y"), 2, 1),
            (("jobs", 1, "dispatches"), [{"x": 3125, "y": 2, "z": 1}], [{"x": 3125, "y": 1, "z": 1}]),
        ),
    },
    "wrong photons per job count": {
        "expect_pass": False, "reverse": False,
        "wrong": (
            *(
                pair
                for i in range(5)
                for pair in (
                    (("jobs", i, "job_photons"), 199_999, 200_000),
                    (("jobs", i, "settings", "job_photons"), 199_999, 200_000),
                )
            ),
            (("actual_settings", "job_photons"), 199_999, 200_000),
        ),
    },
    "wrong settings in later job": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("jobs", 1, "settings", "beamSize"), 12, 10),),
    },
    "partial 4-byte uniform write changes beam width": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("recorderError",), "partial_or_offset_uniform_write(offset=24, size=4)", None),),
    },
    "non-zero offset uniform write": {
        "expect_pass": False, "reverse": False,
        "wrong": _t17_no_settings_wrong(_T17_OFFSET_REC_ERR),
    },
    "copyBufferToBuffer into uniform buffer": {
        "expect_pass": False, "reverse": False,
        "wrong": _t17_no_settings_wrong(_T17_COPY_REC_ERR),
    },
    "copyTextureToBuffer into uniform buffer": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("recorderError",), "copyTextureToBuffer_into_uniform_buffer", None),),
    },
    "clearBuffer on uniform buffer": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("recorderError",), "clearBuffer_on_uniform_buffer", None),),
    },
    "second uniform buffer created": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("recorderError",), "second_uniform_settings_buffer_created", None),),
    },
    "mappedAtCreation uniform buffer": {
        "expect_pass": False, "reverse": False,
        "wrong": ((("recorderError",), "uniform_buffer_mappedAtCreation", None),),
    },
    "dispatchWorkgroupsIndirect used": {
        "expect_pass": False, "reverse": False,
        "wrong": (
            (("recorderError",), _T17_INDIRECT_REC_ERR, None),
            *(
                pair
                for i in range(5)
                for pair in (
                    (("jobs", i, "workgroups"), -1, 3125),
                    (("jobs", i, "workgroups_y"), -1, 1),
                    (("jobs", i, "workgroups_z"), -1, 1),
                    (("jobs", i, "dispatches"), [{"x": -1, "y": -1, "z": -1}], [{"x": 3125, "y": 1, "z": 1}]),
                )
            ),
        ),
    },
    "dispatches encoded but submit([]) called": {
        "expect_pass": False, "reverse": False,
        "wrong": tuple(
            pair
            for i in range(5)
            for pair in (
                (("jobs", i, "workgroups"), -1, 3125),
                (("jobs", i, "workgroups_y"), -1, 1),
                (("jobs", i, "workgroups_z"), -1, 1),
                (("jobs", i, "dispatches"), [], [{"x": 3125, "y": 1, "z": 1}]),
            )
        ),
    },
}

STUB_T22_RIGHT_CASES: tuple[str, ...] = (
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
    "cutoff_nan",
    "cutoff_inf",
    "beam_size_nan",
    "dir_nan",
    "seed_1_5",
    "photons_per_job_1000_5",
    "face_15_0_40",
    "device_destroyed",
    "scope_validation_setup",
    "scope_oom_setup",
    "scope_internal_setup",
    "scope_validation_after_submit",
    "scope_oom_after_submit",
    "scope_internal_after_submit",
    "filler_deadbeef_detected",
)

STUB_T22_MUTANT_SPECS: dict[str, tuple[str, ...]] = {
    "missing energy refusal": ("energy_9", "energy_513"),
    "missing energy_9 refusal": ("energy_9",),
    "missing energy_513 refusal": ("energy_513",),
    "missing cutoff_9 refusal": ("cutoff_9",),
    "missing photons_999 refusal": ("photons_999",),
    "missing photons_400000001 refusal": ("photons_400000001",),
    "missing photonsPerJob_0 refusal": ("photonsPerJob_0",),
    "missing bad_table_byte refusal": ("bad_table_byte",),
    "missing face_inside_box refusal": ("face_inside_box",),
    "missing dir_out_of_box refusal": ("dir_out_of_box",),
    "missing beam1_on_side_face refusal": ("beam1_on_side_face",),
    "missing beam_neg1 refusal": ("beam_neg1",),
    "missing beam10_face_14_0_0 refusal": ("beam10_face_14_0_0",),
    "square checked only on + side": ("beam10_face_n14_0_0", "beam10_face_0_n14_0"),
    "missing beam10_face_n14_0_0 refusal": ("beam10_face_n14_0_0",),
    "square checked only along x": ("beam10_face_0_14_0", "beam10_face_0_n14_0"),
    "missing beam10_face_0_14_0 refusal": ("beam10_face_0_14_0",),
    "missing beam10_face_0_n14_0 refusal": ("beam10_face_0_n14_0",),
    "missing grazing_dir refusal": ("grazing_dir",),
    "missing dir_len_1001 refusal": ("dir_len_1001",),
    "missing dir_len_100005 refusal": ("dir_len_100005",),
    "missing workgroups_65536 refusal": ("workgroups_65536",),
    "missing face_15_dir_001 refusal": ("face_15_dir_001",),
    "missing NaN refusal": ("start_energy_nan", "cutoff_nan", "beam_size_nan", "dir_nan"),
    "missing start_energy_nan refusal": ("start_energy_nan",),
    "missing photons_1000_5 refusal": ("photons_1000_5",),
    "missing cutoff_nan refusal": ("cutoff_nan",),
    "missing cutoff_inf refusal": ("cutoff_inf",),
    "missing beam_size_nan refusal": ("beam_size_nan",),
    "missing dir_nan refusal": ("dir_nan",),
    "missing seed_1_5 refusal": ("seed_1_5",),
    "missing photons_per_job_1000_5 refusal": ("photons_per_job_1000_5",),
    "missing face_15_0_40 refusal": ("face_15_0_40",),
    "missing device-lost check": ("device_destroyed",),
    "error scope ignored": (
        "scope_validation_setup",
        "scope_oom_setup",
        "scope_internal_setup",
        "scope_validation_after_submit",
        "scope_oom_after_submit",
        "scope_internal_after_submit",
    ),
    "missing validation scope setup": ("scope_validation_setup",),
    "missing oom scope setup": ("scope_oom_setup",),
    "missing internal scope setup": ("scope_internal_setup",),
    "missing out-of-memory scope": ("scope_oom_setup", "scope_oom_after_submit"),
    "missing internal scope": ("scope_internal_setup", "scope_internal_after_submit"),
    "missing scope_validation_after_submit refusal": ("scope_validation_after_submit",),
    "missing scope_oom_after_submit refusal": ("scope_oom_after_submit",),
    "missing scope_internal_after_submit refusal": ("scope_internal_after_submit",),
    "ignores error scopes after submit": (
        "scope_validation_after_submit",
        "scope_oom_after_submit",
        "scope_internal_after_submit",
    ),
    "run() resolves without buffers": tuple(c for c in STUB_T22_RIGHT_CASES if c != "filler_deadbeef_detected"),
    "readBufferWithFiller ignores 0xDEADBEEF": ("filler_deadbeef_detected",),
}


def verify_test22_right_result(t22r: Any) -> tuple[bool, list[str]]:
    """Gap 15 (section 9.1 / 9.3 Test 22): require pass=True and exact 37 named cases, each refused=True."""
    if not isinstance(t22r, dict):
        return False, ["missing_t22_right"]
    errs: list[str] = []
    if not isinstance(t22r.get("pass"), bool) or t22r["pass"] is not True:
        errs.append("t22_pass_not_true")
    cases = t22r.get("cases")
    if not isinstance(cases, list):
        errs.append("missing_cases_list")
        return False, errs
    got_names = [str(c.get("name", "")) for c in cases if isinstance(c, dict)]
    errs.extend(verify_expected_case_names(got_names, STUB_T22_RIGHT_CASES))
    unrefused = [str(c.get("name", "")) for c in cases if isinstance(c, dict) and c.get("refused") is not True]
    if unrefused:
        errs.append(f"unrefused_cases:{unrefused}")
    return len(errs) == 0, errs


def judge_stub_shader_text_checks(entries: Any, expected_stub_sha: str) -> tuple[bool, list[str]]:
    """Gap 25: validate right shaderText(), extra-LF shaderText(), and throwing shaderText()."""
    if not isinstance(entries, list):
        return False, ["missing_shader_text_checks"]
    exp_names = ("RIGHT shaderText", "shaderText with extra LF", "shaderText throws")
    got_names = [str(e.get("name", "")) for e in entries if isinstance(e, dict)]
    errs = verify_expected_case_names(got_names, exp_names)
    if errs:
        return False, errs
    by_name = {str(e["name"]): e for e in entries}
    r_ok = by_name["RIGHT shaderText"]
    if r_ok.get("ok") is not True or r_ok.get("sha256") != expected_stub_sha:
        errs.append("right_shader_text_failed_or_hash_mismatch")
    r_lf = by_name["shaderText with extra LF"]
    if r_lf.get("ok") is not False or "match" not in str(r_lf.get("error") or "").lower():
        errs.append("extra_lf_shader_text_not_refused_properly")
    r_th = by_name["shaderText throws"]
    if r_th.get("ok") is not False or "threw" not in str(r_th.get("error") or "").lower():
        errs.append("throwing_shader_text_not_refused_properly")
    return len(errs) == 0, errs


STUB_RECORD_READ_ERROR_SPECS: dict[str, tuple[str, bool]] = {
    "record read error without filler": ("stub_rec_err_clean", False),
    "record read error with filler": ("stub_rec_err_filler", True),
}
STUB_RECORD_READ_ERROR_CASES: tuple[str, ...] = tuple(STUB_RECORD_READ_ERROR_SPECS.keys())


def judge_stub_record_read_error_checks(entries: Any, stub_engine_shader_sha: str) -> tuple[bool, list[str]]:
    """Point 2: validate Chrome stub runs where result is readable and record read throws."""
    if not isinstance(entries, list):
        return False, ["missing_record_read_error_checks"]
    got_names = [str(e.get("name", "")) for e in entries if isinstance(e, dict)]
    errs = verify_expected_case_names(got_names, STUB_RECORD_READ_ERROR_CASES)
    if errs:
        return False, errs
    by_name = {str(e["name"]): e for e in entries}
    for cname, (sid, expect_filler) in STUB_RECORD_READ_ERROR_SPECS.items():
        e = by_name[cname]
        if not isinstance(e.get("id"), str) or e["id"] != sid:
            errs.append(f"{cname}:missing_or_invalid_id")
        run_spec = {
            "id": sid,
            "settings": {
                "seed": planned_seed(9),
                "photons": 1_000,
                "photonsPerJob": 1_000,
                "startEnergy": 510.99891,
                "cutoff": 10.0,
                "beamSize": 10.0,
                "face": [0.0, 0.0, 0.0],
                "direction": [0.0, 0.0, 1.0],
                "reverseJobs": False,
            },
        }
        meta_errs = verify_engine_run_meta(run_spec, e, stub_engine_shader_sha)
        exp_filler_err = f"{sid}: filler_deadbeef_left" if expect_filler else f"{sid}: missing_or_invalid_fillerFound"
        scope_val = e.get("scopeError")
        has_valid_scope_err = isinstance(scope_val, str) and "readback[validation]:" in scope_val
        exp_meta = {exp_filler_err, f"{sid}: scope_error ({scope_val})"} if has_valid_scope_err else None
        if exp_meta is None or len(meta_errs) != 2 or set(meta_errs) != exp_meta:
            errs.append(f"{cname}:meta_errors_mismatch(got={meta_errs})")
        if not expect_filler and ("fillerFound" not in e or e["fillerFound"] is not None):
            errs.append(f"{cname}:expected_fillerFound_null")
        res_b64 = e.get("result_b64")
        if "result_b64" not in e or not isinstance(res_b64, str) or not res_b64:
            errs.append(f"{cname}:missing_or_invalid_result_b64")
        else:
            try:
                ro = decode_result_only_b64(res_b64, filler_found=expect_filler)
                words = np.frombuffer(base64.b64decode(res_b64, validate=True), dtype="<u4")
            except Exception as exc:
                errs.append(f"{cname}:invalid_result_b64({type(exc).__name__})")
            else:
                has_deadbeef = bool(np.any(words == np.uint32(0xDEADBEEF)))
                if expect_filler and not has_deadbeef:
                    errs.append(f"{cname}:missing_filler_in_result_b64")
                elif not expect_filler and has_deadbeef:
                    errs.append(f"{cname}:unexpected_filler_in_result_b64")
                errs.extend(f"{cname}:{ce}" for ce in check_counters_text_match(e.get("counters_text"), ro.counters))
        if "record_b64" in e:
            errs.append(f"{cname}:unexpected_record_b64")
    return len(errs) == 0, errs


STUB_JOB_TIME_SHADER_TEXT_CASES: tuple[str, ...] = (
    "RIGHT job_time shaderText",
    "job_time shaderText with extra LF",
    "job_time shaderText throws",
)


def judge_stub_job_time_shader_text_checks(entries: Any) -> tuple[bool, list[str]]:
    """Gap 25: validate Chrome stub runs of the job_time path checking shaderText() before run()."""
    if not isinstance(entries, list):
        return False, ["missing_job_time_shader_text_checks"]
    got_names = [str(e.get("name", "")) for e in entries if isinstance(e, dict)]
    errs = verify_expected_case_names(got_names, STUB_JOB_TIME_SHADER_TEXT_CASES)
    if errs:
        return False, errs
    by_name = {str(e["name"]): e for e in entries}
    expected = {
        "RIGHT job_time shaderText": (True, 1, None),
        "job_time shaderText with extra LF": (False, 0, "match"),
        "job_time shaderText throws": (False, 0, "threw"),
    }
    for cname, (exp_ok, exp_calls, err_needle) in expected.items():
        e = by_name[cname]
        if "ok" not in e or not isinstance(e["ok"], bool):
            errs.append(f"{cname}:missing_or_invalid_ok")
        elif e["ok"] is not exp_ok:
            errs.append(f"{cname}:ok_mismatch(got={e['ok']}, exp={exp_ok})")
        rc = e.get("run_calls")
        if "run_calls" not in e or isinstance(rc, bool) or not isinstance(rc, int):
            errs.append(f"{cname}:missing_or_invalid_run_calls")
        elif rc != exp_calls:
            errs.append(f"{cname}:run_calls_mismatch(got={rc}, exp={exp_calls})")
        if "error" not in e or (e["error"] is not None and not isinstance(e["error"], str)):
            errs.append(f"{cname}:missing_or_invalid_error")
        elif err_needle is None:
            if e["error"] is not None:
                errs.append(f"{cname}:unexpected_error")
        else:
            if not isinstance(e["error"], str) or err_needle not in e["error"].lower():
                errs.append(f"{cname}:error_mismatch")
    return len(errs) == 0, errs


def _check_mutant_shader_hash(got_sha: Any, control_sha: str, must_differ: bool) -> list[str]:
    if not isinstance(got_sha, str) or not _HEX64_RE.fullmatch(got_sha):
        return ["missing_or_invalid_shader_sha256"]
    if must_differ and got_sha == control_sha:
        return ["mutant_shader_hash_identical_to_control"]
    if (not must_differ) and got_sha != control_sha:
        return ["unexpected_shader_hash_change"]
    return []


def judge_stub_t3_mutant(
    entry: Any,
    committed_combined: str,
    committed_hashes: list[str],
) -> tuple[bool, list[str], CheckResult]:
    """Point 16: Test 3 wrong version must be complete, differ in at least one shader hash, and fail on its intended metric(s)."""
    if not isinstance(entry, dict):
        cr = check_test3_summary(None)
        return False, ["missing_entry"], cr
    name = str(entry.get("name", ""))
    spec = STUB_T3_MUTANT_SPECS.get(name)
    cr = check_test3_summary(entry)
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs: list[str] = []
    errs.extend(check_small_status_fields(entry, require_filler=False))
    if not isinstance(entry.get("pass"), bool):
        errs.append("missing_or_invalid_pass")
    elif entry["pass"] is not False:
        errs.append("mutant_reported_pass_true")

    # Shader hash must be valid and at least one shader hash must differ from committed device_test.ts
    sh_comb = entry.get("shader_sha256")
    sh_list = entry.get("shader_hashes")
    if not isinstance(sh_comb, str) or not _HEX64_RE.fullmatch(sh_comb):
        errs.append("missing_or_invalid_shader_sha256")
    if (
        not isinstance(sh_list, list)
        or len(sh_list) != len(committed_hashes)
        or not all(isinstance(h, str) and _HEX64_RE.fullmatch(h) for h in sh_list)
    ):
        errs.append("missing_or_invalid_shader_hashes")
    elif sh_list == committed_hashes and sh_comb == committed_combined:
        errs.append("no_shader_hash_differs_from_committed")

    worst = entry.get("worst")
    if not isinstance(worst, dict):
        errs.append("missing_worst_dict")
        return False, errs, cr
    if set(worst.keys()) != set(TEST3_WORST_LIMITS.keys()):
        errs.append("incomplete_or_extra_worst_keys")
        return False, errs, cr

    exp_failed = set(spec["failed_metrics"])
    exp_nan = set(spec["nan_metrics"])
    got_failed: set[str] = set()
    got_nan: set[str] = set()
    for k, lim in TEST3_WORST_LIMITS.items():
        raw_v = worst[k]
        if raw_v is None:
            got_nan.add(k)
        elif isinstance(raw_v, bool) or not isinstance(raw_v, (int, float)):
            errs.append(f"invalid_metric_type:{k}")
        elif not math.isfinite(float(raw_v)):
            errs.append(f"non_null_non_finite_metric:{k}")
        elif float(raw_v) > lim:
            got_failed.add(k)
    if got_nan != exp_nan:
        errs.append(f"nan_metrics_mismatch(got={sorted(got_nan)}, exp={sorted(exp_nan)})")
    if got_failed != exp_failed:
        errs.append(f"failed_metrics_mismatch(got={sorted(got_failed)}, exp={sorted(exp_failed)})")
    if cr.passed:
        errs.append("check_test3_summary_passed")
    return len(errs) == 0, errs, cr


def judge_stub_t2_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str], CheckResult]:
    if not isinstance(entry, dict) or not isinstance(entry.get("result"), dict):
        return False, ["missing_result"], check_test2_unit(None, None)
    name = str(entry.get("name", ""))
    spec = STUB_T2_MUTANT_SPECS.get(name)
    res = entry["result"]
    cr = check_test2_unit(res.get("u0"), res.get("umax"))
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs = check_small_status_fields(res, require_filler=True)
    errs.extend(_check_mutant_shader_hash(res.get("shader_sha256"), control_sha, bool(spec["shader_differs"])))
    for k in ("u0", "umax"):
        if k not in res:
            errs.append(f"missing_field:{k}")
    for k in spec["non_finite"]:
        if k in res and res[k] is not None:
            errs.append(f"expected_null_non_finite:{k}")
    for k in spec["finite"]:
        if k in res and not math.isfinite(_as_float(res[k])):
            errs.append(f"unexpected_non_finite:{k}")
    if cr.passed:
        errs.append("mutant_passed_check")
    return len(errs) == 0, errs, cr


def judge_stub_t6_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str], CheckResult]:
    if not isinstance(entry, dict) or not isinstance(entry.get("result"), dict):
        return False, ["missing_result"], check_test6_summary(None, None)
    name = str(entry.get("name", ""))
    spec = STUB_T6_MUTANT_SPECS.get(name)
    res = entry["result"]
    filler_flag = res["fillerFound"] if isinstance(res.get("fillerFound"), bool) else True
    cr = check_test6_summary(res.get("size"), res.get("bad"), filler_flag)
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs = check_small_status_fields(res, require_filler=True)
    errs.extend(_check_mutant_shader_hash(res.get("shader_sha256"), control_sha, bool(spec["shader_differs"])))
    sz = _as_int_strict(res.get("size"))
    bd = _as_int_strict(res.get("bad"))
    if sz is None or bd is None:
        errs.append("missing_or_non_int_size_or_bad")
    else:
        if sz != spec["expect_size"]:
            errs.append(f"size_mismatch(got={sz}, exp={spec['expect_size']})")
        if spec["expect_bad_gt0"] and not (bd > 0):
            errs.append(f"expected_bad_gt_0(got={bd})")
        if (not spec["expect_bad_gt0"]) and bd != 0:
            errs.append(f"expected_bad_eq_0(got={bd})")
    if cr.passed:
        errs.append("mutant_passed_check")
    return len(errs) == 0, errs, cr


def judge_stub_t7_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str], CheckResult]:
    if not isinstance(entry, dict) or not isinstance(entry.get("result"), dict):
        return False, ["missing_result"], check_test7_summary(None, None)
    name = str(entry.get("name", ""))
    spec = STUB_T7_MUTANT_SPECS.get(name)
    res = entry["result"]
    filler_flag = res["fillerFound"] if isinstance(res.get("fillerFound"), bool) else True
    cr = check_test7_summary(res.get("outside"), res.get("chi2"), filler_flag)
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs = check_small_status_fields(res, require_filler=True)
    errs.extend(_check_mutant_shader_hash(res.get("shader_sha256"), control_sha, bool(spec["shader_differs"])))
    out_n = _as_int_strict(res.get("outside"))
    chi_f = _as_float(res.get("chi2"))
    if out_n is None or not math.isfinite(chi_f):
        errs.append("missing_or_non_finite_outside_or_chi2")
    else:
        if spec["expect_outside_gt0"] and not (out_n > 0):
            errs.append(f"expected_outside_gt_0(got={out_n})")
        if (not spec["expect_outside_gt0"]) and out_n != 0:
            errs.append(f"expected_outside_eq_0(got={out_n})")
        if spec["expect_chi2_fail"] is True and not (chi_f >= TEST7_CHI2_LIMIT):
            errs.append(f"expected_chi2_fail(got={chi_f})")
        if spec["expect_chi2_fail"] is False and not (chi_f < TEST7_CHI2_LIMIT):
            errs.append(f"expected_chi2_pass(got={chi_f})")
    if cr.passed:
        errs.append("mutant_passed_check")
    return len(errs) == 0, errs, cr


def judge_stub_t10_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str], CheckResult]:
    if not isinstance(entry, dict) or not isinstance(entry.get("result"), dict):
        return False, ["missing_result"], check_test10_summary([])
    name = str(entry.get("name", ""))
    spec = STUB_T10_MUTANT_SPECS.get(name)
    res = entry["result"]
    raw_stats = res.get("energyStats")
    cr = check_test10_summary(list(raw_stats)) if isinstance(raw_stats, list) else check_test10_summary([])
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs = check_small_status_fields(res, require_filler=False)
    errs.extend(_check_mutant_shader_hash(res.get("shader_sha256"), control_sha, bool(spec["shader_differs"])))
    if not isinstance(raw_stats, list) or len(raw_stats) != len(TEST10_REQUIRED_ENERGIES):
        errs.append("incomplete_energyStats")
        return False, errs, cr
    seen_e: list[float] = []
    w_chi2, w_erel, bad_ok = 0.0, 0.0, 0
    for item in raw_stats:
        if not isinstance(item, dict):
            errs.append("invalid_energyStats_item")
            return False, errs, cr
        ev = _as_float(item.get("E"))
        cv = _as_float(item.get("chi2"))
        er = _as_float(item.get("maxERel"))
        bo = _as_int_strict(item.get("badOk"))
        if bo is None or bo < 0 or not (math.isfinite(ev) and math.isfinite(cv) and math.isfinite(er)):
            errs.append("non_finite_or_missing_energyStats_value")
            return False, errs, cr
        seen_e.append(ev)
        w_chi2 = max(w_chi2, cv)
        w_erel = max(w_erel, er)
        bad_ok += bo
    if sorted(seen_e) != sorted(TEST10_REQUIRED_ENERGIES):
        errs.append(f"energies_mismatch:{seen_e}")
    if spec["expect_chi2_fail"] is True and not (w_chi2 >= TEST10_CHI2_LIMIT):
        errs.append(f"expected_chi2_fail(got={w_chi2})")
    if spec["expect_chi2_fail"] is False and not (w_chi2 < TEST10_CHI2_LIMIT):
        errs.append(f"expected_chi2_pass(got={w_chi2})")
    if spec["expect_erel_fail"] is True and not (w_erel > TEST10_ENERGY_REL_LIMIT):
        errs.append(f"expected_erel_fail(got={w_erel})")
    if spec["expect_erel_fail"] is False and not (w_erel <= TEST10_ENERGY_REL_LIMIT):
        errs.append(f"expected_erel_pass(got={w_erel})")
    if spec["expect_badok_gt0"] is True and not (bad_ok > 0):
        errs.append(f"expected_badok_gt_0(got={bad_ok})")
    if spec["expect_badok_gt0"] is False and bad_ok != 0:
        errs.append(f"expected_badok_eq_0(got={bad_ok})")
    if cr.passed:
        errs.append("mutant_passed_check")
    return len(errs) == 0, errs, cr


def judge_stub_t11a_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str], CheckResult]:
    if not isinstance(entry, dict) or not isinstance(entry.get("result"), dict):
        return False, ["missing_result"], check_test11a_summary(None, None, None, near_nz_chi2=_MISSING)
    name = str(entry.get("name", ""))
    spec = STUB_T11A_MUTANT_SPECS.get(name)
    res = entry["result"]
    nz_arg = res["nearNzChi2"] if "nearNzChi2" in res else _MISSING
    cr = check_test11a_summary(res.get("worstDot"), res.get("worstComp"), res.get("worstChi2"), near_nz_chi2=nz_arg)
    if spec is None:
        return False, [f"unknown_mutant:{name}"], cr
    errs = check_small_status_fields(res, require_filler=False)
    errs.extend(_check_mutant_shader_hash(res.get("shader_sha256"), control_sha, bool(spec["shader_differs"])))
    nan_fields = set(spec["nan_fields"])
    vals: dict[str, float] = {}
    for k in ("worstDot", "worstComp", "worstChi2", "nearNzChi2"):
        if k not in res:
            errs.append(f"missing_field:{k}")
            continue
        if k in nan_fields:
            if res[k] is not None:
                errs.append(f"expected_null_non_finite:{k}")
        else:
            fv = _as_float(res[k])
            vals[k] = fv
            if not math.isfinite(fv):
                errs.append(f"unexpected_non_finite:{k}")
    if not nan_fields and len(vals) == 4 and all(math.isfinite(v) for v in vals.values()):
        if spec["dot_fail"] is True and not (vals["worstDot"] > TEST11_DOT_LIMIT):
            errs.append(f"expected_dot_fail(got={vals['worstDot']})")
        if spec["dot_fail"] is False and not (vals["worstDot"] <= TEST11_DOT_LIMIT):
            errs.append(f"expected_dot_pass(got={vals['worstDot']})")
        if spec["comp_fail"] is True and not (vals["worstComp"] > TEST11_COMP_LIMIT):
            errs.append(f"expected_comp_fail(got={vals['worstComp']})")
        if spec["comp_fail"] is False and not (vals["worstComp"] <= TEST11_COMP_LIMIT):
            errs.append(f"expected_comp_pass(got={vals['worstComp']})")
        if spec["chi2_fail"] is True and not (vals["worstChi2"] >= TEST11_PHI_CHI2_LIMIT):
            errs.append(f"expected_chi2_fail(got={vals['worstChi2']})")
        if spec["chi2_fail"] is False:
            if not (vals["worstChi2"] < TEST11_PHI_CHI2_LIMIT):
                errs.append(f"expected_chi2_pass(got={vals['worstChi2']})")
            if not (vals["nearNzChi2"] < TEST11_PHI_CHI2_LIMIT):
                errs.append(f"expected_near_nz_chi2_pass(got={vals['nearNzChi2']})")
    if cr.passed:
        errs.append("mutant_passed_check")
    return len(errs) == 0, errs, cr


def judge_stub_harness_mutant(entry: Any, committed_t3_hashes: list[str]) -> tuple[bool, list[str]]:
    """Point 8 & 16: validate harness scope mutant and device_test.ts scope/lost-device mutants."""
    if not isinstance(entry, dict):
        return False, ["missing_entry"]
    name = str(entry.get("name", ""))
    spec = STUB_HARNESS_MUTANT_SPECS.get(name)
    if spec is None:
        return False, [f"unknown_mutant:{name}"]
    errs: list[str] = []
    if not isinstance(entry.get("pass"), bool) or entry["pass"] is not False:
        errs.append("expected_pass_false")

    # All four entries MUST send deviceLost (bool) and scopeErrors (list of non-empty strings)
    exp_lost = bool(spec["device_lost"])
    if "deviceLost" not in entry or not isinstance(entry["deviceLost"], bool):
        errs.append("missing_or_invalid_deviceLost")
    elif entry["deviceLost"] is not exp_lost:
        errs.append(f"deviceLost_mismatch(got={entry['deviceLost']}, exp={exp_lost})")

    se = entry.get("scopeErrors")
    scope_prefix = spec["scope_prefix"]
    if "scopeErrors" not in entry or not isinstance(se, list) or not all(isinstance(x, str) and x.strip() for x in se):
        errs.append("missing_or_invalid_scopeErrors")
    elif scope_prefix is not None:
        if not any(x.startswith(scope_prefix) for x in se):
            errs.append(f"missing_scopeError_prefix:{scope_prefix}")

    sh_list = entry.get("shader_hashes")
    exp_sh = spec["expect_shaders"]
    if exp_sh == "empty":
        if not isinstance(sh_list, list) or len(sh_list) != 0:
            errs.append("expected_empty_shader_hashes")
    else:
        if not isinstance(sh_list, list) or len(sh_list) == 0:
            errs.append("missing_or_empty_shader_hashes")
        elif not all(isinstance(h, str) and h in committed_t3_hashes for h in sh_list):
            errs.append("unexpected_shader_hash_in_device_test_error")

    if spec["kind"] == "device_test_error":
        # Must fail with pass=False even though all 8 math metrics are present, finite, and within limits
        worst = entry.get("worst")
        if not isinstance(worst, dict) or set(worst.keys()) != set(TEST3_WORST_LIMITS.keys()):
            errs.append("incomplete_worst_metrics")
        else:
            for k, lim in TEST3_WORST_LIMITS.items():
                fv = _as_float(worst[k])
                if not math.isfinite(fv) or fv > lim:
                    errs.append(f"expected_finite_within_limit:{k}={fv}")
    return len(errs) == 0, errs


def _t17_exact_equal(got: Any, exp: Any) -> bool:
    if type(got) is not type(exp):
        return False
    if isinstance(exp, dict):
        return got.keys() == exp.keys() and all(_t17_exact_equal(got[k], exp[k]) for k in exp)
    if isinstance(exp, list):
        return len(got) == len(exp) and all(_t17_exact_equal(a, b) for a, b in zip(got, exp))
    return got == exp


def _t17_get_path(obj: Any, path: tuple[str | int, ...]) -> tuple[bool, Any]:
    cur = obj
    for part in path:
        if isinstance(part, str):
            if not isinstance(cur, dict) or part not in cur:
                return False, None
            cur = cur[part]
        else:
            if not isinstance(cur, list) or not (0 <= part < len(cur)):
                return False, None
            cur = cur[part]
    return True, cur


def _t17_set_path(obj: Any, path: tuple[str | int, ...], val: Any) -> None:
    cur = obj
    for part in path[:-1]:
        cur = cur[part]
    cur[path[-1]] = val


def _t17_restored_settings(req_rn: Any, first_photon: int, job_photons: int) -> dict[str, Any]:
    return {
        "seed": planned_seed(17),
        "runNumber": req_rn,
        "first_photon": first_photon,
        "job_photons": job_photons,
        "startEnergy": float(np.float32(510.99891)),
        "cutoff": 10,
        "beamSize": 10,
        "gap": float(np.float32(0.1)),
        "face": [0, 0, 0],
        "photons": 1_000_000,
        "direction": [0, 0, 1],
        "unused": 0,
    }


def _t17_run_spec(reverse: bool, photons_per_job: int = 200_000) -> dict[str, Any]:
    return {
        "id": "17_stub",
        "settings": {
            "seed": planned_seed(17),
            "photons": 1_000_000,
            "photonsPerJob": photons_per_job,
            "startEnergy": 510.99891,
            "cutoff": 10.0,
            "beamSize": 10.0,
            "face": [0.0, 0.0, 0.0],
            "direction": [0.0, 0.0, 1.0],
            "reverseJobs": reverse,
        },
    }


def judge_stub_t17_case(entry: Any, stub_engine_shader_sha: str) -> tuple[bool, list[str], list[str]]:
    """Point 10 & 16: a wrong case is a right answer with exactly its listed mistakes.
    Put the right values back and verify_engine_run_meta must pass with zero errors."""
    if not isinstance(entry, dict):
        return False, ["missing_entry"], []
    name = str(entry.get("name", ""))
    spec_meta = STUB_T17_CASE_SPECS.get(name)
    if spec_meta is None:
        return False, [f"unknown_case:{name}"], []
    run_obj = entry.get("run")
    asked_spec = _t17_run_spec(bool(spec_meta["reverse"]))
    meta_errs = verify_engine_run_meta(asked_spec, run_obj, stub_engine_shader_sha)
    if not isinstance(run_obj, dict):
        return False, ["missing_or_invalid_run"], meta_errs
    judge_errs: list[str] = []
    if spec_meta["expect_pass"]:
        if meta_errs:
            judge_errs.append(f"right_case_failed: {'; '.join(meta_errs)}")
        return len(judge_errs) == 0, judge_errs, meta_errs

    if not meta_errs:
        judge_errs.append("mutant_passed_verify_engine_run_meta")
    wrong_items = spec_meta["wrong"]
    for path, wrong_val, _ in wrong_items:
        found, got_val = _t17_get_path(run_obj, path)
        if not found:
            judge_errs.append(f"missing_wrong_path:{path}")
        elif not _t17_exact_equal(got_val, wrong_val):
            judge_errs.append(f"wrong_value_mismatch:{path}")
    if not judge_errs:
        fixed_run = copy.deepcopy(run_obj)
        req_rn = fixed_run.get("requested_run_number")
        for path, _, right_val in wrong_items:
            if isinstance(right_val, tuple) and len(right_val) == 3 and right_val[0] == "restore_settings":
                val_to_set: Any = _t17_restored_settings(req_rn, right_val[1], right_val[2])
            else:
                val_to_set = copy.deepcopy(right_val)
            _t17_set_path(fixed_run, path, val_to_set)
        actual_spec = _t17_run_spec(
            bool(spec_meta.get("actual_reverse", spec_meta["reverse"])),
            int(spec_meta.get("actual_photons_per_job", 200_000)),
        )
        fixed_errs = verify_engine_run_meta(actual_spec, fixed_run, stub_engine_shader_sha)
        if fixed_errs:
            judge_errs.append(f"restored_run_failed: {'; '.join(fixed_errs)}")
    return len(judge_errs) == 0, judge_errs, meta_errs


def judge_stub_t22_mutant(entry: Any, control_sha: str) -> tuple[bool, list[str]]:
    """Point 16: Test 22 wrong version must run ALL 37 cases; ONLY its expected refusal(s) are false and all others true."""
    if not isinstance(entry, dict):
        return False, ["missing_entry"]
    name = str(entry.get("name", ""))
    exp_unrefused = STUB_T22_MUTANT_SPECS.get(name)
    if exp_unrefused is None:
        return False, [f"unknown_mutant:{name}"]
    errs: list[str] = []
    errs.extend(_check_mutant_shader_hash(entry.get("shader_sha256"), control_sha, False))
    if not isinstance(entry.get("pass"), bool) or entry["pass"] is not False:
        errs.append("expected_pass_false")
    cases = entry.get("cases")
    if not isinstance(cases, list):
        errs.append("missing_cases_list")
        return False, errs
    got_names = [str(c.get("name", "")) for c in cases if isinstance(c, dict)]
    name_errs = verify_expected_case_names(got_names, STUB_T22_RIGHT_CASES)
    if name_errs:
        errs.extend(name_errs)
        return False, errs
    by_name: dict[str, bool] = {}
    for c in cases:
        if not isinstance(c, dict) or not isinstance(c.get("refused"), bool):
            errs.append("invalid_case_refused_type")
            return False, errs
        by_name[str(c["name"])] = c["refused"]
    got_unrefused = tuple(n for n in STUB_T22_RIGHT_CASES if not by_name[n])
    if set(got_unrefused) != set(exp_unrefused):
        errs.append(f"unrefused_mismatch(got={list(got_unrefused)}, exp={list(exp_unrefused)})")
    return len(errs) == 0, errs
