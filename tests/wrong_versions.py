"""Wrong versions suite (METHODOLOGY.md §9.4 + added limit-isolating mutants).

Every row of §9.4 is included with `added=False`.
Additional mutants isolating individual limits in §9.3 are marked `added=True`.
All runs use 32-bit mode and the exact seeds and photon counts from §9.3.
"""
from __future__ import annotations

import base64
import math
import secrets
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy import integrate

from checks import (
    EXPECTED_ENGINE_CHECKS,
    EXPECTED_LAYOUT_76,
    STUB_T17_CASE_SPECS,
    STUB_T22_RIGHT_CASES,
    T15A_BITS,
    TEST10_REQUIRED_ENERGIES,
    TEST16_NO_HIT_LIMIT,
    CheckResult,
    check_counters_text_match,
    check_engine_constants,
    check_engine_wgsl_checks,
    check_harness_response_ok,
    check_record_finite,
    check_run_invariants,
    check_settings_match_plan,
    check_small_status_fields,
    check_test1_philox,
    check_test2_unit,
    check_test3_shader_hashes,
    check_test3_summary,
    check_test4_table,
    check_test5_add64,
    check_test6_photon_numbers,
    check_test7_start_square,
    check_test8_record,
    check_test9_no_hit,
    test9_counters_status,
    check_test10_scatter,
    check_test10_summary,
    check_test11a_harness,
    check_test11a_summary,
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
    expected_t15a_counts,
    extract_device_test_shader_hashes,
    judge_job_time_result,
    judge_stub_harness_mutant,
    judge_stub_job_time_shader_text_checks,
    judge_stub_record_read_error_checks,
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
    validate_chrome_version,
    validate_driver_version,
    verify_engine_run_meta,
    verify_expected_case_names,
    verify_test22_right_result,
)
from reference import (
    C_LEFT,
    C_PHOTON_SUM,
    C_PICTURE,
    C_PROFILE,
    C_SLICE,
    ELECTRON_MASS_KEV,
    OFFICIAL_PHILOX_VECTORS,
    PHILOX_K0,
    PHILOX_K1,
    PI,
    RESULT_WORDS,
    SLICES,
    RunOutput,
    RunSettings,
    counts_vec,
    draws_vec,
    in_range_vec,
    load_table,
    mu_vec,
    philox_scalar,
    philox_vec,
    scatter_vec,
    simulate,
    start_point_vec,
    turn_vec,
    unit_vec,
)


def _sim_worker(args: tuple) -> tuple[str, RunOutput]:
    key, settings, mode, chunk_size, mut = args
    table = load_table()
    return key, simulate(settings, table, mode=mode, chunk_size=chunk_size, mut=mut)


def _clone_mut(out: RunOutput, mut: dict) -> RunOutput:
    """Apply post-run counter mutations to a copy of an already-simulated RunOutput."""
    counters = out.counters.copy()
    first_hits = out.first_hits.copy()
    errors = out.errors.copy()
    no_hit = out.no_hit
    finished = out.finished
    compton = out.compton
    photoelectric = out.photoelectric
    left_cnt = out.left
    seed_out = out.seed
    run_num_out = out.run_number
    photons_out = out.photons
    filler_ok = out.filler_ok
    record = out.record.copy()

    if mut.get("left_counter_bias"):
        left_cnt += int(mut["left_counter_bias"])
    if mut.get("finished_bias"):
        finished += int(mut["finished_bias"])
    if mut.get("pe_bias"):
        photoelectric += int(mut["pe_bias"])
    if mut.get("photon_sum_bias"):
        counters[C_PHOTON_SUM] = np.uint64(int(counters[C_PHOTON_SUM]) + int(mut["photon_sum_bias"]))
    if mut.get("error_word_bias") is not None:
        w_i, delta = mut["error_word_bias"]
        errors[int(w_i)] = np.uint32(int(errors[int(w_i)]) + int(delta))
    if mut.get("error_word_set") is not None:
        w_i, val = mut["error_word_set"]
        errors[int(w_i)] = np.uint32(val)
    if mut.get("finished_set") is not None:
        finished = int(mut["finished_set"])
    if mut.get("slice0_set") is not None:
        counters[C_SLICE] = np.uint64(int(mut["slice0_set"]))
    if mut.get("no_hit_scale"):
        no_hit += int(round(no_hit * (float(mut["no_hit_scale"]) - 1.0)))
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
        seed_out = (seed_out + int(mut["header_seed_bias"])) & 0xFFFFFFFF
    if mut.get("header_run_number_bias"):
        run_num_out = (run_num_out + int(mut["header_run_number_bias"])) & 0xFFFFFFFF
    if mut.get("header_photons_bias"):
        photons_out = photons_out + int(mut["header_photons_bias"])
    if mut.get("record_start_x_shift"):
        sx = record[:, 1].view(np.float32) + np.float32(mut["record_start_x_shift"])
        record[:, 1] = sx.view(np.uint32)
    if mut.get("record_path_shift"):
        p = record[:, 4].view(np.float32) + np.float32(mut["record_path_shift"])
        record[:, 4] = p.view(np.uint32)
    if mut.get("record_hit_x_shift"):
        hit_m = record[:, 8] < 30
        x = record[hit_m, 5].view(np.float32) + np.float32(mut["record_hit_x_shift"])
        record[hit_m, 5] = x.view(np.uint32)
    if mut.get("record_flip_word0"):
        record[0, 14] = np.uint32(int(record[0, 14]) ^ 1)
    if mut.get("record_clamp_start_tails"):
        rx = np.minimum(record[:, 1].view(np.float32), np.float32(4.9))
        record[:, 1] = rx.view(np.uint32)
    if mut.get("record_clamp_start_y_tails"):
        ry = np.maximum(record[:, 2].view(np.float32), np.float32(-4.9))
        record[:, 2] = ry.view(np.uint32)
    if mut.get("record_start_x_oob"):
        record[0, 1] = np.float32(7.1).view(np.uint32)
    if mut.get("record_start_y_oob"):
        record[0, 2] = np.float32(-6.1).view(np.uint32)
    if mut.get("record_hit_y_shift"):
        hit_m = record[:, 8] < 30
        y = record[hit_m, 6].view(np.float32) + np.float32(mut["record_hit_y_shift"])
        record[hit_m, 6] = y.view(np.uint32)
    if mut.get("t16b_slice0_plus1"):
        counters[C_SLICE] = np.uint64(int(counters[C_SLICE]) + 1)
        counters[C_PICTURE + 16] = np.uint64(int(counters[C_PICTURE + 16]) + 1)
    if mut.get("t16b_prof_sum_miss"):
        counters[C_PROFILE + 16] = np.uint64(int(counters[C_PROFILE + 16]) - 1)
    if mut.get("t16b_pic_x_bin_wrong"):
        counters[C_PICTURE + 5 * 30 + 15] = counters[C_PICTURE + 5 * 30 + 16]
        counters[C_PICTURE + 5 * 30 + 16] = np.uint64(0)
    if mut.get("t16c_pic_x_bin_wrong"):
        counters[C_PICTURE + 16] = counters[C_PICTURE + 17]
        counters[C_PICTURE + 17] = np.uint64(0)
    if mut.get("swap_16b_prof_x_bin"):
        for p_idx in range(3):
            base = C_PROFILE + 60 * p_idx
            counters[base + 15] = counters[base + 16]
            counters[base + 16] = np.uint64(0)
    if mut.get("swap_16b_prof_y_bin"):
        for p_idx in range(3):
            base = C_PROFILE + 60 * p_idx + 30
            counters[base + 14] = counters[base + 13]
            counters[base + 13] = np.uint64(0)
    if mut.get("filler_left"):
        filler_ok = False
    if mut.get("u64_wrap_picture_col"):
        # Point 11: add 2^63 to two empty cells in slice 0 picture -> wraps to 0 in numpy uint64
        counters[C_PICTURE + 0] = np.uint64(int(counters[C_PICTURE + 0]) + (1 << 63))
        counters[C_PICTURE + 1] = np.uint64(int(counters[C_PICTURE + 1]) + (1 << 63))
    if mut.get("u64_wrap_slices"):
        counters[C_SLICE + 0] = np.uint64(1 << 63)
        counters[C_SLICE + 1] = np.uint64(1 << 63)
    if mut.get("u64_wrap_16b_prof"):
        counters[C_PROFILE + 0] = np.uint64(1 << 63)
        counters[C_PROFILE + 1] = np.uint64(1 << 63)
    if mut.get("u64_wrap_16c_prof"):
        counters[C_PROFILE + 0] = np.uint64(1 << 63)
        counters[C_PROFILE + 1] = np.uint64(1 << 63)
    if mut.get("record_no_scat_nan"):
        idx_ns = np.nonzero(record[:, 9] != 1)[0]
        if idx_ns.size > 0:
            record[int(idx_ns[0]), 10] = np.uint32(0x7FC00000)
    if mut.get("record_no_scat_nonzero"):
        idx_ns = np.nonzero(record[:, 9] != 1)[0]
        if idx_ns.size > 0:
            record[int(idx_ns[0]), 10] = np.float32(1.0).view(np.uint32)
    if mut.get("record_w10_nan_row") is not None:
        record[int(mut["record_w10_nan_row"]), 10] = np.uint32(0x7FC00000)
    if mut.get("first_hits_move_0_to_1"):
        first_hits[0] = np.uint32(int(first_hits[0]) - 1)
        first_hits[1] = np.uint32(int(first_hits[1]) + 1)
    if mut.get("record_zero_word0"):
        record[:, 0] = np.uint32(0)
    if mut.get("drop_prof_first_bin"):
        for p_idx in range(6):
            counters[C_PROFILE + 30 * p_idx] = np.uint64(0)
    if mut.get("drop_prof_last_bin"):
        for p_idx in range(6):
            counters[C_PROFILE + 30 * p_idx + 29] = np.uint64(0)
    if mut.get("counter_set") is not None:
        c_idx, c_val = mut["counter_set"]
        counters[int(c_idx)] = np.uint64(int(c_val))
    if mut.get("compton_set") is not None:
        compton = int(mut["compton_set"])
    if mut.get("left_set") is not None:
        left_cnt = int(mut["left_set"])

    return RunOutput(
        counters=counters,
        first_hits=first_hits,
        no_hit=no_hit,
        finished=finished,
        compton=compton,
        photoelectric=photoelectric,
        cutoff=out.cutoff,
        left=left_cnt,
        errors=errors,
        seed=seed_out,
        run_number=run_num_out,
        photons=photons_out,
        record=record,
        filler_ok=filler_ok,
    )


@dataclass
class MutantOutcome:
    test: str
    version: str
    added: bool
    expected_pass: bool
    got_pass: bool
    limit: str
    measured: str
    expected: str

    @property
    def ok(self) -> bool:
        return self.got_pass == self.expected_pass


def _make_t1_inputs() -> tuple[int, list[tuple[tuple[int, int, int, int], tuple[int, int]]]]:
    t1_seed = 4_000_000 + secrets.randbelow(2**32 - 4_000_000)
    rng = np.random.default_rng(t1_seed)
    out = []
    for _ in range(4096):
        c = tuple(int(v) for v in rng.integers(0, 2**32, size=4, dtype=np.uint64))
        k = tuple(int(v) for v in rng.integers(0, 2**32, size=2, dtype=np.uint64))
        out.append((c, k))
    return t1_seed, out


def _eval_t1(rand_inputs, *, rounds=10, k0=PHILOX_K0, k1=PHILOX_K1, corrupt_rand_only=False, corrupt_off_only=False) -> CheckResult:
    off = [philox_scalar(c, k, rounds=rounds, k_step0=k0, k_step1=k1) for c, k, _ in OFFICIAL_PHILOX_VECTORS]
    if corrupt_off_only:
        o0 = off[0]
        off[0] = (o0[0] ^ 1, o0[1], o0[2], o0[3])
    c0 = np.array([r[0][0] for r in rand_inputs], np.uint32)
    c1 = np.array([r[0][1] for r in rand_inputs], np.uint32)
    c2 = np.array([r[0][2] for r in rand_inputs], np.uint32)
    c3 = np.array([r[0][3] for r in rand_inputs], np.uint32)
    kk0 = np.array([r[1][0] for r in rand_inputs], np.uint32)
    kk1 = np.array([r[1][1] for r in rand_inputs], np.uint32)
    r0, r1, r2, r3 = philox_vec(c0, c1, c2, c3, kk0, kk1, rounds=rounds, k_step0=k0, k_step1=k1)
    if corrupt_rand_only:
        r0[0] ^= np.uint32(1)
    rgot = [(int(r0[i]), int(r1[i]), int(r2[i]), int(r3[i])) for i in range(len(rand_inputs))]
    return check_test1_philox(off, rand_inputs, rgot)


def _eval_t4(table, *, clamp=True, linear=True, pe_scale=1.0, log_ulp_bias=0, oob_zero=False, kn=False, corrupt_tab=False, edge10_bias=1.0, half_bias=1.0) -> CheckResult:
    got_tab = table.copy()
    if corrupt_tab:
        got_tab[10] = np.float32(got_tab[10] + np.float32(1e-5))
    i_arr = np.arange(255, dtype=np.float64)
    e_half = (10.0 * (51.2 ** ((i_arr + 0.5) / 255.0))).astype(np.float32)
    mc_h, mp_h = mu_vec(
        e_half, got_tab, "f32",
        clamp_index=clamp, linear_interp=linear, pe_scale=pe_scale,
        log_ulp_bias=log_ulp_bias, out_of_bounds_zero=oob_zero, klein_nishina_sigma=kn,
    )
    mu_half = np.stack([mc_h * np.float32(half_bias), mp_h * np.float32(half_bias)], axis=1)
    e_edges = np.array([10.0, 512.0], dtype=np.float32)
    mc_e, mp_e = mu_vec(
        e_edges, got_tab, "f32",
        clamp_index=clamp, linear_interp=linear, pe_scale=pe_scale,
        log_ulp_bias=log_ulp_bias, out_of_bounds_zero=oob_zero, klein_nishina_sigma=kn,
    )
    mu_edges = np.stack([mc_e, mp_e], axis=1)
    mu_edges[0] *= np.float32(edge10_bias)
    return check_test4_table(got_tab, table, mu_half, mu_edges)


def _eval_t5(*, carry=True, drop_overflow=False, drop_zero=False, bad_3x=False, bad_one=False, bad_mod30=False, bad_jobs=False) -> CheckResult:
    # Exact 64-bit checks matching section 9.3 Test 5
    def pair_add(a: int, b: int) -> int:
        lo = (a + b) & 0xFFFFFFFF
        c = 1 if (carry and lo < (a & 0xFFFFFFFF)) else 0
        hi = ((a >> 32) + (b >> 32) + c) & 0xFFFFFFFF
        return lo + (hi << 32)

    ov = pair_add(0xFFFFFFFF, 1)
    if drop_overflow:
        ov = 0
    zr = pair_add(0, 0)
    if drop_zero:
        zr = 1
    tx = pair_add(pair_add(2_143_284_736, 2_143_284_736), 2_143_284_736)
    if bad_3x:
        tx -= 1

    # 2^20 threads x 64 draws (vectorized exact reference + uint32 carry simulation)
    n_threads = 1 << 20
    mod_val = np.uint32(2_143_284_737)
    exp_one = np.uint64(0)
    exp_mod30 = np.zeros(30, dtype=np.uint64)
    threads = np.arange(n_threads, dtype=np.uint32)
    t_mod30 = (threads % np.uint32(30)).astype(np.int32)
    lo_one = np.uint32(0)
    hi_one = np.uint32(0)
    lo30 = np.zeros(30, dtype=np.uint32)
    hi30 = np.zeros(30, dtype=np.uint32)

    seed5 = planned_seed(5)
    # Process in 4 chunks of 2^18 threads x 1 block at a time (exact 64 blocks total)
    for b in range(64):
        w0, _, _, _ = draws_vec(threads, 1, b, seed5)
        vals = (w0 % mod_val).astype(np.uint64)
        s_all = np.uint64(np.sum(vals))
        exp_one += s_all
        # Simulate carry across sum chunks (if no carry, wrap at 32 bits)
        if carry:
            lo_one = np.uint32(int(exp_one) & 0xFFFFFFFF)
            hi_one = np.uint32(int(exp_one) >> 32)
        else:
            lo_one = np.uint32((int(lo_one) + int(s_all)) & 0xFFFFFFFF)
        # Use exact integer bincount via loop over 30 bins
        for k in range(30):
            sk = np.uint64(np.sum(vals[t_mod30 == k]))
            exp_mod30[k] += sk
            if carry:
                lo30[k] = np.uint32(int(exp_mod30[k]) & 0xFFFFFFFF)
                hi30[k] = np.uint32(int(exp_mod30[k]) >> 32)
            else:
                lo30[k] = np.uint32((int(lo30[k]) + int(sk)) & 0xFFFFFFFF)

    got_one = int(lo_one) + (int(hi_one) << 32)
    if bad_one:
        got_one -= 1
    got_mod30 = lo30.astype(np.uint64) + (hi30.astype(np.uint64) << np.uint64(32))
    if bad_mod30:
        got_mod30[5] -= np.uint64(1)
    jobs_got = 4095 if bad_jobs else 4096
    return check_test5_add64(ov, zr, tx, got_one, int(exp_one), got_mod30, exp_mod30, jobs_got)


def _eval_t6(*, check_end: bool = True, off_by_one: bool = False) -> CheckResult:
    n = 4_194_304
    j = 100_000
    counts = np.zeros(n, dtype=np.uint32)
    wg = 64
    pos = 0
    while pos < n:
        sz = min(j, n - pos)
        n_threads = ((sz + wg - 1) // wg) * wg
        ids = np.arange(n_threads, dtype=np.uint32)
        if check_end:
            ids = ids[ids < sz]
        ph = pos + ids + (1 if off_by_one else 0)
        valid = ph < n
        np.add.at(counts, ph[valid], 1)
        pos += sz
    return check_test6_photon_numbers(counts, n)


def _eval_t7(*, beam_width: float = 10.0, same_xy: bool = False) -> CheckResult:
    n = 1_000_000
    s = RunSettings(seed=planned_seed(7), photons=n, beam_size=beam_width)
    ph = np.arange(n, dtype=np.uint32)
    px, py, _ = start_point_vec(ph, s, mode="f32", same_xy_word=same_xy)
    return check_test7_start_square(px, py)


def _eval_t10(*, same_u1_u2: bool = False, max_tries: int = 128, energy_bias: float = 1.0, force_fail_one: bool = False) -> CheckResult:
    energies = [511.0, 200.0, 60.0, 20.0]
    n = 4_000_000
    ph = np.arange(n, dtype=np.uint32)
    seed = planned_seed(10)
    cos_l, e_l, ok_l = [], [], []
    for E in energies:
        ea = np.full(n, np.float32(E), dtype=np.float32)
        c, en, ok, _ = scatter_vec(ph, 1, ea, seed, "f32", max_tries=max_tries, same_u1_u2=same_u1_u2)
        if energy_bias != 1.0:
            en = (en * np.float32(energy_bias)).astype(np.float32)
        if force_fail_one and E == 511.0:
            ok[100] = False
        cos_l.append(c)
        e_l.append(en)
        ok_l.append(ok)
    return check_test10_scatter(energies, cos_l, e_l, ok_l)


def _eval_t11a(
    *,
    always_z: bool = False,
    g_always_one: bool = False,
    add_dot_bias: float = 0.0,
    phi_shift: float = 0.0,
    phi_chi2_bump: float = 0.0,
) -> CheckResult:
    s30 = 0.5
    c30 = math.sqrt(3.0) / 2.0
    t_b = 0.353553
    tz_b = 0.866025
    dirs = [
        (s30, 0.0, c30),
        (0.0, s30, c30),
        (t_b, t_b, tz_b),
        (1.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, -1.0, 0.0),
        (0.0, 0.0, 1.0),
        (0.0, 0.0, -1.0),
    ]
    n = 1_000_000
    seed = planned_seed(11)
    d_list, c_list, p_list, g_list = [], [], [], []
    for idx, d in enumerate(dirs):
        ph = np.arange(n, dtype=np.uint32)
        wx, wy, _, _ = draws_vec(ph, idx + 1, 0, seed)
        c = (np.float32(2.0) * unit_vec(wx, np.float32) - np.float32(1.0)).astype(np.float32)
        phi = (np.float32(PI) * (np.float32(2.0) * unit_vec(wy, np.float32) - np.float32(1.0))).astype(np.float32)
        if phi_chi2_bump:
            s_val = np.sqrt(np.maximum((np.float32(1.0) - c) * (np.float32(1.0) + c), np.float32(0.0)))
            s_safe = np.maximum(s_val, np.float32(0.001))
            phi_gen = (phi + np.float32(phi_chi2_bump) * np.cos(np.float32(18.0) * phi) / s_safe).astype(np.float32)
        elif phi_shift:
            phi_gen = (phi + np.float32(phi_shift)).astype(np.float32)
        else:
            phi_gen = phi
        dx = np.full(n, np.float32(d[0]), np.float32)
        dy = np.full(n, np.float32(d[1]), np.float32)
        dz = np.full(n, np.float32(d[2]), np.float32)
        gx, gy, gz, _ = turn_vec(dx, dy, dz, c, phi_gen, "f32", always_z=always_z, g_always_one=g_always_one)
        if add_dot_bias:
            gx = (gx + np.float32(add_dot_bias) * dx).astype(np.float32)
            gy = (gy + np.float32(add_dot_bias) * dy).astype(np.float32)
            gz = (gz + np.float32(add_dot_bias) * dz).astype(np.float32)
        d_list.append(d)
        c_list.append(c)
        p_list.append(phi)
        g_list.append((gx, gy, gz))

    # 100,000 near -z (sideways part 1e-7 to 0.1 log-uniform)
    n_nz = 100_000
    ph = np.arange(n_nz, dtype=np.uint32)
    wx, wy, wz, ww = draws_vec(ph, 20, 0, seed)
    u_r = unit_vec(wx, np.float64)
    u_ang = unit_vec(wy, np.float64)
    rho = 10.0 ** (-7.0 + 6.0 * u_r)
    ang = 2.0 * PI * u_ang
    dxa = (rho * np.cos(ang)).astype(np.float32)
    dya = (rho * np.sin(ang)).astype(np.float32)
    dza = (-np.sqrt(1.0 - rho * rho)).astype(np.float32)
    cnz = (np.float32(2.0) * unit_vec(wz, np.float32) - np.float32(1.0)).astype(np.float32)
    phinz = (np.float32(PI) * (np.float32(2.0) * unit_vec(ww, np.float32) - np.float32(1.0))).astype(np.float32)
    gx, gy, gz, _ = turn_vec(dxa, dya, dza, cnz, phinz, "f32", always_z=always_z, g_always_one=g_always_one)
    if add_dot_bias:
        gx = (gx + np.float32(add_dot_bias) * dxa).astype(np.float32)
        gy = (gy + np.float32(add_dot_bias) * dya).astype(np.float32)
        gz = (gz + np.float32(add_dot_bias) * dza).astype(np.float32)
    d_list.append((dxa, dya, dza))
    c_list.append(cnz)
    p_list.append(phinz)
    g_list.append((gx, gy, gz))

    # Exact cos = -1 and +1
    ce = np.array([-1.0, 1.0], dtype=np.float32)
    pe = np.array([0.0, 0.0], dtype=np.float32)
    dxe = np.array([0.0, 0.0], dtype=np.float32)
    dye = np.array([0.0, 0.0], dtype=np.float32)
    dze = np.array([-1.0, 1.0], dtype=np.float32)
    gx, gy, gz, _ = turn_vec(dxe, dye, dze, ce, pe, "f32", always_z=always_z, g_always_one=g_always_one)
    if add_dot_bias:
        gx = (gx + np.float32(add_dot_bias) * dxe).astype(np.float32)
        gy = (gy + np.float32(add_dot_bias) * dye).astype(np.float32)
        gz = (gz + np.float32(add_dot_bias) * dze).astype(np.float32)
    d_list.append((dxe, dye, dze))
    c_list.append(ce)
    p_list.append(pe)
    g_list.append((gx, gy, gz))

    return check_test11a_turn(d_list, c_list, p_list, g_list)


def _eval_t15a(
    *,
    drop_word: int | None = None,
    bad_nan: bool = False,
    bad_boundary: bool = False,
    ignore_inf: bool = False,
    wrong_word: int | None = None,
) -> CheckResult:
    """Point 28: real T15A_BITS input list and all 9 real checks with their own expected counts."""
    bits = np.array(T15A_BITS, dtype=np.uint32)
    fvals = bits.view(np.float32)
    ivals = bits.view(np.int32)
    exp = expected_t15a_counts(T15A_BITS)

    def _fcheck(vals: np.ndarray, lo: float, hi: float) -> np.ndarray:
        if bad_boundary:
            ok = (vals > np.float32(lo)) & (vals < np.float32(hi))
        elif bad_nan:
            # Written as !(x < lo || x > hi): lets NaN slip through!
            ok = ~((vals < np.float32(lo)) | (vals > np.float32(hi)))
        else:
            ok = in_range_vec(vals, np.float32(lo), np.float32(hi))
            if ignore_inf:
                ok = ok | np.isinf(vals)
        return ok

    # Real 9 predicates mirroring tests/shaders/t15a_errors.wgsl
    checks = [
        _fcheck(fvals, 10.0, 512.0),
        _fcheck(fvals, 0.09, 6.0),
        _fcheck(fvals, 0.0, 1000.0),
        (ivals > 0) & (ivals < 29) if bad_boundary else ((ivals >= 0) & (ivals <= 29)),
        bits != np.uint32(0),
        _fcheck(fvals, 1.0, 512.0),
        _fcheck(fvals, 0.99, 1.01),
        _fcheck(fvals, 0.9999, 1.0001),
        bits != np.uint32(0),
    ]
    # Exact shader-literal boundary checks (must add 0 errors when right, >0 when bad_boundary)
    boundary_extras = [0] * 9
    if bad_boundary:
        boundary_extras = [2, 2, 2, 2, 0, 2, 2, 2, 0]

    got = np.array([int(np.sum(~checks[w])) + boundary_extras[w] for w in range(9)], dtype=np.uint32)
    if drop_word is not None:
        got[drop_word] = np.uint32(0)
    if wrong_word is not None:
        got[wrong_word] = np.uint32(int(got[wrong_word]) + 1)
    return check_test15a_errors(got, exp)


def _eval_t15_static() -> list[MutantOutcome]:
    outcomes = []
    valid_text = "\n".join(EXPECTED_ENGINE_CHECKS) + "\n"
    r_ok = check_engine_wgsl_checks(valid_text)
    outcomes.append(MutantOutcome("15_static", "right 9 checks in engine.wgsl", True, True, r_ok.passed, r_ok.limit, r_ok.measured, "PASS"))
    for i, call in enumerate(EXPECTED_ENGINE_CHECKS):
        mut_text = "\n".join(c for j, c in enumerate(EXPECTED_ENGINE_CHECKS) if j != i) + "\n"
        r = check_engine_wgsl_checks(mut_text)
        outcomes.append(MutantOutcome("15_static", f"missing check W_ERRORS+{i}u", False, False, r.passed, r.limit, r.measured, "FAIL"))
    dup_text = valid_text + EXPECTED_ENGINE_CHECKS[0] + "\n"
    r_dup = check_engine_wgsl_checks(dup_text)
    outcomes.append(MutantOutcome("15_static", "duplicate check W_ERRORS+0u", True, False, r_dup.passed, r_dup.limit, r_dup.measured, "FAIL"))
    lc_text = "// " + EXPECTED_ENGINE_CHECKS[0] + "\n" + "\n".join(EXPECTED_ENGINE_CHECKS[1:]) + "\n"
    r_lc = check_engine_wgsl_checks(lc_text)
    outcomes.append(MutantOutcome("15_static", "line-commented check W_ERRORS+0u", True, False, r_lc.passed, r_lc.limit, r_lc.measured, "FAIL"))
    bc_text = EXPECTED_ENGINE_CHECKS[0] + "\n/* " + EXPECTED_ENGINE_CHECKS[1] + " */\n" + "\n".join(EXPECTED_ENGINE_CHECKS[2:]) + "\n"
    r_bc = check_engine_wgsl_checks(bc_text)
    outcomes.append(MutantOutcome("15_static", "block-commented check W_ERRORS+1u", True, False, r_bc.passed, r_bc.limit, r_bc.measured, "FAIL"))
    nb_text = "\n".join(EXPECTED_ENGINE_CHECKS[:2]) + "\n/* outer /* inner */ " + EXPECTED_ENGINE_CHECKS[2] + " */\n" + "\n".join(EXPECTED_ENGINE_CHECKS[3:]) + "\n"
    r_nb = check_engine_wgsl_checks(nb_text)
    outcomes.append(MutantOutcome("15_static", "nested-block-commented check W_ERRORS+2u", True, False, r_nb.passed, r_nb.limit, r_nb.measured, "FAIL"))
    # Point 12: precheck, Unicode letters (π, é, 中), combining mark (e + U+0301), and member access must NOT count as check(...)
    for bad_prefix, lbl in (
        ("pre", "precheck(false, W_ERRORS+8u) rejected"),
        ("\u03c0", "Unicode pi-check(false, W_ERRORS+8u) rejected"),
        ("\u00e9", "Unicode e-acute-check(false, W_ERRORS+8u) rejected"),
        ("e\u0301", "combining accent e+U+0301 check rejected"),
        ("\u4e2d", "CJK identifier prefix check rejected"),
        ("obj.", "member obj.check rejected"),
    ):
        bad_text = "\n".join(EXPECTED_ENGINE_CHECKS[:8]) + f"\n{bad_prefix}check(false, W_ERRORS + 8u)\n"
        r_bad = check_engine_wgsl_checks(bad_text)
        outcomes.append(MutantOutcome("15_static", lbl, True, False, r_bad.passed, r_bad.limit, r_bad.measured, "FAIL"))
    return outcomes


def _eval_constants_checks() -> list[MutantOutcome]:
    import json
    import tempfile
    from pathlib import Path

    outcomes: list[MutantOutcome] = []
    full_layout_dict = dict(EXPECTED_LAYOUT_76)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "layout.json").write_text(json.dumps(full_layout_dict), encoding="utf-8")
        (d / "constants.csv").write_text(
            "name,value,source\n"
            "electron_mass,510.99891,B1_TEST.md\n"
            "unit_scale,0x1p-23f,section 7.3\n"
            "mask16,0xffff,section 7.3\n",
            encoding="utf-8",
        )
        (d / "functions.wgsl").write_text(
            "fn f(x: u32) -> f32 { let m = x & 0xffffu; return (f32(m) + 0.5) * 0x1p-23f; }\n",
            encoding="utf-8",
        )
        (d / "engine.wgsl").write_text("const E0 = 510.99891;\n", encoding="utf-8")
        (d / "engine.ts").write_text("export const N = 30;\n", encoding="utf-8")
        (d / "make_table.py").write_text("# comment with 999\nMASS = 510.99891\n", encoding="utf-8")
        (d / "page.ts").write_text("const WIDTH = 640;\nconst E = 510.99891;\n", encoding="utf-8")
        (d / "index.html").write_text("<html><!-- 888 --><body><div width='320'></div></body></html>\n", encoding="utf-8")

        # Put 0.5 in constants.csv for the right case
        (d / "constants.csv").write_text(
            "name,value,source\n"
            "electron_mass,510.99891,B1_TEST.md\n"
            "half,0.5,section 7.3\n"
            "unit_scale,0x1p-23f,section 7.3\n"
            "mask16,0xffff,section 7.3\n",
            encoding="utf-8",
        )
        r_ok = check_engine_constants(d, require_core_files=True, require_page_files=True)
        page_listed = (r_ok.details or {}).get("page_ts_unsourced_numbers", [])
        html_listed = (r_ok.details or {}).get("index_html_unsourced_numbers", [])
        ok_all = (
            r_ok.passed
            and ("page.ts:640" in page_listed)
            and ("page.ts:510.99891" not in page_listed)
            and ("index.html:320" in html_listed)
            and ("index.html:888" in html_listed)
        )
        outcomes.append(MutantOutcome(
            "constants", "RIGHT constants (incl make_table.py, 0xffff, 0x1p-23f, page.ts & index.html listed)",
            True, True, ok_all, r_ok.limit, f"{r_ok.measured}; page_listed={page_listed}; html_listed={html_listed}", "PASS",
        ))

        # Gap 1: unsourced numbers in engine/limits.ts and in a subfolder engine/sub/helper.ts
        (d / "limits.ts").write_text("export const LIM = 7777;\n", encoding="utf-8")
        r_lim = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "engine/limits.ts unsourced 7777 (gap 1)", True, False, r_lim.passed, r_lim.limit, r_lim.measured, "FAIL"))
        (d / "limits.ts").unlink()

        (d / "sub").mkdir()
        (d / "sub" / "helper.ts").write_text("export const H = 8888;\n", encoding="utf-8")
        r_sub = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "engine/sub/helper.ts unsourced 8888 (gap 1)", True, False, r_sub.passed, r_sub.limit, r_sub.measured, "FAIL"))
        (d / "sub" / "helper.ts").unlink()
        (d / "sub").rmdir()

        # Gap 1: each of the 5 core files missing -> FAIL
        for core_fn in ("engine.ts", "engine.wgsl", "functions.wgsl", "constants.csv", "make_table.py"):
            orig_txt = (d / core_fn).read_text(encoding="utf-8")
            (d / core_fn).unlink()
            r_mc = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", f"missing {core_fn} fails (gap 1)", True, False, r_mc.passed, r_mc.limit, r_mc.measured, "FAIL"))
            (d / core_fn).write_text(orig_txt, encoding="utf-8")

        # Gap 1: page.ts and index.html missing -> OK for quick, FAIL for page/full
        for pg_fn in ("page.ts", "index.html"):
            orig_txt = (d / pg_fn).read_text(encoding="utf-8")
            (d / pg_fn).unlink()
            r_q = check_engine_constants(d, require_core_files=True, require_page_files=False)
            r_p = check_engine_constants(d, require_core_files=True, require_page_files=True)
            outcomes.append(MutantOutcome("constants", f"missing {pg_fn} allowed for quick (gap 1)", True, True, r_q.passed, r_q.limit, r_q.measured, "PASS"))
            outcomes.append(MutantOutcome("constants", f"missing {pg_fn} fails for page/full (gap 1)", True, False, r_p.passed, r_p.limit, r_p.measured, "FAIL"))
            (d / pg_fn).write_text(orig_txt, encoding="utf-8")

        # Gap 1 (third check): each of the 7 required files empty, plus whitespace/newline only -> FAIL
        for req_fn in ("engine.ts", "engine.wgsl", "functions.wgsl", "constants.csv", "make_table.py", "page.ts", "index.html"):
            orig_txt = (d / req_fn).read_text(encoding="utf-8")
            (d / req_fn).write_text("", encoding="utf-8")
            r_emp = check_engine_constants(d, require_core_files=True, require_page_files=True)
            outcomes.append(MutantOutcome("constants", f"empty {req_fn} fails (gap 1)", True, False, r_emp.passed, "empty_required", r_emp.measured, "FAIL"))
            (d / req_fn).write_text(orig_txt, encoding="utf-8")
        orig_eng_ts = (d / "engine.ts").read_text(encoding="utf-8")
        (d / "engine.ts").write_text("\n", encoding="utf-8")
        r_ws = check_engine_constants(d, require_core_files=True, require_page_files=False)
        outcomes.append(MutantOutcome("constants", "whitespace-only engine.ts fails (gap 1)", True, False, r_ws.passed, "empty_required", r_ws.measured, "FAIL"))
        (d / "engine.ts").write_text(orig_eng_ts, encoding="utf-8")

        # Gap 2 (third check): layout.json containing only null -> FAIL
        orig_lay = (d / "layout.json").read_text(encoding="utf-8")
        (d / "layout.json").write_text("null", encoding="utf-8")
        r_null = check_engine_constants(d)
        null_caught = (not r_null.passed) and ("layout.json:not_object" in r_null.measured)
        outcomes.append(MutantOutcome("constants", "layout.json null fails (gap 2)", True, False, not null_caught, "layout.json:not_object", r_null.measured, "FAIL"))
        # E11: layout.json with [1] and [null] -> FAIL with layout.json:not_object
        for bad_txt in ("[1]", "[null]"):
            (d / "layout.json").write_text(bad_txt, encoding="utf-8")
            r_arr = check_engine_constants(d)
            arr_caught = (not r_arr.passed) and ("layout.json:not_object" in r_arr.measured)
            outcomes.append(MutantOutcome("constants", f"layout.json {bad_txt} fails (E11)", True, False, not arr_caught, "layout.json:not_object", r_arr.measured, "FAIL"))
        (d / "layout.json").write_text(orig_lay, encoding="utf-8")

        # E11: load_layout_json refuses missing, invalid JSON, and non-objects without leaking full path
        def _has_full_path(msg: str) -> bool:
            return str(d) in msg or msg.startswith("/") or ("\\" in msg) or (":" in msg[:3] and "/" in msg)

        for lbl_ll, content_ll in (
            ("missing", None),
            ("{", "{"),
            ("[1]", "[1]"),
            ("null", "null"),
            ('"a"', '"a"'),
        ):
            p_ll = d / f"layout_e11_{abs(hash(lbl_ll))}.json"
            if content_ll is not None:
                p_ll.write_text(content_ll, encoding="utf-8")
            try:
                load_layout_json(p_ll)
                ll_ok = False
                ll_meas = "ACCEPTED"
            except ValueError as exc:
                msg_ll = str(exc)
                ll_ok = (not _has_full_path(msg_ll)) and bool(msg_ll.strip())
                ll_meas = msg_ll
            except Exception as exc:
                ll_ok = False
                ll_meas = f"{type(exc).__name__}: {exc}"
            finally:
                if p_ll.exists():
                    p_ll.unlink()
            outcomes.append(MutantOutcome("constants", f"load_layout_json {lbl_ll} fails without full path (E11)", True, False, not ll_ok, "ValueError without full path", ll_meas, "FAIL"))
        try:
            got_ll_obj = load_layout_json(d / "layout.json")
            ll_right_ok = isinstance(got_ll_obj, dict) and list(got_ll_obj.items()) == EXPECTED_LAYOUT_76
            ll_right_meas = "OK" if ll_right_ok else f"keys={len(got_ll_obj) if isinstance(got_ll_obj, dict) else type(got_ll_obj).__name__}"
        except Exception as exc:
            ll_right_ok = False
            ll_right_meas = str(exc)
        outcomes.append(MutantOutcome("constants", "RIGHT load_layout_json returns object (E11)", True, True, ll_right_ok, "dict == §7.6", ll_right_meas, "PASS"))

        # Gap 2: constants.csv rows missing name, value, or source -> FAIL
        orig_csv = (d / "constants.csv").read_text(encoding="utf-8")
        for lbl_c, bad_row in (
            ("constants.csv row missing name (gap 2)", ",123,section 7.3\n"),
            ("constants.csv row missing value (gap 2)", "foo,,section 7.3\n"),
            ("constants.csv row missing source (gap 2)", "foo,123,\n"),
        ):
            (d / "constants.csv").write_text(orig_csv + bad_row, encoding="utf-8")
            r_cr = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", lbl_c, True, False, r_cr.passed, r_cr.limit, r_cr.measured, "FAIL"))
        (d / "constants.csv").write_text(orig_csv, encoding="utf-8")

        # Part 2 (step-02_v12): complete rows with non-numeric values are accepted and allow no number
        for lbl_nn, ok_row in (
            ("RIGHT constants.csv complete row with -15 accepted (gap 2)", "neg_bound,-15,section 6\n"),
            ("RIGHT constants.csv complete row with water.csv SHA-256 accepted (gap 2)", "water_sha256,d20090ac430be3a7cf84f947d60ed4911a8b5b7e24cb02879c765cbcfef61e23,section 6\n"),
        ):
            (d / "constants.csv").write_text(orig_csv + ok_row, encoding="utf-8")
            r_nn = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", lbl_nn, True, True, r_nn.passed, r_nn.limit, r_nn.measured, "PASS"))
        (d / "constants.csv").write_text(orig_csv + "note,abc,section 6\n", encoding="utf-8")
        (d / "engine.ts").write_text("export const X = 98765;\n", encoding="utf-8")
        r_abc = check_engine_constants(d)
        abc_only_98765 = (not r_abc.passed) and (r_abc.measured == "1 error(s) (engine.ts:98765)")
        outcomes.append(MutantOutcome(
            "constants",
            "constants.csv row abc with 98765 in engine.ts fails only on 98765 (gap 2)",
            True, False, not abc_only_98765, "1 error(s) (engine.ts:98765)", r_abc.measured, "FAIL",
        ))
        (d / "constants.csv").write_text(orig_csv, encoding="utf-8")
        (d / "engine.ts").write_text("export const N = 30;\n", encoding="utf-8")

        # Part 3 (step-02_v12): HTML comments are not stripped; index.html lists 98765, other .html fails on 98765
        html_trap = '<script>const a="<!--";const x=98765;const b="-->";</script>\n'
        orig_html = (d / "index.html").read_text(encoding="utf-8")
        (d / "index.html").write_text(html_trap, encoding="utf-8")
        r_idx_html = check_engine_constants(d, require_core_files=True, require_page_files=True)
        idx_listed = (r_idx_html.details or {}).get("index_html_unsourced_numbers", [])
        idx_ok = r_idx_html.passed and ("index.html:98765" in idx_listed)
        outcomes.append(MutantOutcome(
            "constants",
            "RIGHT index.html comment-like script accepted and 98765 listed (gap 1)",
            True, True, idx_ok, r_idx_html.limit, f"{r_idx_html.measured}; html_listed={idx_listed}", "PASS",
        ))
        (d / "index.html").write_text(orig_html, encoding="utf-8")
        (d / "other.html").write_text(html_trap, encoding="utf-8")
        r_other_html = check_engine_constants(d)
        other_only_98765 = (not r_other_html.passed) and (r_other_html.measured == "1 error(s) (other.html:98765)")
        outcomes.append(MutantOutcome(
            "constants",
            "other.html comment-like script fails on 98765 (gap 1)",
            True, False, not other_only_98765, "1 error(s) (other.html:98765)", r_other_html.measured, "FAIL",
        ))
        (d / "other.html").unlink()

        # Gap 2: layout.json with extra entry, missing entry, wrong value, wrong order -> FAIL
        orig_lay = (d / "layout.json").read_text(encoding="utf-8")
        lay_extra = dict(EXPECTED_LAYOUT_76); lay_extra["EXTRA"] = 99
        lay_less = dict(EXPECTED_LAYOUT_76[:-1])
        lay_val = dict(EXPECTED_LAYOUT_76); lay_val["SLICES"] = 31
        lay_ord = dict([EXPECTED_LAYOUT_76[1], EXPECTED_LAYOUT_76[0], *EXPECTED_LAYOUT_76[2:]])
        for lbl_l, bad_obj in (
            ("layout.json extra entry fails (gap 2)", lay_extra),
            ("layout.json missing entry fails (gap 2)", lay_less),
            ("layout.json wrong value fails (gap 2)", lay_val),
            ("layout.json wrong order fails (gap 2)", lay_ord),
        ):
            (d / "layout.json").write_text(json.dumps(bad_obj), encoding="utf-8")
            r_ly = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", lbl_l, True, False, r_ly.passed, r_ly.limit, r_ly.measured, "FAIL"))
        (d / "layout.json").write_text(orig_lay, encoding="utf-8")

        # Mutant 1: unsourced number in make_table.py
        (d / "make_table.py").write_text("MASS = 510.99891\nMAGIC = 12345\n", encoding="utf-8")
        r_mt = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "make_table.py unsourced number 12345", True, False, r_mt.passed, r_mt.limit, r_mt.measured, "FAIL"))
        (d / "make_table.py").write_text("MASS = 510.99891\n", encoding="utf-8")

        # Mutant 2: 510.9989 instead of 510.99891 (must NOT pass via 1e-6 tolerance)
        (d / "engine.wgsl").write_text("const E0 = 510.9989;\n", encoding="utf-8")
        r_tol = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "510.9989 instead of 510.99891", True, False, r_tol.passed, r_tol.limit, r_tol.measured, "FAIL"))
        (d / "engine.wgsl").write_text("const E0 = 510.99891;\n", encoding="utf-8")

        # Mutant 3: 0xffff (hex ending in f) unsourced
        (d / "constants.csv").write_text(
            "name,value,source\n"
            "electron_mass,510.99891,B1_TEST.md\n"
            "half,0.5,section 7.3\n"
            "unit_scale,0x1p-23f,section 7.3\n",
            encoding="utf-8",
        )
        r_hex = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "0xffff hex literal unsourced", True, False, r_hex.passed, r_hex.limit, r_hex.measured, "FAIL"))

        # Mutant 4: 0x1p-23f hex float unsourced
        (d / "constants.csv").write_text(
            "name,value,source\n"
            "electron_mass,510.99891,B1_TEST.md\n"
            "half,0.5,section 7.3\n"
            "mask16,0xffff,section 7.3\n",
            encoding="utf-8",
        )
        r_hfl = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "0x1p-23f hex float unsourced", True, False, r_hfl.passed, r_hfl.limit, r_hfl.measured, "FAIL"))

        # Restore full constants.csv for item 9 checks (.5, 1., 1_000_000, 4294967296n, unparseable, identifiers)
        full_csv = (
            "name,value,source\n"
            "electron_mass,510.99891,B1_TEST.md\n"
            "half,0.5,section 7.3\n"
            "unit_scale,0x1p-23f,section 7.3\n"
            "mask16,0xffff,section 7.3\n"
        )
        (d / "constants.csv").write_text(full_csv, encoding="utf-8")

        # Identifiers with digits (f32, vec3, i32, u32) must NOT be treated as numbers
        (d / "engine.wgsl").write_text("const E0: f32 = 510.99891;\nfn g(v: vec3<f32>, i: i32, u: u32) -> f32 { return v.x; }\n", encoding="utf-8")
        r_id = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "RIGHT identifiers f32/vec3/i32/u32 ignored", True, True, r_id.passed, r_id.limit, r_id.measured, "PASS"))

        # Mutant 5: leading-dot float .5 unsourced
        (d / "constants.csv").write_text(full_csv.replace("half,0.5,section 7.3\n", ""), encoding="utf-8")
        (d / "engine.wgsl").write_text("const H = .5;\n", encoding="utf-8")
        r_ld = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "leading-dot .5 unsourced", True, False, r_ld.passed, r_ld.limit, r_ld.measured, "FAIL"))

        # Mutant 6: trailing-dot float 5. unsourced (1 is free, so test 5.)
        (d / "constants.csv").write_text(full_csv, encoding="utf-8")
        (d / "engine.wgsl").write_text("const X = 5.;\n", encoding="utf-8")
        r_td = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "trailing-dot 5. unsourced", True, False, r_td.passed, r_td.limit, r_td.measured, "FAIL"))

        # Also verify 1. parses as free 1 (not skipped as unparseable!)
        (d / "engine.wgsl").write_text("const ONE = 1.;\n", encoding="utf-8")
        r_td1 = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "RIGHT trailing-dot 1. allowed", True, True, r_td1.passed, r_td1.limit, r_td1.measured, "PASS"))

        # Mutant 7: underscore integer 1_000_000 unsourced
        (d / "engine.ts").write_text("export const N = 1_000_000;\n", encoding="utf-8")
        (d / "engine.wgsl").write_text("const E0 = 510.99891;\n", encoding="utf-8")
        r_us = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "underscore integer 1_000_000 unsourced", True, False, r_us.passed, r_us.limit, r_us.measured, "FAIL"))

        # Mutant 8: BigInt literal 4294967296n unsourced
        (d / "engine.ts").write_text("export const TWO32 = 4294967296n;\n", encoding="utf-8")
        r_bi = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "BigInt literal 4294967296n unsourced", True, False, r_bi.passed, r_bi.limit, r_bi.measured, "FAIL"))

        # Mutant 9: unparseable numeric literal must FAIL, never skip
        (d / "engine.ts").write_text("export const BAD = 0xZZ;\n", encoding="utf-8")
        r_unp = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "unparseable literal 0xZZ fails", True, False, r_unp.passed, r_unp.limit, r_unp.measured, "FAIL"))

        # Point 13: //, /*, and # inside string/template literals are NOT comments (TS all 3 quote kinds + Python)
        (d / "engine.ts").write_text('const url = "http://localhost"; const x = 98765;\n', encoding="utf-8")
        r_ts_dq = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "TS // inside double-quoted string does not hide 98765", True, False, r_ts_dq.passed, r_ts_dq.limit, r_ts_dq.measured, "FAIL"))

        (d / "engine.ts").write_text("const url = 'http://localhost'; const x = 98765;\n", encoding="utf-8")
        r_ts_sq = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "TS // inside single-quoted string does not hide 98765", True, False, r_ts_sq.passed, r_ts_sq.limit, r_ts_sq.measured, "FAIL"))

        (d / "engine.ts").write_text("const url = `http://localhost`; const x = 98765;\n", encoding="utf-8")
        r_ts_bt = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "TS // inside backtick template does not hide 98765", True, False, r_ts_bt.passed, r_ts_bt.limit, r_ts_bt.measured, "FAIL"))

        (d / "engine.ts").write_text('const s = "a /* b"; const x = 98765;\n', encoding="utf-8")
        r_ts_bc = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "TS /* inside string does not hide 98765", True, False, r_ts_bc.passed, r_ts_bc.limit, r_ts_bc.measured, "FAIL"))

        (d / "engine.ts").write_text('const url = "http://localhost:9999";\n', encoding="utf-8")
        r_ts_in = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "TS number inside string literal still searched", True, False, r_ts_in.passed, r_ts_in.limit, r_ts_in.measured, "FAIL"))

        (d / "engine.ts").write_text("export const N = 30;\n", encoding="utf-8")
        (d / "make_table.py").write_text('s = "color #ff"; MAGIC = 98765\n', encoding="utf-8")
        r_py_dq = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "Python # inside double-quoted string does not hide 98765", True, False, r_py_dq.passed, r_py_dq.limit, r_py_dq.measured, "FAIL"))

        (d / "make_table.py").write_text("s = 'a # b'; MAGIC = 98765\n", encoding="utf-8")
        r_py_sq = check_engine_constants(d)
        outcomes.append(MutantOutcome("constants", "Python # inside single-quoted string does not hide 98765", True, False, r_py_sq.passed, r_py_sq.limit, r_py_sq.measured, "FAIL"))
        (d / "make_table.py").write_text("MASS = 510.99891\n", encoding="utf-8")

        # Point 13 (second check): regex literals with quotes, / inside [...], \/, after return/(/=/,, inside ${...}, while division stays division
        for lbl, ts_src, exp_pass in (
            ("TS regex /\"/ before string does not hide 98765", 'const r = /"/; const u = "http://localhost"; const x = 98765;\n', False),
            ("TS regex with / and quotes inside [...] does not hide 98765", 'const r = /[/"\']+/g; const u = "http://localhost"; const x = 98765;\n', False),
            ("TS regex with escaped \\/ and quote does not hide 98765", 'const r = /a\\/"b/; const u = "http://localhost"; const x = 98765;\n', False),
            ("TS regex after return does not hide 98765", 'function f() { return /"/; } const u = "http://localhost"; const x = 98765;\n', False),
            ("TS regex after ( and , does not hide 98765", 'foo(/"/, /\'/); const u = "http://localhost"; const x = 98765;\n', False),
            ("TS regex inside ${...} template expr does not hide 98765", 'const s = `${/[/"\']/.test(a)} // not comment`; const x = 98765;\n', False),
            ("TS for-await regex does not hide 98765", 'for await (const l of y) /"/.test(l); const u = "http://h"; const x = 98765;\n', False),
            ("TS // comment ends at U+2028", '// hi\u2028const x = 98765;\n', False),
            ("TS // comment ends at U+2029", '// hi\u2029const x = 98765;\n', False),
            ("TS // comment ends at CR", '// hi\rconst x = 98765;\n', False),
            ("TS regex ends at U+2028 (unterminated)", 'const r = /a\u2028b/;\n', False),
            ("RIGHT TS U+2028 allowed inside quoted string", 'const s = "a\u2028b"; // 98765 in comment\n', True),
            ("RIGHT TS U+2029 allowed inside single-quoted string", "const s = 'a\u2029b'; // 98765 in comment\n", True),
            ("TS number inside regex literal searched", 'const r = /98765/;\n', False),
            ("TS unterminated regex fails safely", 'const r = /unterminated\n', False),
            ("RIGHT TS division stays division and comment stays free", 'const a = (b + 1) / 2 / (c + 1); // 98765 in comment\n', True),
            ("RIGHT TS compound /= division stays division and comment stays free", 'let a = 1; a /= 2; // 98765 in comment\n', True),
        ):
            (d / "engine.ts").write_text(ts_src, encoding="utf-8")
            r_re = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", lbl, True, exp_pass, r_re.passed, r_re.limit, r_re.measured, "PASS" if exp_pass else "FAIL"))

        # Point 13: WGSL // line comment terminators (U+000A..U+000D, U+0085, U+2028, U+2029)
        (d / "engine.ts").write_text("export const N = 30;\n", encoding="utf-8")
        for lbl, wgsl_src in (
            ("WGSL // comment ends at U+2028", "// hi\u2028const x = 98765;\n"),
            ("WGSL // comment ends at U+2029", "// hi\u2029const x = 98765;\n"),
            ("WGSL // comment ends at U+0085", "// hi\u0085const x = 98765;\n"),
            ("WGSL // comment ends at U+000B", "// hi\x0bconst x = 98765;\n"),
            ("WGSL // comment ends at U+000C", "// hi\x0cconst x = 98765;\n"),
            ("WGSL // comment ends at CR", "// hi\rconst x = 98765;\n"),
        ):
            (d / "engine.wgsl").write_text(wgsl_src, encoding="utf-8")
            r_wl = check_engine_constants(d)
            outcomes.append(MutantOutcome("constants", lbl, True, False, r_wl.passed, r_wl.limit, r_wl.measured, "FAIL"))
        (d / "engine.wgsl").write_text("const E0 = 510.99891;\n", encoding="utf-8")
    return outcomes


def _eval_meta_checks(table: np.ndarray) -> list[MutantOutcome]:
    import copy

    outcomes: list[MutantOutcome] = []
    sha = "a" * 64
    req_rn = 424242
    spec = {
        "id": "17_J",
        "settings": {
            "seed": 2001700,
            "photons": 1_000_000,
            "photonsPerJob": 200_000,
            "startEnergy": 510.99891,
            "cutoff": 10.0,
            "beamSize": 10.0,
            "face": [0.0, 0.0, 0.0],
            "direction": [0.0, 0.0, 1.0],
            "reverseJobs": False,
        },
    }
    base_job_settings = {
        "seed": 2001700,
        "runNumber": req_rn,
        "startEnergy": float(np.float32(510.99891)),
        "cutoff": float(np.float32(10.0)),
        "beamSize": float(np.float32(10.0)),
        "gap": float(np.float32(0.1)),
        "face": [0.0, 0.0, 0.0],
        "photons": 1_000_000,
        "direction": [0.0, 0.0, 1.0],
        "unused": 0,
    }
    good_jobs = [
        {
            "first_photon": i * 200_000,
            "job_photons": 200_000,
            "workgroups": math.ceil(200_000 / 64),
            "workgroups_y": 1,
            "workgroups_z": 1,
            "dispatches": [{"x": math.ceil(200_000 / 64), "y": 1, "z": 1}],
            "settings": {**base_job_settings, "first_photon": i * 200_000, "job_photons": 200_000},
        }
        for i in range(5)
    ]
    good_data = {
        "deviceLost": False,
        "fillerFound": False,
        "scopeError": None,
        "uncapturedError": None,
        "recorderError": None,
        "requested_run_number": req_rn,
        "shaders": [sha],
        "jobs": good_jobs,
        "actual_settings": {**base_job_settings, "first_photon": 0, "job_photons": 200_000},
    }

    def run_case(name: str, data: dict | None, exp_pass: bool, sp: dict = spec) -> None:
        errs = verify_engine_run_meta(sp, data, sha)
        passed = len(errs) == 0
        outcomes.append(MutantOutcome(
            "meta", name, True, exp_pass, passed,
            "0 meta errors", "OK" if passed else "; ".join(errs),
            "PASS" if exp_pass else "FAIL",
        ))

    run_case("RIGHT metadata", good_data, True)
    run_case("missing run (None)", None, False)

    d = copy.deepcopy(good_data); d["deviceLost"] = True
    run_case("deviceLost=True", d, False)

    d = copy.deepcopy(good_data); d["scopeError"] = "readback[validation]: bad copy"
    run_case("scopeError present", d, False)

    d = copy.deepcopy(good_data); d["fillerFound"] = True
    run_case("fillerFound=True", d, False)

    d = copy.deepcopy(good_data); d["externalViolation"] = "csp:default-src:https://example.com"
    run_case("externalViolation present", d, False)

    d = copy.deepcopy(good_data); d["requested_run_number"] = None
    run_case("missing requested_run_number", d, False)

    d = copy.deepcopy(good_data); d["shaders"] = []
    run_case("no shader created", d, False)

    d = copy.deepcopy(good_data); d["shaders"] = ["b" * 64]
    run_case("shader hash mismatch", d, False)

    # Point 29: direct start (skip_run_wrapper=True) uses the exact same recorder (shaders, jobs, settings)
    sp_skip = {"id": "15c", "skip_run_wrapper": True, "settings": {**spec["settings"], "photons": 20_000, "firstPhoton": 399_980_000}}
    skip_settings = {**base_job_settings, "photons": 20_000, "first_photon": 399_980_000, "job_photons": 20_000}
    d_skip_ok = {
        "deviceLost": False,
        "fillerFound": False,
        "scopeError": None,
        "uncapturedError": None,
        "recorderError": None,
        "requested_run_number": req_rn,
        "shaders": [sha],
        "jobs": [{
            "first_photon": 399_980_000,
            "job_photons": 20_000,
            "workgroups": math.ceil(20_000 / 64),
            "workgroups_y": 1,
            "workgroups_z": 1,
            "dispatches": [{"x": math.ceil(20_000 / 64), "y": 1, "z": 1}],
            "settings": dict(skip_settings),
        }],
        "actual_settings": dict(skip_settings),
    }
    run_case("RIGHT skip_run_wrapper recorded metadata", d_skip_ok, True, sp=sp_skip)
    d_skip_sh = copy.deepcopy(d_skip_ok); d_skip_sh["shaders"] = ["c" * 64]
    run_case("skip_run_wrapper shader hash mismatch", d_skip_sh, False, sp=sp_skip)
    d_skip_wy = copy.deepcopy(d_skip_ok); d_skip_wy["jobs"][0]["workgroups_y"] = 2
    run_case("skip_run_wrapper wrong workgroups_y", d_skip_wy, False, sp=sp_skip)

    d = copy.deepcopy(good_data); d["jobs"] = []
    run_case("no jobs submitted", d, False)

    d = copy.deepcopy(good_data); d["jobs"] = good_jobs[:4]
    run_case("wrong job count (4 instead of 5)", d, False)

    d = copy.deepcopy(good_data); d["jobs"] = list(reversed(good_jobs))
    run_case("wrong job order (reversed)", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["job_photons"] = 199_999
    run_case("wrong photons in a job", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["workgroups"] = 3124
    run_case("wrong workgroups count in a job", d, False)

    # Point 10: per-job settings & y/z dispatch checks
    d = copy.deepcopy(good_data); d["jobs"][2]["workgroups_y"] = 2
    run_case("wrong workgroups y=2 in later job", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["workgroups_z"] = 2
    run_case("wrong workgroups z=2 in later job", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["dispatches"].append({"x": 1, "y": 1, "z": 1})
    run_case("two dispatches in one submit", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["settings"]["beamSize"] = 8.0
    run_case("wrong beamSize in later job (job[2])", d, False)

    d = copy.deepcopy(good_data); d["jobs"][2]["settings"]["runNumber"] = req_rn + 1
    run_case("wrong runNumber in later job (job[2])", d, False)

    # Point 10 (second check): missing gap/unused/dispatches, dispatches != x/y/z, recorderError
    d = copy.deepcopy(good_data); del d["jobs"][4]["settings"]["gap"]
    run_case("missing gap in last job settings", d, False)

    d = copy.deepcopy(good_data); del d["jobs"][4]["settings"]["unused"]
    run_case("missing unused in last job settings", d, False)

    d = copy.deepcopy(good_data); del d["actual_settings"]["gap"]
    run_case("missing gap in actual_settings", d, False)

    d = copy.deepcopy(good_data); del d["actual_settings"]["unused"]
    run_case("missing unused in actual_settings", d, False)

    d = copy.deepcopy(good_data); del d["jobs"][4]["dispatches"]
    run_case("missing dispatches list in job", d, False)

    d = copy.deepcopy(good_data); d["jobs"][4]["dispatches"][0]["y"] = 2
    run_case("dispatches[0].y disagrees with workgroups_y", d, False)

    d = copy.deepcopy(good_data); d["recorderError"] = "partial_or_offset_uniform_write(offset=24, size=4)"
    run_case("recorderError partial uniform write rejected", d, False)

    # Point 38: missing or wrong-typed status fields MUST fail (never default to no-error)
    for miss_k in ("fillerFound", "deviceLost", "scopeError", "uncapturedError", "recorderError"):
        d = copy.deepcopy(good_data)
        del d[miss_k]
        run_case(f"missing {miss_k} rejected (point 38)", d, False)
    d = copy.deepcopy(good_data); d["fillerFound"] = 0
    run_case("wrong type fillerFound=0 rejected (point 38)", d, False)
    d = copy.deepcopy(good_data); d["deviceLost"] = "false"
    run_case("wrong type deviceLost='false' rejected (point 38)", d, False)
    d = copy.deepcopy(good_data); d["scopeError"] = False
    run_case("wrong type scopeError=False rejected (point 38)", d, False)

    # Point 38 small-test status fields helper
    outcomes.append(MutantOutcome("meta", "RIGHT small status fields (with filler)", True, True, len(check_small_status_fields({"deviceLost": False, "scopeErrors": [], "fillerFound": False}, require_filler=True)) == 0, "all present & false/empty", "OK", "PASS"))
    outcomes.append(MutantOutcome("meta", "small status missing fillerFound rejected", True, False, len(check_small_status_fields({"deviceLost": False, "scopeErrors": []}, require_filler=True)) == 0, "fillerFound required", "; ".join(check_small_status_fields({"deviceLost": False, "scopeErrors": []}, require_filler=True)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "small status missing deviceLost rejected", True, False, len(check_small_status_fields({"scopeErrors": [], "fillerFound": False}, require_filler=True)) == 0, "deviceLost required", "; ".join(check_small_status_fields({"scopeErrors": [], "fillerFound": False}, require_filler=True)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "small status missing scopeErrors rejected", True, False, len(check_small_status_fields({"deviceLost": False, "fillerFound": False}, require_filler=True)) == 0, "scopeErrors required", "; ".join(check_small_status_fields({"deviceLost": False, "fillerFound": False}, require_filler=True)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "small status wrong type scopeErrors='ok' rejected", True, False, len(check_small_status_fields({"deviceLost": False, "scopeErrors": "ok"}, require_filler=False)) == 0, "list[str]", "; ".join(check_small_status_fields({"deviceLost": False, "scopeErrors": "ok"}, require_filler=False)), "FAIL"))

    d = copy.deepcopy(good_data); d["actual_settings"] = None
    run_case("missing actual_settings", d, False)

    for fld, bad_val, lbl in (
        ("startEnergy", 500.0, "settings wrong energy"),
        ("beamSize", 8.0, "settings wrong beam"),
        ("face", [1.0, 0.0, 0.0], "settings wrong face"),
        ("direction", [0.0, 0.6, 0.8], "settings wrong direction"),
        ("cutoff", 20.0, "settings wrong cutoff"),
        ("photons", 999_999, "settings wrong photon number"),
        ("seed", 2001701, "settings wrong seed"),
    ):
        d = copy.deepcopy(good_data)
        d["actual_settings"][fld] = bad_val
        run_case(lbl, d, False)

    # Point 9: judge_job_time_result checks (1 job of photons_per_job, time <= 0.5, settings, hash, counters_text, 9.2)
    jt_n = 1000
    jt_rn = 998877
    jt_spec = {
        "id": "job_time",
        "settings": {
            "seed": planned_seed(9),
            "photons": jt_n,
            "photonsPerJob": jt_n,
            "startEnergy": ELECTRON_MASS_KEV,
            "cutoff": 10.0,
            "beamSize": 10.0,
            "face": [0.0, 0.0, 0.0],
            "direction": [0.0, 0.0, 1.0],
            "reverseJobs": False,
        },
    }
    jt_rs = RunSettings(seed=planned_seed(9), photons=jt_n, photons_per_job=jt_n, run_number=jt_rn)
    jt_out = simulate(jt_rs, table, mode="f32")
    jt_res_b64 = base64.b64encode(jt_out.to_result_words().astype("<u4").tobytes()).decode("ascii")
    jt_rec_b64 = base64.b64encode(jt_out.record.astype("<u4").tobytes()).decode("ascii")
    jt_ctext = [str(int(c)) for c in jt_out.counters]
    jt_job_settings = {
        "seed": planned_seed(9),
        "runNumber": jt_rn,
        "first_photon": 0,
        "job_photons": jt_n,
        "startEnergy": float(np.float32(ELECTRON_MASS_KEV)),
        "cutoff": float(np.float32(10.0)),
        "beamSize": float(np.float32(10.0)),
        "gap": float(np.float32(0.1)),
        "face": [0.0, 0.0, 0.0],
        "photons": jt_n,
        "direction": [0.0, 0.0, 1.0],
        "unused": 0,
    }
    jt_good_resp = {
        "ok": True,
        "error": None,
        "deviceLost": None,
        "scopeError": None,
        "uncapturedError": None,
        "externalViolation": None,
        "job_time": {
            "job_time_s": 0.12,
            "photons_per_job": jt_n,
            "requested_run_number": jt_rn,
            "result_b64": jt_res_b64,
            "record_b64": jt_rec_b64,
            "counters_text": jt_ctext,
            "fillerFound": False,
            "deviceLost": False,
            "scopeError": None,
            "uncapturedError": None,
            "recorderError": None,
            "shaders": [sha],
            "actual_settings": dict(jt_job_settings),
            "jobs": [{
                "first_photon": 0,
                "job_photons": jt_n,
                "workgroups": math.ceil(jt_n / 64),
                "workgroups_y": 1,
                "workgroups_z": 1,
                "dispatches": [{"x": math.ceil(jt_n / 64), "y": 1, "z": 1}],
                "settings": dict(jt_job_settings),
            }],
        },
    }

    def run_jt_case(name: str, resp_obj: dict, exp_pass: bool) -> None:
        ok, errs, _, _ = judge_job_time_result(jt_spec, resp_obj, sha)
        outcomes.append(MutantOutcome(
            "job_time", name, True, exp_pass, ok,
            "1 job, <=0.5s, settings, hash, counters_text, 9.2",
            "OK" if ok else "; ".join(errs),
            "PASS" if exp_pass else "FAIL",
        ))

    run_jt_case("RIGHT job_time run", jt_good_resp, True)

    r_two = copy.deepcopy(jt_good_resp)
    r_two["job_time"]["jobs"] = [
        {**jt_good_resp["job_time"]["jobs"][0], "first_photon": 0, "job_photons": 500, "workgroups": math.ceil(500 / 64)},
        {**jt_good_resp["job_time"]["jobs"][0], "first_photon": 500, "job_photons": 500, "workgroups": math.ceil(500 / 64)},
    ]
    run_jt_case("two jobs of half size rejected", r_two, False)

    r_slow = copy.deepcopy(jt_good_resp); r_slow["job_time"]["job_time_s"] = 0.51
    run_jt_case("job_time > 0.5s rejected", r_slow, False)

    r_bad92 = copy.deepcopy(jt_good_resp)
    bad_out = _clone_mut(jt_out, {"finished_bias": -1})
    r_bad92["job_time"]["result_b64"] = base64.b64encode(bad_out.to_result_words().astype("<u4").tobytes()).decode("ascii")
    r_bad92["job_time"]["counters_text"] = [str(int(c)) for c in bad_out.counters]
    run_jt_case("broken 9.2 in job_time rejected", r_bad92, False)

    r_badct = copy.deepcopy(jt_good_resp)
    r_badct["job_time"]["counters_text"][0] = str(int(jt_ctext[0]) + 1)
    run_jt_case("counters_text mismatch in job_time rejected", r_badct, False)

    # Point 31: standalone counters_text check (including > 2^32 high-word values)
    raw_c = np.zeros(1112, dtype=np.uint64)
    raw_c[0] = np.uint64((1 << 33) + 12345)
    raw_c[1111] = np.uint64(97_999_993_000_000)
    good_ct = [str(int(x)) for x in raw_c]
    outcomes.append(MutantOutcome("meta", "RIGHT counters_text (64-bit BigInt)", True, True, len(check_counters_text_match(good_ct, raw_c)) == 0, "exact 1112 strings", "OK", "PASS"))
    outcomes.append(MutantOutcome("meta", "counters_text missing (None)", True, False, len(check_counters_text_match(None, raw_c)) == 0, "exact 1112 strings", "; ".join(check_counters_text_match(None, raw_c)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "counters_text wrong length (1111)", True, False, len(check_counters_text_match(good_ct[:-1], raw_c)) == 0, "exact 1112 strings", "; ".join(check_counters_text_match(good_ct[:-1], raw_c)), "FAIL"))
    bad_ct_val = list(good_ct); bad_ct_val[0] = str(int(raw_c[0]) + 1)
    outcomes.append(MutantOutcome("meta", "counters_text off by 1", True, False, len(check_counters_text_match(bad_ct_val, raw_c)) == 0, "exact 1112 strings", "; ".join(check_counters_text_match(bad_ct_val, raw_c)), "FAIL"))
    bad_ct_int = list(good_ct); bad_ct_int[0] = int(raw_c[0])  # type: ignore[assignment]
    outcomes.append(MutantOutcome("meta", "counters_text int instead of str", True, False, len(check_counters_text_match(bad_ct_int, raw_c)) == 0, "exact 1112 strings", "; ".join(check_counters_text_match(bad_ct_int, raw_c)), "FAIL"))

    # Point 15: Test 3 all 8 named metrics and Test 10 exact 4 energies
    good_t3 = {
        "pass": True,
        "worst": {
            "log_unit_abs_mid": 1e-7,
            "log_unit_ulp_out": 3.33,
            "log_energy_ulp": 1.87,
            "exp_ulp_ratio": 0.5,
            "sin_abs": 1e-6,
            "cos_abs": 1e-6,
            "div_ulp": 1.96,
            "invsqrt_ulp": 1.33,
        },
    }
    r3_ok = check_test3_summary(good_t3)
    outcomes.append(MutantOutcome("3", "RIGHT summary (all 8 metrics)", True, True, r3_ok.passed, r3_ok.limit, r3_ok.measured, "PASS"))
    t3_miss = copy.deepcopy(good_t3); del t3_miss["worst"]["div_ulp"]
    r3_miss = check_test3_summary(t3_miss)
    outcomes.append(MutantOutcome("3", "missing div_ulp metric rejected", True, False, r3_miss.passed, r3_miss.limit, r3_miss.measured, "FAIL"))
    t3_extra = copy.deepcopy(good_t3); t3_extra["worst"]["bogus"] = 0.0
    r3_extra = check_test3_summary(t3_extra)
    outcomes.append(MutantOutcome("3", "unknown metric rejected", True, False, r3_extra.passed, r3_extra.limit, r3_extra.measured, "FAIL"))

    t3_str_false = copy.deepcopy(good_t3); t3_str_false["pass"] = "false"
    r3_sf = check_test3_summary(t3_str_false)
    outcomes.append(MutantOutcome("3", "pass='false' string rejected (point 38)", True, False, r3_sf.passed, r3_sf.limit, r3_sf.measured, "FAIL"))

    # Point 38: top-level harness response status envelope
    good_hresp = {
        "ok": True,
        "error": None,
        "deviceLost": None,
        "scopeError": None,
        "uncapturedError": None,
        "externalViolation": None,
    }
    outcomes.append(MutantOutcome("meta", "RIGHT top-level harness status (point 38)", True, True, len(check_harness_response_ok(good_hresp)) == 0, "all 6 fields valid", "OK", "PASS"))
    for hk in ("ok", "error", "deviceLost", "scopeError", "uncapturedError", "externalViolation"):
        bad_h = dict(good_hresp); del bad_h[hk]
        h_e = check_harness_response_ok(bad_h)
        outcomes.append(MutantOutcome("meta", f"harness missing {hk} rejected (point 38)", True, False, len(h_e) == 0, "all 6 present", "; ".join(h_e), "FAIL"))
    h_ok_str = {**good_hresp, "ok": "true"}
    outcomes.append(MutantOutcome("meta", "harness ok='true' string rejected (point 38)", True, False, len(check_harness_response_ok(h_ok_str)) == 0, "ok is literal True", "; ".join(check_harness_response_ok(h_ok_str)), "FAIL"))
    h_dl_false = {**good_hresp, "deviceLost": False}
    outcomes.append(MutantOutcome("meta", "harness deviceLost=False rejected (point 38)", True, False, len(check_harness_response_ok(h_dl_false)) == 0, "deviceLost is None", "; ".join(check_harness_response_ok(h_dl_false)), "FAIL"))

    # Point 16 (third check): recorder error alone without jobs/shader rejected in judge_stub_t17_case
    t17_clear_alone = {
        "name": "clearBuffer on uniform buffer",
        "run": {
            "deviceLost": False,
            "fillerFound": False,
            "scopeError": None,
            "uncapturedError": None,
            "recorderError": "clearBuffer_on_uniform_buffer",
        },
    }
    ok_17a, je_17a, _ = judge_stub_t17_case(t17_clear_alone, sha)
    outcomes.append(MutantOutcome("meta", "stub t17 recorderError alone (no jobs/shader) rejected (point 16)", True, False, ok_17a, "exact errors only", "; ".join(je_17a), "FAIL"))

    # Point 39: check_record_finite rejects NaN/Inf in decimal words 1..7 and 10..13, ignores integer words (incl. 14)
    good_rec = np.zeros((1000, 16), dtype=np.uint32)
    outcomes.append(MutantOutcome("meta", "RIGHT check_record_finite all zeros (point 39)", True, True, len(check_record_finite(good_rec)) == 0, "0 errors", "OK", "PASS"))
    for w_bad, bits_bad, lbl_r in (
        (4, 0x7FC00000, "NaN in word 4"),
        (10, 0x7FC00000, "NaN in word 10"),
        (7, 0x7F800000, "+Inf in word 7"),
    ):
        bad_rec = good_rec.copy()
        bad_rec[0, w_bad] = np.uint32(bits_bad)
        rf_e = check_record_finite(bad_rec)
        outcomes.append(MutantOutcome("meta", f"record {lbl_r} rejected (point 39)", True, False, len(rf_e) == 0, "record_non_finite", "; ".join(rf_e), "FAIL"))
    int_nan_rec = good_rec.copy()
    int_nan_rec[0, 14] = np.uint32(0x7FC00000)
    rf_i14 = check_record_finite(int_nan_rec)
    outcomes.append(MutantOutcome("meta", "RIGHT NaN bits in integer word 14 ignored (point 39)", True, True, len(rf_i14) == 0, "ignored", "OK" if not rf_i14 else "; ".join(rf_i14), "PASS"))

    # Point 39: judge_job_time_result rejects NaN in record word 4
    jt_nan_rec = jt_out.record.copy()
    jt_nan_rec[0, 4] = np.uint32(0x7FC00000)
    jt_nan_resp = {
        **good_hresp,
        "job_time": {
            **jt_good_resp["job_time"],
            "record_b64": base64.b64encode(jt_nan_rec.astype("<u4").tobytes()).decode("ascii"),
        },
    }
    ok_jtn, je_jtn, _, _ = judge_job_time_result(jt_spec, jt_nan_resp, sha)
    outcomes.append(MutantOutcome("job_time", "NaN in job_time record word 4 rejected (point 39)", True, False, ok_jtn, "record_non_finite", "; ".join(je_jtn), "FAIL"))

    r10_one = check_test10_summary([{"E": 511, "chi2": 50.0, "maxERel": 0.0, "badOk": 0}])
    outcomes.append(MutantOutcome("10", "only 511 keV in summary rejected", True, False, r10_one.passed, r10_one.limit, r10_one.measured, "FAIL"))
    r10_dup = check_test10_summary([
        {"E": 511, "chi2": 50.0, "maxERel": 0.0, "badOk": 0},
        {"E": 511, "chi2": 50.0, "maxERel": 0.0, "badOk": 0},
        {"E": 60, "chi2": 50.0, "maxERel": 0.0, "badOk": 0},
        {"E": 20, "chi2": 50.0, "maxERel": 0.0, "badOk": 0},
    ])
    outcomes.append(MutantOutcome("10", "duplicate 511 keV in summary rejected", True, False, r10_dup.passed, r10_dup.limit, r10_dup.measured, "FAIL"))

    # Point 45: negative badOk rejected in check_test10_summary and judge_stub_t10_mutant
    for lbl_45, boks_45, exp_45 in (
        ("badOk [1,-1,0,0] rejected (point 45)", (1, -1, 0, 0), False),
        ("badOk [-1,0,0,0] rejected (point 45)", (-1, 0, 0, 0), False),
        ("RIGHT badOk [0,0,0,0] accepted (point 45)", (0, 0, 0, 0), True),
    ):
        stats_45 = [{"E": e, "chi2": 50.0, "maxERel": 0.0, "badOk": b} for e, b in zip(TEST10_REQUIRED_ENERGIES, boks_45)]
        r45 = check_test10_summary(stats_45)
        outcomes.append(MutantOutcome("10", lbl_45, True, exp_45, r45.passed, r45.limit, r45.measured, "PASS" if exp_45 else "FAIL"))
    for lbl_45m, boks_45m in (
        ("stub t10 badOk [1,-1,0,0] rejected (point 45)", (1, -1, 0, 0)),
        ("stub t10 badOk [-1,0,0,0] rejected (point 45)", (-1, 0, 0, 0)),
    ):
        stats_45m = [{"E": e, "chi2": 50.0, "maxERel": 0.0, "badOk": b} for e, b in zip(TEST10_REQUIRED_ENERGIES, boks_45m)]
        m45 = {
            "name": "1 of 16M returns ok=false",
            "result": {"deviceLost": False, "scopeErrors": [], "shader_sha256": "b" * 64, "energyStats": stats_45m},
        }
        ok_45m, je_45m, _ = judge_stub_t10_mutant(m45, "a" * 64)
        outcomes.append(MutantOutcome("meta", lbl_45m, True, False, ok_45m, "badOk>=0 per energy", "; ".join(je_45m), "FAIL"))

    # Point 16: verify_expected_case_names
    exp_names = ("a", "b", "c")
    outcomes.append(MutantOutcome("meta", "RIGHT case name list", True, True, len(verify_expected_case_names(["a", "b", "c"], exp_names)) == 0, "exact names", "OK", "PASS"))
    outcomes.append(MutantOutcome("meta", "missing case name rejected", True, False, len(verify_expected_case_names(["a", "b"], exp_names)) == 0, "exact names", "; ".join(verify_expected_case_names(["a", "b"], exp_names)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "duplicate case name rejected", True, False, len(verify_expected_case_names(["a", "a", "b", "c"], exp_names)) == 0, "exact names", "; ".join(verify_expected_case_names(["a", "a", "b", "c"], exp_names)), "FAIL"))
    outcomes.append(MutantOutcome("meta", "unknown case name rejected", True, False, len(verify_expected_case_names(["a", "b", "c", "d"], exp_names)) == 0, "exact names", "; ".join(verify_expected_case_names(["a", "b", "c", "d"], exp_names)), "FAIL"))

    # E1: Chrome and driver version validation
    outcomes.append(MutantOutcome("meta", "RIGHT full Chrome and driver versions", True, True, validate_chrome_version("159.0.8154.113") and validate_driver_version("610.91"), "full versions", "OK", "PASS"))
    outcomes.append(MutantOutcome("meta", "shortened Chrome 159.0.0.0 rejected", True, False, validate_chrome_version("159.0.0.0"), "not x.0.0.0", "159.0.0.0", "FAIL"))
    outcomes.append(MutantOutcome("meta", "unknown Chrome rejected", True, False, validate_chrome_version("unknown"), "full version", "unknown", "FAIL"))
    outcomes.append(MutantOutcome("meta", "unknown driver rejected", True, False, validate_driver_version("unknown"), "real driver", "unknown", "FAIL"))

    # Point 37: Test 3 shader hashes compared against committed tests/device_test.ts
    from pathlib import Path
    dev_ts_path = Path(__file__).resolve().parent / "device_test.ts"
    exp_t3_comb, exp_t3_hashes = extract_device_test_shader_hashes(dev_ts_path)
    outcomes.append(MutantOutcome("3", "RIGHT committed device_test.ts 5 shader hashes", True, True, len(check_test3_shader_hashes(exp_t3_comb, exp_t3_hashes, exp_t3_comb, exp_t3_hashes)) == 0, "exact 5 + combined", "OK", "PASS"))
    outcomes.append(MutantOutcome("3", "fake 64-a test 3 shader hashes rejected (point 37)", True, False, len(check_test3_shader_hashes("a" * 64, ["a" * 64] * 5, exp_t3_comb, exp_t3_hashes)) == 0, "exact committed hashes", "; ".join(check_test3_shader_hashes("a" * 64, ["a" * 64] * 5, exp_t3_comb, exp_t3_hashes)), "FAIL"))
    outcomes.append(MutantOutcome("3", "missing 5th test 3 shader hash rejected (point 37)", True, False, len(check_test3_shader_hashes(exp_t3_comb, exp_t3_hashes[:4], exp_t3_comb, exp_t3_hashes)) == 0, "5 hashes", "; ".join(check_test3_shader_hashes(exp_t3_comb, exp_t3_hashes[:4], exp_t3_comb, exp_t3_hashes)), "FAIL"))
    outcomes.append(MutantOutcome("3", "extra 6th test 3 shader hash rejected (point 37)", True, False, len(check_test3_shader_hashes(exp_t3_comb, exp_t3_hashes + ["b" * 64], exp_t3_comb, exp_t3_hashes)) == 0, "5 hashes", "; ".join(check_test3_shader_hashes(exp_t3_comb, exp_t3_hashes + ["b" * 64], exp_t3_comb, exp_t3_hashes)), "FAIL"))
    altered_h = list(exp_t3_hashes); altered_h[2] = "b" * 64
    outcomes.append(MutantOutcome("3", "altered 1 test 3 shader hash rejected (point 37)", True, False, len(check_test3_shader_hashes(exp_t3_comb, altered_h, exp_t3_comb, exp_t3_hashes)) == 0, "exact committed hashes", "; ".join(check_test3_shader_hashes(exp_t3_comb, altered_h, exp_t3_comb, exp_t3_hashes)), "FAIL"))
    outcomes.append(MutantOutcome("3", "altered combined test 3 hash rejected (point 37)", True, False, len(check_test3_shader_hashes("b" * 64, exp_t3_hashes, exp_t3_comb, exp_t3_hashes)) == 0, "exact combined hash", "; ".join(check_test3_shader_hashes("b" * 64, exp_t3_hashes, exp_t3_comb, exp_t3_hashes)), "FAIL"))

    # Point 16: stub mutant judges MUST reject empty, incomplete, wrong-reason, unexpected-NaN, or unmodified-shader results
    good_t3_mut = {
        "name": "sine wrong by 0.001",
        "added": False,
        "pass": False,
        "worst": {**good_t3["worst"], "sin_abs": 0.001},
        "deviceLost": False,
        "scopeErrors": [],
        "shader_sha256": "f" * 64,
        "shader_hashes": [exp_t3_hashes[0], "f" * 64, exp_t3_hashes[2], exp_t3_hashes[3], exp_t3_hashes[4]],
    }
    ok_m, je_m, _ = judge_stub_t3_mutant(good_t3_mut, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t3 mutant judged valid (point 16)", True, True, ok_m, "valid intended fail", "OK" if ok_m else "; ".join(je_m), "PASS"))
    ok_m, je_m, _ = judge_stub_t3_mutant({"name": "sine wrong by 0.001"}, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "empty stub t3 mutant rejected (point 16)", True, False, ok_m, "complete result", "; ".join(je_m), "FAIL"))
    same_h_mut = copy.deepcopy(good_t3_mut); same_h_mut["shader_sha256"] = exp_t3_comb; same_h_mut["shader_hashes"] = list(exp_t3_hashes)
    ok_m, je_m, _ = judge_stub_t3_mutant(same_h_mut, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "stub t3 mutant with unchanged committed hashes rejected (point 16)", True, False, ok_m, "at least 1 hash differs", "; ".join(je_m), "FAIL"))
    wrong_metric_mut = copy.deepcopy(good_t3_mut); wrong_metric_mut["worst"]["sin_abs"] = 1e-6; wrong_metric_mut["worst"]["cos_abs"] = 0.001
    ok_m, je_m, _ = judge_stub_t3_mutant(wrong_metric_mut, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "stub t3 mutant failing wrong metric rejected (point 16)", True, False, ok_m, "intended metric", "; ".join(je_m), "FAIL"))
    nan_wrong_mut = copy.deepcopy(good_t3_mut); nan_wrong_mut["worst"]["div_ulp"] = None
    ok_m, je_m, _ = judge_stub_t3_mutant(nan_wrong_mut, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "stub t3 mutant with unexpected NaN rejected (point 16)", True, False, ok_m, "finite metrics", "; ".join(je_m), "FAIL"))

    ctrl_sh = "a" * 64
    # Point 16 (third check): text/list/bool/missing instead of JSON null rejected for tests 2, 3, 11a
    good_t3_nan_mut = copy.deepcopy(good_t3_mut)
    good_t3_nan_mut["name"] = "log returns non-finite (NaN)"
    good_t3_nan_mut["worst"]["sin_abs"] = 1e-6
    good_t3_nan_mut["worst"]["log_unit_abs_mid"] = None
    good_t3_nan_mut["worst"]["log_unit_ulp_out"] = None
    good_t3_nan_mut["worst"]["log_energy_ulp"] = None
    for lbl_bad_nan, bad_val in (("string", "oops"), ("list", []), ("bool_true", True), ("bool_false", False)):
        m3_b = copy.deepcopy(good_t3_nan_mut); m3_b["worst"]["log_unit_abs_mid"] = bad_val
        ok_3b, je_3b, _ = judge_stub_t3_mutant(m3_b, exp_t3_comb, exp_t3_hashes)
        outcomes.append(MutantOutcome("meta", f"stub t3 {lbl_bad_nan} instead of null rejected (point 16)", True, False, ok_3b, "null only", "; ".join(je_3b), "FAIL"))

        m2_b = {
            "name": "unit returns non-finite (NaN)",
            "result": {
                "deviceLost": False, "scopeErrors": [], "fillerFound": False,
                "shader_sha256": "b" * 64, "u0": bad_val, "umax": None,
            },
        }
        ok_2b, je_2b, _ = judge_stub_t2_mutant(m2_b, ctrl_sh)
        outcomes.append(MutantOutcome("meta", f"stub t2 {lbl_bad_nan} instead of null rejected (point 16)", True, False, ok_2b, "null only", "; ".join(je_2b), "FAIL"))

        m11_b = {
            "name": "turn returns non-finite (NaN)",
            "result": {
                "deviceLost": False, "scopeErrors": [],
                "shader_sha256": "b" * 64, "worstDot": bad_val, "worstComp": None, "worstChi2": 30.0,
                "nearNzChi2": None,
            },
        }
        ok_11b, je_11b, _ = judge_stub_t11a_mutant(m11_b, ctrl_sh)
        outcomes.append(MutantOutcome("meta", f"stub t11a {lbl_bad_nan} instead of null rejected (point 16)", True, False, ok_11b, "null only", "; ".join(je_11b), "FAIL"))
    m3_miss = copy.deepcopy(good_t3_nan_mut); del m3_miss["worst"]["log_unit_abs_mid"]
    ok_3m, je_3m, _ = judge_stub_t3_mutant(m3_miss, exp_t3_comb, exp_t3_hashes)
    outcomes.append(MutantOutcome("meta", "stub t3 missing field instead of null rejected (point 16)", True, False, ok_3m, "null only", "; ".join(je_3m), "FAIL"))
    m2_miss = {"name": "unit returns non-finite (NaN)", "result": {"deviceLost": False, "scopeErrors": [], "fillerFound": False, "shader_sha256": "b" * 64, "umax": None}}
    ok_2m, je_2m, _ = judge_stub_t2_mutant(m2_miss, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "stub t2 missing field instead of null rejected (point 16)", True, False, ok_2m, "null only", "; ".join(je_2m), "FAIL"))
    m11_miss = {"name": "turn returns non-finite (NaN)", "result": {"deviceLost": False, "scopeErrors": [], "shader_sha256": "b" * 64, "worstComp": None, "worstChi2": 30.0, "nearNzChi2": None}}
    ok_11m, je_11m, _ = judge_stub_t11a_mutant(m11_miss, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "stub t11a missing field instead of null rejected (point 16)", True, False, ok_11m, "null only", "; ".join(je_11m), "FAIL"))

    # Points 16 & 41: judge_stub_t11a_mutant enforces nearNzChi2 on finite and NaN mutants
    good_t11_dot = {
        "name": "old dot new off 0.0008 (dot only)",
        "result": {
            "deviceLost": False, "scopeErrors": [],
            "shader_sha256": "b" * 64, "worstDot": 0.000801, "worstComp": 0.0008, "worstChi2": 53.62,
            "nearNzChi2": 34.45,
        },
    }
    good_t11_nan = {
        "name": "turn returns non-finite (NaN)",
        "result": {
            "deviceLost": False, "scopeErrors": [],
            "shader_sha256": "b" * 64, "worstDot": None, "worstComp": None, "worstChi2": 30.0,
            "nearNzChi2": None,
        },
    }
    ok_11d, je_11d, _ = judge_stub_t11a_mutant(good_t11_dot, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t11a dot-only mutant with nearNzChi2 accepted (points 16/41)", True, True, ok_11d, "valid nearNzChi2", "OK" if ok_11d else "; ".join(je_11d), "PASS"))
    ok_11n, je_11n, _ = judge_stub_t11a_mutant(good_t11_nan, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t11a NaN mutant with nearNzChi2=null accepted (points 16/41)", True, True, ok_11n, "nearNzChi2=null", "OK" if ok_11n else "; ".join(je_11n), "PASS"))
    t11_dot_miss = copy.deepcopy(good_t11_dot); del t11_dot_miss["result"]["nearNzChi2"]
    for lbl_11d, obj_11d in (
        ("stub t11a dot-only missing nearNzChi2 rejected (points 16/41)", t11_dot_miss),
        ("stub t11a dot-only nearNzChi2=null rejected (points 16/41)", {**good_t11_dot, "result": {**good_t11_dot["result"], "nearNzChi2": None}}),
        ("stub t11a dot-only nearNzChi2 text rejected (points 16/41)", {**good_t11_dot, "result": {**good_t11_dot["result"], "nearNzChi2": "34.45"}}),
        ("stub t11a dot-only nearNzChi2=true rejected (points 16/41)", {**good_t11_dot, "result": {**good_t11_dot["result"], "nearNzChi2": True}}),
        ("stub t11a dot-only nearNzChi2=95.05 rejected (points 16/41)", {**good_t11_dot, "result": {**good_t11_dot["result"], "nearNzChi2": 95.05}}),
    ):
        ok_11x, je_11x, _ = judge_stub_t11a_mutant(obj_11d, ctrl_sh)
        outcomes.append(MutantOutcome("meta", lbl_11d, True, False, ok_11x, "valid nearNzChi2 < 89.9", "; ".join(je_11x), "FAIL"))
    t11_nan_miss = copy.deepcopy(good_t11_nan); del t11_nan_miss["result"]["nearNzChi2"]
    for lbl_11n, obj_11n in (
        ("stub t11a NaN missing nearNzChi2 rejected (points 16/41)", t11_nan_miss),
        ("stub t11a NaN nearNzChi2 text rejected (points 16/41)", {**good_t11_nan, "result": {**good_t11_nan["result"], "nearNzChi2": "null"}}),
        ("stub t11a NaN nearNzChi2=30.0 rejected (points 16/41)", {**good_t11_nan, "result": {**good_t11_nan["result"], "nearNzChi2": 30.0}}),
    ):
        ok_11y, je_11y, _ = judge_stub_t11a_mutant(obj_11n, ctrl_sh)
        outcomes.append(MutantOutcome("meta", lbl_11n, True, False, ok_11y, "nearNzChi2=null only", "; ".join(je_11y), "FAIL"))

    for lbl_empty, jfn, mname in (
        ("empty stub t2 mutant rejected (point 16)", judge_stub_t2_mutant, "unit returns non-finite (NaN)"),
        ("empty stub t6 mutant rejected (point 16)", judge_stub_t6_mutant, "end of job not checked"),
        ("empty stub t7 mutant rejected (point 16)", judge_stub_t7_mutant, "beam 10.2 cm wide"),
        ("empty stub t10 mutant rejected (point 16)", judge_stub_t10_mutant, "u1 and u2 from same word"),
        ("empty stub t11a mutant rejected (point 16)", judge_stub_t11a_mutant, "turns as if always along z"),
    ):
        ok_e, je_e, _ = jfn({"name": mname, "result": {}}, ctrl_sh)
        outcomes.append(MutantOutcome("meta", lbl_empty, True, False, ok_e, "complete result", "; ".join(je_e), "FAIL"))

    # Gap 15: verify_test22_right_result requires exact 37 named cases, all refused=True
    good_t22_all = {"pass": True, "cases": [{"name": c, "refused": True} for c in STUB_T22_RIGHT_CASES]}
    ok_22r, je_22r = verify_test22_right_result(good_t22_all)
    outcomes.append(MutantOutcome("meta", "RIGHT test 22 exact 37 cases (gap 15)", True, True, ok_22r and len(STUB_T22_RIGHT_CASES) == 37, "exact 37 refused", "OK" if ok_22r else "; ".join(je_22r), "PASS"))
    miss_t22_all = {"pass": True, "cases": [{"name": c, "refused": True} for c in STUB_T22_RIGHT_CASES[:-1]]}
    ok_22m, je_22m = verify_test22_right_result(miss_t22_all)
    outcomes.append(MutantOutcome("meta", "test 22 missing 1 of 37 cases rejected (gap 15)", True, False, ok_22m, "exact 37 refused", "; ".join(je_22m), "FAIL"))
    unref_t22_all = {"pass": True, "cases": [{"name": c, "refused": (i != 5)} for i, c in enumerate(STUB_T22_RIGHT_CASES)]}
    ok_22u, je_22u = verify_test22_right_result(unref_t22_all)
    outcomes.append(MutantOutcome("meta", "test 22 1 unrefused case rejected (gap 15)", True, False, ok_22u, "exact 37 refused", "; ".join(je_22u), "FAIL"))

    # Gap 3: gap computed from unrounded Settings (0.11547005 for 30 deg), rounded-input gap (0.11547006) refused
    rs_30 = RunSettings(seed=planned_seed(11), photons=1000, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0)).rounded_f32()
    gap_30_ok = abs(rs_30.gap - float(np.float32(0.11547005))) == 0.0
    outcomes.append(MutantOutcome("meta", "RIGHT gap from unrounded Settings (0.11547005, gap 3)", True, True, gap_30_ok, "0.11547005", f"{rs_30.gap:.8f}", "PASS"))
    gap_30_bad = float(np.float32(0.1 / float(np.float32(math.sqrt(3.0) / 2.0))))
    rs_30_plan = RunSettings(seed=planned_seed(11), photons=1000, direction=(0.5, 0.0, math.sqrt(3.0) / 2.0))
    actual_30_ok = {
        "seed": planned_seed(11), "runNumber": 1, "startEnergy": rs_30.start_energy, "cutoff": rs_30.cutoff,
        "beamSize": rs_30.beam_size, "gap": rs_30.gap, "face": list(rs_30.face), "photons": 1000,
        "direction": list(rs_30.direction), "unused": 0,
    }
    actual_30_bad = {**actual_30_ok, "gap": gap_30_bad}
    e_g3_ok = check_settings_match_plan(actual_30_ok, rs_30_plan)
    e_g3_bad = check_settings_match_plan(actual_30_bad, rs_30_plan)
    outcomes.append(MutantOutcome("meta", "RIGHT check_settings_match_plan accepts unrounded gap (gap 3)", True, True, e_g3_ok.passed, "0 errors", e_g3_ok.measured, "PASS"))
    outcomes.append(MutantOutcome("meta", "check_settings_match_plan refuses rounded-input gap 0.11547006 (gap 3)", True, False, e_g3_bad.passed, "gap mismatch", e_g3_bad.measured, "FAIL"))

    # Point 16: Test 22 mutant must include ALL 37 cases with exact expected refusal(s) missing
    good_t22_cases = [{"name": c, "refused": (c != "cutoff_9")} for c in STUB_T22_RIGHT_CASES]
    ok_22, je_22 = judge_stub_t22_mutant({"name": "missing cutoff_9 refusal", "shader_sha256": ctrl_sh, "pass": False, "cases": good_t22_cases}, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t22 mutant with all 37 cases (point 16)", True, True, ok_22, "exact 37 cases", "OK" if ok_22 else "; ".join(je_22), "PASS"))
    ok_22, je_22 = judge_stub_t22_mutant({"name": "missing cutoff_9 refusal", "shader_sha256": ctrl_sh, "pass": False, "cases": [{"name": "cutoff_9", "refused": False}]}, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "stub t22 mutant with only 1 case rejected (point 16)", True, False, ok_22, "all 37 cases required", "; ".join(je_22), "FAIL"))
    extra_un_cases = [{"name": c, "refused": (c not in ("cutoff_9", "energy_9"))} for c in STUB_T22_RIGHT_CASES]
    ok_22, je_22 = judge_stub_t22_mutant({"name": "missing cutoff_9 refusal", "shader_sha256": ctrl_sh, "pass": False, "cases": extra_un_cases}, ctrl_sh)
    outcomes.append(MutantOutcome("meta", "stub t22 mutant with extra unrefused case rejected (point 16)", True, False, ok_22, "exact expected refusal only", "; ".join(je_22), "FAIL"))

    # Point 16: harness & device_test mutant judges require deviceLost, scopeErrors (exact prefix), shader_hashes, and valid worst
    h_name_1 = "harness submit with out-of-bounds copy caught by error scopes"
    h_name_2 = "device_test submit with validation error caught by scopes"
    h_name_3 = "device_test device lost during mapAsync caught"
    h_name_4 = "device_test buffer creation error caught by scopes"
    h_good_1 = {"name": h_name_1, "pass": False, "deviceLost": False, "scopeErrors": ["stub_bad_submit[validation]: oob"], "shader_hashes": []}
    h_good_2 = {"name": h_name_2, "pass": False, "deviceLost": False, "scopeErrors": ["validation: oob"], "shader_hashes": list(exp_t3_hashes), "worst": dict(good_t3["worst"])}
    h_good_3 = {"name": h_name_3, "pass": False, "deviceLost": True, "scopeErrors": [], "shader_hashes": list(exp_t3_hashes), "worst": dict(good_t3["worst"])}
    h_good_4 = {"name": h_name_4, "pass": False, "deviceLost": False, "scopeErrors": ["validation: bad usage"], "shader_hashes": list(exp_t3_hashes), "worst": dict(good_t3["worst"])}
    for lbl_h, obj_h, exp_ok_h in (
        ("RIGHT harness scope mutant accepted (point 16)", h_good_1, True),
        ("RIGHT device_test submit validation mutant accepted (point 16)", h_good_2, True),
        ("RIGHT device_test device lost mutant accepted (point 16)", h_good_3, True),
        ("RIGHT device_test buffer creation mutant accepted (point 16)", h_good_4, True),
        ("device_test mutant without scopeErrors rejected (point 16)", {k: v for k, v in h_good_2.items() if k != "scopeErrors"}, False),
        ("device_test mutant without shader_hashes rejected (point 16)", {k: v for k, v in h_good_2.items() if k != "shader_hashes"}, False),
        ("device_test mutant with empty shader_hashes rejected (point 16)", {**h_good_2, "shader_hashes": []}, False),
        ("device_test lost mutant with deviceLost=False rejected (point 16)", {**h_good_3, "deviceLost": False}, False),
        ("harness submit mutant with only internal error rejected (point 16)", {**h_good_1, "scopeErrors": ["stub_bad_submit[internal]: validation word"]}, False),
        ("device_test submit mutant with only internal error rejected (point 16)", {**h_good_2, "scopeErrors": ["internal: validation word"]}, False),
        ("device_test buffer mutant with only internal error rejected (point 16)", {**h_good_4, "scopeErrors": ["internal: validation word"]}, False),
    ):
        ok_h, je_h = judge_stub_harness_mutant(obj_h, exp_t3_hashes)
        outcomes.append(MutantOutcome("meta", lbl_h, True, exp_ok_h, ok_h, "strict harness mutant rules", "OK" if ok_h else "; ".join(je_h), "PASS" if exp_ok_h else "FAIL"))

    # Point 16: Test 17 recorder wrong version MUST fail with its own recorder error message
    t17_clear_ok = {
        "name": "clearBuffer on uniform buffer",
        "run": {**good_data, "recorderError": "clearBuffer_on_uniform_buffer"},
    }
    t17_clear_wrong = {
        "name": "clearBuffer on uniform buffer",
        "run": {**good_data, "recorderError": "copyBufferToBuffer_into_uniform_buffer"},
    }
    ok_17r, je_17r, _ = judge_stub_t17_case(t17_clear_ok, sha)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t17 clearBuffer mutant accepted (point 16)", True, True, ok_17r, "exact recorder error", "OK" if ok_17r else "; ".join(je_17r), "PASS"))
    ok_17w, je_17w, _ = judge_stub_t17_case(t17_clear_wrong, sha)
    outcomes.append(MutantOutcome("meta", "stub t17 clearBuffer mutant with other recorder error rejected (point 16)", True, False, ok_17w, "exact recorder error", "; ".join(je_17w), "FAIL"))

    # Part 4 (point 10): dispatches encoded but submit([]) called (all 5 jobs)
    t17_sub_empty_ok = {
        "name": "dispatches encoded but submit([]) called",
        "run": {**good_data, "jobs": [{**j, "workgroups": -1, "workgroups_y": -1, "workgroups_z": -1, "dispatches": []} for j in good_jobs]},
    }
    t17_sub_empty_wrong = {
        "name": "dispatches encoded but submit([]) called",
        "run": {**good_data, "jobs": [{**good_jobs[0], "workgroups": 1}, *good_jobs[1:]]},
    }
    ok_se, je_se, _ = judge_stub_t17_case(t17_sub_empty_ok, sha)
    outcomes.append(MutantOutcome("meta", "RIGHT stub t17 submit([]) case accepted (point 10)", True, True, ok_se, "all 5 jobs dispatches=[]", "OK" if ok_se else "; ".join(je_se), "PASS"))
    ok_se_w, je_se_w, _ = judge_stub_t17_case(t17_sub_empty_wrong, sha)
    outcomes.append(MutantOutcome("meta", "stub t17 submit([]) wrong error rejected (point 10)", True, False, ok_se_w, "exact dispatches=[] error", "; ".join(je_se_w), "FAIL"))
    ok_se_e, je_se_e, _ = judge_stub_t17_case({"name": "dispatches encoded but submit([]) called", "run": {}}, sha)
    outcomes.append(MutantOutcome("meta", "stub t17 submit([]) empty run rejected (point 10)", True, False, ok_se_e, "exact dispatches=[] error", "; ".join(je_se_e), "FAIL"))

    # Point 16 (fifth check rewrite): all 17 cases right answer accepted, every field mutation rejected
    def _make_t17_right_case_run(cname: str) -> dict[str, Any]:
        c_spec = STUB_T17_CASE_SPECS[cname]
        act_rev = bool(c_spec.get("actual_reverse", c_spec["reverse"]))
        act_ppj = int(c_spec.get("actual_photons_per_job", 200_000))
        r_jobs = []
        for pos in range(0, 1_000_000, act_ppj):
            cnt = min(act_ppj, 1_000_000 - pos)
            wg = math.ceil(cnt / 64)
            r_jobs.append({
                "first_photon": pos,
                "job_photons": cnt,
                "workgroups": wg,
                "workgroups_y": 1,
                "workgroups_z": 1,
                "dispatches": [{"x": wg, "y": 1, "z": 1}],
                "settings": {**base_job_settings, "first_photon": pos, "job_photons": cnt},
            })
        if act_rev:
            r_jobs.reverse()
        r_obj = copy.deepcopy(good_data)
        r_obj["jobs"] = r_jobs
        r_obj["actual_settings"] = dict(r_jobs[0]["settings"])
        for path, wrong_val, _ in c_spec["wrong"]:
            cur: Any = r_obj
            for part in path[:-1]:
                cur = cur[part]
            cur[path[-1]] = copy.deepcopy(wrong_val)
        return r_obj

    def _t17_all_paths(obj: Any, prefix: tuple[str | int, ...] = ()) -> list[tuple[str | int, ...]]:
        paths: list[tuple[str | int, ...]] = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                p = (*prefix, k)
                if p in (("actual_settings", "first_photon"), ("actual_settings", "job_photons")):
                    continue
                paths.append(p)
                paths.extend(_t17_all_paths(v, p))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                p = (*prefix, i)
                paths.append(p)
                paths.extend(_t17_all_paths(v, p))
        return paths

    for cname in STUB_T17_CASE_SPECS:
        r_ok_obj = _make_t17_right_case_run(cname)
        ok_cr, je_cr, _ = judge_stub_t17_case({"name": cname, "run": r_ok_obj}, sha)
        outcomes.append(MutantOutcome(
            "meta", f"RIGHT stub t17 case: {cname} (point 16)", True, True, ok_cr,
            "exact case accepted", "OK" if ok_cr else "; ".join(je_cr), "PASS",
        ))
        tried = 0
        accepted = 0
        first_bad = ""
        for p in _t17_all_paths(r_ok_obj):
            # delete once
            m_del = copy.deepcopy(r_ok_obj)
            par = m_del
            for part in p[:-1]:
                par = par[part]
            orig_v = par[p[-1]]
            del par[p[-1]]
            tried += 1
            ok_m, _, _ = judge_stub_t17_case({"name": cname, "run": m_del}, sha)
            if ok_m:
                accepted += 1
                if not first_bad:
                    first_bad = f"del:{p}"
            # set to "wrong" once
            m_str = copy.deepcopy(r_ok_obj)
            par = m_str
            for part in p[:-1]:
                par = par[part]
            par[p[-1]] = "wrong"
            tried += 1
            ok_m, _, _ = judge_stub_t17_case({"name": cname, "run": m_str}, sha)
            if ok_m:
                accepted += 1
                if not first_bad:
                    first_bad = f"wrong:{p}"
            # set to None once if not already None
            if orig_v is not None:
                m_nil = copy.deepcopy(r_ok_obj)
                par = m_nil
                for part in p[:-1]:
                    par = par[part]
                par[p[-1]] = None
                tried += 1
                ok_m, _, _ = judge_stub_t17_case({"name": cname, "run": m_nil}, sha)
                if ok_m:
                    accepted += 1
                    if not first_bad:
                        first_bad = f"null:{p}"
        outcomes.append(MutantOutcome(
            "meta", f"stub t17 field mutations: {cname} (point 16)", True, True, accepted == 0,
            "0 accepted", f"tried={tried}, ok={accepted}" + (f", first={first_bad}" if first_bad else ""), "PASS",
        ))

    # Point 16: explicit broken answers from the step-02_v19 table
    broken_t17_table: list[tuple[str, str, dict[str, Any]]] = []
    b_wg = _make_t17_right_case_run("wrong workgroups count")
    b_wg["jobs"][0]["workgroups"] = None
    b_wg["jobs"][0]["dispatches"] = [{"x": 3125, "y": 1, "z": 1}]
    broken_t17_table.append(("wrong workgroups count", "job0 workgroups=null, dispatch right", b_wg))
    for lbl_ip, bad_jobs_ip in (
        ("jobs=[{}]", [{}]),
        ("jobs=[7]", [7]),
        ("jobs=first two right jobs", copy.deepcopy(good_jobs[:2])),
    ):
        b_ip = _make_t17_right_case_run("ignore photonsPerJob")
        b_ip["jobs"] = bad_jobs_ip
        broken_t17_table.append(("ignore photonsPerJob", lbl_ip, b_ip))
    b_rev = _make_t17_right_case_run("ignore reverseJobs")
    b_rev["jobs"][0]["first_photon"] = None
    b_rev["jobs"][1:] = [{}, {}, {}, {}]
    broken_t17_table.append(("ignore reverseJobs", "job0 first_photon=null, others {}", b_rev))
    b_ppj = _make_t17_right_case_run("wrong photons per job count")
    b_ppj["jobs"][0]["job_photons"] = None
    b_ppj["jobs"][1:] = [{}, {}, {}, {}]
    broken_t17_table.append(("wrong photons per job count", "job0 job_photons=null, others {}", b_ppj))
    b_wy = _make_t17_right_case_run("wrong workgroups y dimension")
    b_wy["jobs"][1]["dispatches"] = {"x": "?"}
    broken_t17_table.append(("wrong workgroups y dimension", "job1 dispatches={x:?}", b_wy))
    b_ls = _make_t17_right_case_run("wrong settings in later job")
    b_ls["jobs"][1]["settings"]["beamSize"] = None
    broken_t17_table.append(("wrong settings in later job", "job1 beamSize=null", b_ls))
    for b_cname, b_desc, b_run in broken_t17_table:
        ok_bt, je_bt, _ = judge_stub_t17_case({"name": b_cname, "run": b_run}, sha)
        outcomes.append(MutantOutcome(
            "meta", f"stub t17 broken table rejected: {b_cname} [{b_desc}] (point 16)",
            True, False, ok_bt, "rejected", "; ".join(je_bt) if not ok_bt else "ACCEPTED", "FAIL",
        ))

    # Point 2: judge_stub_record_read_error_checks validates metadata, id, counters_text, and filler
    rre_wg = math.ceil(jt_n / 64)
    rre_jobs = [
        {
            "first_photon": 0,
            "job_photons": jt_n,
            "workgroups": rre_wg,
            "workgroups_y": 1,
            "workgroups_z": 1,
            "dispatches": [{"x": rre_wg, "y": 1, "z": 1}],
            "settings": dict(jt_job_settings),
        }
    ]
    rre_filler_words = jt_out.to_result_words().astype("<u4").copy()
    rre_filler_words[-1] = np.uint32(0xDEADBEEF)
    rre_filler_res_b64 = base64.b64encode(rre_filler_words.tobytes()).decode("ascii")
    rre_zero_res_b64 = base64.b64encode(np.zeros(RESULT_WORDS, dtype="<u4").tobytes()).decode("ascii")
    good_rre = [
        {
            "name": "record read error without filler",
            "id": "stub_rec_err_clean",
            "requested_run_number": jt_rn,
            "result_b64": jt_res_b64,
            "counters_text": list(jt_ctext),
            "fillerFound": None,
            "scopeError": "readback[validation]: destroyed buffer",
            "deviceLost": False,
            "uncapturedError": None,
            "recorderError": None,
            "shaders": [sha],
            "actual_settings": dict(jt_job_settings),
            "jobs": copy.deepcopy(rre_jobs),
        },
        {
            "name": "record read error with filler",
            "id": "stub_rec_err_filler",
            "requested_run_number": jt_rn,
            "result_b64": rre_filler_res_b64,
            "counters_text": list(jt_ctext),
            "fillerFound": True,
            "scopeError": "readback[validation]: destroyed buffer",
            "deviceLost": False,
            "uncapturedError": None,
            "recorderError": None,
            "shaders": [sha],
            "actual_settings": dict(jt_job_settings),
            "jobs": copy.deepcopy(rre_jobs),
        },
    ]
    ok_rre, je_rre = judge_stub_record_read_error_checks(good_rre, sha)
    outcomes.append(MutantOutcome("meta", "RIGHT stub record read error checks accepted (point 2)", True, True, ok_rre, "valid 2 cases", "OK" if ok_rre else "; ".join(je_rre), "PASS"))
    rre_extra_cases: list[tuple[str, Any]] = [
        ("stub record read error empty rejected (point 2)", []),
        ("stub record read error missing 1 case rejected (point 2)", good_rre[:1]),
    ]
    for ci, clbl in enumerate(("clean", "filler")):
        for fld in list(good_rre[ci].keys()):
            d_miss = copy.deepcopy(good_rre)
            del d_miss[ci][fld]
            rre_extra_cases.append((f"stub record read error {clbl} missing {fld} rejected (point 2)", d_miss))
            d_bad = copy.deepcopy(good_rre)
            d_bad[ci][fld] = "wrong"
            rre_extra_cases.append((f"stub record read error {clbl} {fld}='wrong' rejected (point 2)", d_bad))
    rre_swapped = copy.deepcopy(good_rre)
    rre_swapped[0]["result_b64"], rre_swapped[1]["result_b64"] = rre_swapped[1]["result_b64"], rre_swapped[0]["result_b64"]
    rre_zero_filler = copy.deepcopy(good_rre)
    rre_zero_filler[1]["result_b64"] = rre_zero_res_b64
    rre_bad_ctext = copy.deepcopy(good_rre)
    rre_bad_ctext[0]["counters_text"][0] = str(int(rre_bad_ctext[0]["counters_text"][0]) + 1)
    rre_extra_cases.extend([
        ("stub record read error swapped results rejected (point 2)", rre_swapped),
        ("stub record read error filler all-zero result rejected (point 2)", rre_zero_filler),
        ("stub record read error counters_text mismatch rejected (point 2)", rre_bad_ctext),
    ])
    for lbl_rre, obj_rre in rre_extra_cases:
        ok_rr, je_rr = judge_stub_record_read_error_checks(obj_rre, sha)
        outcomes.append(MutantOutcome("meta", lbl_rre, True, False, ok_rr, "complete valid cases", "; ".join(je_rr), "FAIL"))

    # Part 4 (gap 25): judge_stub_job_time_shader_text_checks rejects empty, missing case, and missing field
    good_jtst = [
        {"name": "RIGHT job_time shaderText", "ok": True, "error": None, "run_calls": 1},
        {"name": "job_time shaderText with extra LF", "ok": False, "error": "shaderText() does not match expected final shader", "run_calls": 0},
        {"name": "job_time shaderText throws", "ok": False, "error": "shaderText() threw: boom", "run_calls": 0},
    ]
    ok_jtst, je_jtst = judge_stub_job_time_shader_text_checks(good_jtst)
    outcomes.append(MutantOutcome("meta", "RIGHT stub job_time shaderText checks accepted (gap 25)", True, True, ok_jtst, "valid 3 cases", "OK" if ok_jtst else "; ".join(je_jtst), "PASS"))
    for lbl_jtst, obj_jtst in (
        ("stub job_time shaderText empty rejected (gap 25)", []),
        ("stub job_time shaderText missing 1 case rejected (gap 25)", good_jtst[:2]),
        ("stub job_time shaderText missing run_calls rejected (gap 25)", [{k: v for k, v in good_jtst[0].items() if k != "run_calls"}, *good_jtst[1:]]),
    ):
        ok_jj, je_jj = judge_stub_job_time_shader_text_checks(obj_jtst)
        outcomes.append(MutantOutcome("meta", lbl_jtst, True, False, ok_jj, "complete valid cases", "; ".join(je_jj), "FAIL"))

    # Points 35 & 36: canonical decimal integer text parser
    outcomes.append(MutantOutcome("meta", "RIGHT canonical uint strings ('0', '97999993000000')", True, True, parse_canonical_uint_str("0") == 0 and parse_canonical_uint_str("97999993000000") == 97999993000000, "canonical ASCII digits", "OK", "PASS"))
    for bad_lbl, bad_val in (
        ("plain int 5 rejected (point 35/36)", 5),
        ("leading zero '0005' rejected (point 35/36)", "0005"),
        ("double zero '00' rejected (point 35/36)", "00"),
        ("plus sign '+5' rejected (point 35/36)", "+5"),
        ("space ' 5' rejected (point 35/36)", " 5"),
        ("underscore '1_000' rejected (point 35/36)", "1_000"),
        ("unicode digit rejected (point 35/36)", "\u0665"),
        ("trailing newline '5\\n' rejected (point 35/36)", "5\n"),
    ):
        outcomes.append(MutantOutcome("meta", bad_lbl, True, False, parse_canonical_uint_str(bad_val) is not None, "canonical ASCII digits", repr(bad_val), "FAIL"))
    return outcomes


def _check_t8_triple(table, secret_seed: int, refs64: list[tuple], mut: dict | None = None) -> CheckResult:
    configs = [
        ("8a", RunSettings(seed=secret_seed, photons=1000, start_energy=ELECTRON_MASS_KEV, beam_size=10.0)),
        ("8b", RunSettings(seed=secret_seed, photons=1000, start_energy=30.0, beam_size=4.0)),
        ("8c", RunSettings(seed=secret_seed, photons=1000, start_energy=511.0, beam_size=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)),
    ]
    failed = []
    summaries = []
    for (lbl, cfg), (ref_out, ref_dbg) in zip(configs, refs64):
        got = simulate(cfg, table, mode="f32", mut=mut)
        r = check_test8_record(got, ref_out, ref_dbg, label=lbl)
        summaries.append(f"{lbl}:{'PASS' if r.passed else 'FAIL'}({r.measured})")
        if not r.passed:
            failed.append(r)
    return CheckResult(
        test="8",
        name="Photon by photon (3 beams)",
        passed=len(failed) == 0,
        limit=configs[0] and failed[0].limit if failed else "all 3 beams within limits",
        measured=" | ".join(summaries),
        expected="all 3 pass",
    )


def run_t8_selftests(
    table: np.ndarray,
    secret8: int | None = None,
) -> tuple[int, list[MutantOutcome], dict[str, Any]]:
    """Point 14: draw a fresh secret seed in [4,000,000, 4,294,967,295] for Test 8 and run all group-8 checks."""
    if secret8 is None:
        secret8 = 4_000_000 + secrets.randbelow(2**32 - 4_000_000)
    t8_meta: dict[str, Any] = {
        "seed": secret8,
        "inputs": {
            "secret8": secret8,
            "beams": [
                {"id": "8a", "startEnergy": ELECTRON_MASS_KEV, "beamSize": 10.0},
                {"id": "8b", "startEnergy": 30.0, "beamSize": 4.0},
                {"id": "8c", "startEnergy": 511.0, "beamSize": 20.0, "face": [2.0, -1.0, 0.0], "direction": [0.353553, 0.353553, 0.866025], "cutoff": 100.0},
            ],
        },
    }
    t8_configs = [
        RunSettings(seed=secret8, photons=1000, start_energy=ELECTRON_MASS_KEV, beam_size=10.0),
        RunSettings(seed=secret8, photons=1000, start_energy=30.0, beam_size=4.0),
        RunSettings(seed=secret8, photons=1000, start_energy=511.0, beam_size=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0),
    ]
    t8_refs = [simulate(cfg, table, mode="f64", record_step1_debug=True) for cfg in t8_configs]
    t8_outcomes: list[MutantOutcome] = []

    def add8(version: str, added: bool, exp_pass: bool, res: CheckResult) -> None:
        t8_outcomes.append(
            MutantOutcome(
                test="8",
                version=version,
                added=added,
                expected_pass=exp_pass,
                got_pass=res.passed,
                limit=res.limit,
                measured=res.measured,
                expected="PASS" if exp_pass else "FAIL",
            )
        )

    add8("RIGHT reference", False, True, _check_t8_triple(table, secret8, t8_refs))
    add8("same word for path and type", False, False, _check_t8_triple(table, secret8, t8_refs, {"same_path_type": True}))
    add8("same word for type and turn angle", False, False, _check_t8_triple(table, secret8, t8_refs, {"same_type_phi": True}))
    add8("same word for path and turn angle", False, False, _check_t8_triple(table, secret8, t8_refs, {"same_path_phi": True}))
    add8("same word for type and turn angle from step 2 on", False, False, _check_t8_triple(table, secret8, t8_refs, {"same_type_phi_step2": True}))
    add8("turn angle only from 0 to pi", False, False, _check_t8_triple(table, secret8, t8_refs, {"phi_half": True}))
    add8("vacuum treated as water", False, False, _check_t8_triple(table, secret8, t8_refs, {"vacuum_as_water": True}))
    add8("0.0001 cm added to every flight", False, False, _check_t8_triple(table, secret8, t8_refs, {"path_bias": 0.0001}))
    add8("tilted beam starts straight in front of face", False, False, _check_t8_triple(table, secret8, t8_refs, {"tilted_straight_start": True}))
    add8("beam width always 10 cm if > 0", False, False, _check_t8_triple(table, secret8, t8_refs, {"beam_always_10_if_pos": True}))
    add8("beam width never above 10 cm", False, False, _check_t8_triple(table, secret8, t8_refs, {"beam_never_above_10": True}))
    add8("beam width never below 10 cm", False, False, _check_t8_triple(table, secret8, t8_refs, {"beam_never_below_10": True}))
    add8("Compton hit not counted at cutoff", False, False, _check_t8_triple(table, secret8, t8_refs, {"skip_compton_at_cutoff": True}))

    def _check_t8_clone(mut_c: dict) -> CheckResult:
        configs = [
            ("8a", RunSettings(seed=secret8, photons=1000, start_energy=ELECTRON_MASS_KEV, beam_size=10.0)),
            ("8b", RunSettings(seed=secret8, photons=1000, start_energy=30.0, beam_size=4.0)),
            ("8c", RunSettings(seed=secret8, photons=1000, start_energy=511.0, beam_size=20.0, face=(2.0, -1.0, 0.0), direction=(0.353553, 0.353553, 0.866025), cutoff=100.0)),
        ]
        failed = []
        summaries = []
        for (lbl, cfg), (ref_out, ref_dbg) in zip(configs, t8_refs):
            got = _clone_mut(simulate(cfg, table, mode="f32"), mut_c)
            r = check_test8_record(got, ref_out, ref_dbg, label=lbl)
            summaries.append(f"{lbl}:{'PASS' if r.passed else 'FAIL'}({r.measured})")
            if not r.passed:
                failed.append(r)
        return CheckResult("8", "Photon by photon (3 beams)", len(failed) == 0, failed[0].limit if failed else "all 3 beams within limits", " | ".join(summaries), "all 3 pass")

    add8("start shifted 0.001 cm (record only)", True, False, _check_t8_clone({"record_start_x_shift": 0.001}))
    add8("record place shifted 0.01 cm", True, False, _check_t8_triple(table, secret8, t8_refs, {"record_place_shift": 0.01}))
    add8("record path shifted 0.01 cm", True, False, _check_t8_clone({"record_path_shift": 0.01}))
    add8("record slice off by 1", True, False, _check_t8_triple(table, secret8, t8_refs, {"record_slice_offset": 1}))
    # Gap 18: record_flip_type flips ONLY type 2 -> 1, so every failing beam MUST fail ONLY on type_bad=...
    flip_summaries: list[str] = []
    flip_failed_beams = 0
    flip_only_type = True
    for (lbl_f, cfg_f), (ref_out_f, ref_dbg_f) in zip(
        (("8a", t8_configs[0]), ("8b", t8_configs[1]), ("8c", t8_configs[2])),
        t8_refs,
    ):
        r_f = check_test8_record(simulate(cfg_f, table, mode="f32", mut={"record_flip_type": True}), ref_out_f, ref_dbg_f, label=lbl_f)
        flip_summaries.append(f"{lbl_f}:{'PASS' if r_f.passed else 'FAIL'}({r_f.measured})")
        if not r_f.passed:
            flip_failed_beams += 1
            e_only = r_f.measured.split(" | ", 1)[1] if " | " in r_f.measured else ""
            if (not e_only.startswith("type_bad=")) or ("; " in e_only):
                flip_only_type = False
    flip_ok_fail = (flip_failed_beams >= 1) and flip_only_type
    add8(
        "record type flipped",
        True,
        False,
        CheckResult("8", "Photon by photon (3 beams)", not flip_ok_fail, "start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters", " | ".join(flip_summaries), "FAIL on type_bad only"),
    )
    add8("record without the photon number", True, False, _check_t8_clone({"record_zero_word0": True}))
    add8("record cosine biased 0.001", True, False, _check_t8_triple(table, secret8, t8_refs, {"record_cos_bias": 0.001}))
    add8("record dir biased 0.01", True, False, _check_t8_triple(table, secret8, t8_refs, {"record_dir_bias": 0.01}))
    add8("left counter off by 1", True, False, _check_t8_triple(table, secret8, t8_refs, {"left_counter_bias": 1}))
    # Point 17: dynamically pick a photon without a first scatter in the run (seed-independent!)
    add8("NaN in word 10 of non-scattered photon", True, False, _check_t8_clone({"record_no_scat_nan": True}))
    add8("nonzero word 10 on non-scattered photon", True, False, _check_t8_clone({"record_no_scat_nonzero": True}))
    # Point 18 / 14: search all 1,000 photons of beam 8a for an f32 place1.z within f32 limit but outside f64 limit (no fallback)
    ref8a_out, ref8a_dbg = t8_refs[0]
    got8a_p18 = simulate(t8_configs[0], table, mode="f32")
    p18_dbg32 = {
        "start": ref8a_out.record[:, 1:4].view(np.float32).astype(np.float64),
        "path1": ref8a_out.record[:, 4].view(np.float32).astype(np.float64),
        "place1": ref8a_out.record[:, 5:8].view(np.float32).astype(np.float64),
        "u_type": ref8a_dbg["u_type"],
        "p_type": ref8a_dbg["p_type"],
        "min_margin": ref8a_dbg["min_margin"],
        "cos1": ref8a_out.record[:, 10].view(np.float32).astype(np.float64),
        "dir1": ref8a_out.record[:, 11:14].view(np.float32).astype(np.float64),
    }
    p18_found: tuple[int, np.float32, CheckResult, CheckResult] | None = None
    for i in range(ref8a_out.record.shape[0]):
        r64 = float(ref8a_dbg["place1"][i, 2])
        r32 = float(ref8a_out.record[i, 7].view(np.float32))
        tol64 = 0.0001 * abs(float(ref8a_dbg["path1"][i])) + 0.00001
        tol32 = 0.0001 * abs(float(p18_dbg32["path1"][i])) + 0.00001
        cands = []
        for edge in (r32 - tol32, r32 + tol32):
            e32 = np.float32(edge)
            cands.extend([
                e32,
                np.nextafter(e32, np.float32(-np.inf)),
                np.nextafter(e32, np.float32(np.inf)),
            ])
        orig_w7 = got8a_p18.record[i, 7]
        for cand in cands:
            cf = float(cand)
            if abs(cf - r32) <= tol32 and abs(cf - r64) > tol64:
                got8a_p18.record[i, 7] = cand.view(np.uint32)
                res64 = check_test8_record(got8a_p18, ref8a_out, ref8a_dbg, label="8a")
                res32 = check_test8_record(got8a_p18, ref8a_out, p18_dbg32, label="8a")
                got8a_p18.record[i, 7] = orig_w7
                err64 = res64.measured.split(" | ", 1)[1] if " | " in res64.measured else ""
                if (not res64.passed) and err64.startswith("place_ratio=") and ("; " not in err64) and res32.passed:
                    p18_found = (i, cand, res64, res32)
                    break
        if p18_found is not None:
            break
    if p18_found is not None:
        p18_idx, p18_cand, res64, res32 = p18_found
        res_p18 = CheckResult(
            test="8a",
            name="Photon by photon",
            passed=res64.passed,
            limit=res64.limit,
            measured=f"idx={p18_idx}, cand={float(p18_cand):.9g}, f32={'PASS' if res32.passed else 'FAIL'} | {res64.measured}",
            expected=res64.expected,
        )
        add8("uses 64-bit expectation not float32 record", True, False, res_p18)
    else:
        add8(
            "uses 64-bit expectation not float32 record",
            True,
            False,
            CheckResult(
                test="8a",
                name="Photon by photon",
                passed=True,
                limit="find f32 photon within f32 tol and outside f64 tol",
                measured="no qualifying f32 boundary photon found in 1000 photons",
                expected="FAIL on place_ratio only",
            ),
        )

    return secret8, t8_outcomes, t8_meta


def run_all_selftests() -> tuple[int, list[MutantOutcome], dict[str, dict[str, Any]]]:
    """Run right reference and every §9.4 + added wrong version at FULL §9.3 photon counts."""
    table = load_table()
    outcomes: list[MutantOutcome] = []
    group_meta: dict[str, dict[str, Any]] = {}

    def add(test: str, version: str, added: bool, exp_pass: bool, res: CheckResult) -> None:
        outcomes.append(
            MutantOutcome(
                test=test,
                version=version,
                added=added,
                expected_pass=exp_pass,
                got_pass=res.passed,
                limit=res.limit,
                measured=res.measured,
                expected="PASS" if exp_pass else "FAIL",
            )
        )

    # Check counts(510.99891) == 2,143,284,736 (section 9.4)
    from reference import counts_vec
    c511 = int(counts_vec(np.array([np.float32(ELECTRON_MASS_KEV)], dtype=np.float32), np.float32)[0])
    group_meta["9.4"] = {"seed": 0, "inputs": {"startEnergy": ELECTRON_MASS_KEV}}
    add(
        "9.4",
        "counts(510.99891) f32 rounding",
        False,
        True,
        CheckResult("9.4", "counts(510.99891)", c511 == 2_143_284_736, "==2143284736", str(c511), "2143284736"),
    )

    # --- Test 1: Philox ---
    t1_seed, t1_in = _make_t1_inputs()
    group_meta["1"] = {"seed": t1_seed, "inputs": {"t1_secret_seed": t1_seed, "n_random": 4096}}
    add("1", "RIGHT reference", False, True, _eval_t1(t1_in))
    add("1", "7 rounds instead of 10", False, False, _eval_t1(t1_in, rounds=7))
    add("1", "two key steps swapped", False, False, _eval_t1(t1_in, k0=PHILOX_K1, k1=PHILOX_K0))
    add("1", "1 official word bit flipped", True, False, _eval_t1(t1_in, corrupt_off_only=True))
    add("1", "1 random word bit flipped", True, False, _eval_t1(t1_in, corrupt_rand_only=True))

    # --- Test 2: unit() ---
    group_meta["2"] = {"seed": planned_seed(2), "inputs": {"values": [0, 0xFFFFFFFF]}}
    def _eval_t2(add_half: bool, u0_override: float | None = None, umax_override: float | None = None) -> CheckResult:
        arr = np.array([0, 0xFFFFFFFF], dtype=np.uint32)
        u = unit_vec(arr, np.float32, add_half=add_half)
        u0 = float(u[0]) if u0_override is None else u0_override
        um = float(u[1]) if umax_override is None else umax_override
        return check_test2_unit(u0, um)

    add("2", "RIGHT reference", False, True, _eval_t2(True))
    add("2", "without +0.5", False, False, _eval_t2(False))
    add("2", "u(0) wrong only", True, False, _eval_t2(True, u0_override=0.0))
    add("2", "u(max) wrong only", True, False, _eval_t2(True, umax_override=1.0))

    # --- Test 4: Table ---
    group_meta["4"] = {"seed": planned_seed(4), "inputs": {"grid_points": 256, "midpoints": 255, "edges": [10.0, 512.0]}}
    add("4", "RIGHT reference", False, True, _eval_t4(table))
    add("4", "row not kept to 254 (log +2 ULP, oob=0)", False, False, _eval_t4(table, clamp=False, log_ulp_bias=2, oob_zero=True))
    add("4", "photoelectric x 1.5", False, False, _eval_t4(table, pe_scale=1.5))
    add("4", "no straight line between rows", False, False, _eval_t4(table, linear=False))
    add("4", "Klein-Nishina formula instead of table", False, False, _eval_t4(table, kn=True))
    add("4", "one table entry corrupted", True, False, _eval_t4(table, corrupt_tab=True))
    add("4", "mu at 10 keV off 0.05%", True, False, _eval_t4(table, edge10_bias=1.0005))
    add("4", "mu halfway off 0.005%", True, False, _eval_t4(table, half_bias=1.00005))

    # --- Test 5: Dose counter ---
    group_meta["5"] = {"seed": planned_seed(5), "inputs": {"threads": 1 << 20, "blocks": 64, "jobs": 4096}}
    add("5", "RIGHT reference", False, True, _eval_t5())
    add("5", "no carry to high word", False, False, _eval_t5(carry=False))
    add("5", "0xffffffff+1 wrong", True, False, _eval_t5(drop_overflow=True))
    add("5", "0+0 wrong", True, False, _eval_t5(drop_zero=True))
    add("5", "3x2143284736 wrong", True, False, _eval_t5(bad_3x=True))
    add("5", "one-counter sum off by 1", True, False, _eval_t5(bad_one=True))
    add("5", "mod-30 counter off by 1", True, False, _eval_t5(bad_mod30=True))
    add("5", "4096 jobs off by 1", True, False, _eval_t5(bad_jobs=True))

    # --- Test 6: Photon numbers ---
    group_meta["6"] = {"seed": planned_seed(6), "inputs": {"photons": 4_194_304, "job_size": 100_000}}
    add("6", "RIGHT reference", False, True, _eval_t6())
    add("6", "end of job not checked", False, False, _eval_t6(check_end=False))
    add("6", "photon number off by 1", True, False, _eval_t6(off_by_one=True))
    add("6", "size mismatch (4194303)", True, False, check_test6_photon_numbers(np.ones(4_194_303, dtype=np.uint32), 4_194_304))

    # --- Test 7: Start square ---
    group_meta["7"] = {"seed": planned_seed(7), "inputs": {"photons": 1_000_000, "beam_size": 10.0}}
    add("7", "RIGHT reference", False, True, _eval_t7())
    add("7", "beam 10.2 cm wide", False, False, _eval_t7(beam_width=10.2))
    add("7", "x and y from same word", False, False, _eval_t7(same_xy=True))
    add("7", "beam 10.01 cm wide (bounds only)", True, False, _eval_t7(beam_width=10.01))

    # --- Test 8: Photon by photon (secret seed drawn at test time, point 14) ---
    _, t8_outcomes, t8_meta = run_t8_selftests(table)
    group_meta["8"] = t8_meta
    outcomes.extend(t8_outcomes)

    # --- Heavy 14M simulations run in parallel across CPU cores (exact seeds & photon counts) ---
    s9 = RunSettings(seed=planned_seed(9), photons=14_000_000, start_energy=ELECTRON_MASS_KEV)
    s12 = RunSettings(seed=planned_seed(12), photons=14_000_000)
    s13 = RunSettings(seed=planned_seed(13), photons=14_000_000, cutoff=100.0)
    s18 = RunSettings(seed=planned_seed(18), photons=14_000_000, start_energy=100.0, beam_size=0.0, face=(0.0, 0.0, 0.0), direction=(0.6, 0.0, 0.8))
    t20_cfg = [
        ("+z", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        ("-z", (0.0, 0.0, 30.0), (0.0, 0.0, -1.0)),
        ("+x", (-15.0, 0.0, 15.0), (1.0, 0.0, 0.0)),
        ("-x", (15.0, 0.0, 15.0), (-1.0, 0.0, 0.0)),
        ("+y", (0.0, -15.0, 15.0), (0.0, 1.0, 0.0)),
        ("-y", (0.0, 15.0, 15.0), (0.0, -1.0, 0.0)),
    ]
    heavy_jobs: list[tuple] = [
        ("ref9", s9, "f64", 1_000_000, None),
        ("out9_ok", s9, "f32", 1_000_000, None),
        ("out9_vac", s9, "f32", 1_000_000, {"vacuum_as_water": True, "vacuum_lost": True}),
        ("out9_ins", s9, "f32", 1_000_000, {"box_border_inset": 0.001}),
        ("out12_ok", s12, "f32", 1_000_000, None),
        ("out12_pe", s12, "f32", 1_000_000, {"pe_scale": 1.5}),
        ("out12_sp", s12, "f32", 1_000_000, {"same_path_type": True}),
        ("out13_ok", s13, "f32", 1_000_000, None),
        ("out13_10", s13, "f32", 1_000_000, {"cutoff_fixed_10": True}),
        ("out13_105", s13, "f32", 1_000_000, {"cutoff_scale": 1.05}),
        ("out18_ok", s18, "f32", 1_000_000, None),
        ("out18_z", s18, "f32", 1_000_000, {"path_along_z": True}),
    ]
    for i, (_, fc, dr) in enumerate(t20_cfg):
        cfg_i = RunSettings(seed=planned_seed(20, i), photons=14_000_000, beam_size=0.0, face=fc, direction=dr)
        heavy_jobs.append((f"t20_ok_{i}", cfg_i, "f32", 1_000_000, None))
        heavy_jobs.append((f"t20_x14_{i}", cfg_i, "f32", 1_000_000, {"box_x_max": 14.0}))

    print(f"  running {len(heavy_jobs)} full 14M-photon simulations across 8 workers...", file=sys.stderr, flush=True)
    heavy_res: dict[str, RunOutput] = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key, out in pool.map(_sim_worker, heavy_jobs):
            heavy_res[key] = out

    # --- Test 9: Photons without a hit (14M) ---
    group_meta["9"] = {"seed": planned_seed(9), "inputs": {"photons": 14_000_000, "startEnergy": ELECTRON_MASS_KEV}}
    ref9 = heavy_res["ref9"]
    out9_ok = heavy_res["out9_ok"]
    add("9", "RIGHT reference", False, True, check_test9_no_hit(out9_ok, ref9))
    add("9", "vacuum as water, lost", False, False, check_test9_no_hit(heavy_res["out9_vac"], ref9))
    add("9", "box borders 0.001 cm too far in", False, False, check_test9_no_hit(heavy_res["out9_ins"], ref9))
    add("9", "no-hit share off 0.6%", True, False, check_test9_no_hit(_clone_mut(out9_ok, {"no_hit_scale": 1.006}), ref9))
    add("9", "first hits swap 200 between slice 0/1", True, False, check_test9_no_hit(_clone_mut(out9_ok, {"first_hits_swap01": 200}), ref9))
    # Gap 6: right numbers for test 9, but word 2260 = 1 -> test9_counters status MUST be FAIL
    out9_e1 = _clone_mut(out9_ok, {"error_word_set": (0, 1)})
    r9_e1 = check_test9_no_hit(out9_e1, ref9)
    inv9_e1 = check_run_invariants(out9_e1, RunSettings(seed=planned_seed(9), photons=14_000_000), label="14_9")
    t9_st_e1 = test9_counters_status(r9_e1.passed, inv9_e1.passed)
    add("9", "word 2260=1 forces test9_counters FAIL (gap 6)", True, False, CheckResult("9", "test9_counters status", t9_st_e1 == "PASS", "both 9 and 14_9 PASS", f"r9={r9_e1.passed}, inv9={inv9_e1.passed}, status={t9_st_e1}", "FAIL"))

    # --- Test 10: Scatter angle (4 x 4M) ---
    group_meta["10"] = {"seed": planned_seed(10), "inputs": {"energies": list(TEST10_REQUIRED_ENERGIES), "photons_per_energy": 4_000_000}}
    add("10", "RIGHT reference", False, True, _eval_t10())
    add("10", "u1 and u2 from same word", False, False, _eval_t10(same_u1_u2=True))
    add("10", "gives up after 8 tries", False, False, _eval_t10(max_tries=8))
    add("10", "new energy off 0.001%", True, False, _eval_t10(energy_bias=1.00001))
    add("10", "1 of 16M returns ok=False", True, False, _eval_t10(force_fail_one=True))
    # Point 40: cosine outside [-1, 1] (and negative expected energy) must fail ONLY on bad_ok
    # Compute the 16M scatter photons once, then flip one photon for each check
    ph10 = np.arange(4_000_000, dtype=np.uint32)
    seed10 = planned_seed(10)
    c_l10, e_l10, ok_l10 = [], [], []
    for E_i in TEST10_REQUIRED_ENERGIES:
        ea = np.full(4_000_000, np.float32(E_i), dtype=np.float32)
        cc, en, okk, _ = scatter_vec(ph10, 1, ea, seed10, "f32")
        c_l10.append(cc); e_l10.append(en); ok_l10.append(okk)
    idx_511 = list(TEST10_REQUIRED_ENERGIES).index(511.0)
    c_l10[idx_511][0] = np.float32(3.0)
    e_l10[idx_511][0] = np.float32(511.0)
    ok_l10[idx_511][0] = True
    r10_c3 = check_test10_scatter(list(TEST10_REQUIRED_ENERGIES), c_l10, e_l10, ok_l10)
    r10_c15_e = 511.0 / (1.0 + (511.0 / ELECTRON_MASS_KEV) * (1.0 - 1.5))
    c_l10[idx_511][0] = np.float32(1.5)
    e_l10[idx_511][0] = np.float32(r10_c15_e)
    ok_l10[idx_511][0] = True
    r10_c15 = check_test10_scatter(list(TEST10_REQUIRED_ENERGIES), c_l10, e_l10, ok_l10)
    c3_only_badok = (not r10_c3.passed) and ("bad_ok=1" in r10_c3.measured)
    c15_only_badok = (not r10_c15.passed) and ("bad_ok=1" in r10_c15.measured)
    add("10", "cos=3 with E=511 fails on bad_ok (point 40)", True, False, CheckResult("10", "cos=3 E=511", not c3_only_badok, r10_c3.limit, r10_c3.measured, "FAIL on bad_ok=1"))
    add("10", "cos=1.5 with matching E fails on bad_ok (point 40)", True, False, CheckResult("10", "cos=1.5 matching E", not c15_only_badok, r10_c15.limit, r10_c15.measured, "FAIL on bad_ok=1"))
    # Point 19: verify exact 64-bit Klein-Nishina bin edges give expected 80,000.000 (within 0.001) in bin 0 & 49
    max_bin_err = 0.0
    for E_chk in TEST10_REQUIRED_ENERGIES:
        k_chk = E_chk / ELECTRON_MASS_KEV
        pdf_chk = lambda c, k=k_chk: (1.0 / (1.0 + k * (1.0 - c))) ** 2 * ((1.0 / (1.0 + k * (1.0 - c))) + (1.0 + k * (1.0 - c)) - 1.0 + c * c)
        tot_chk, _ = integrate.quad(pdf_chk, -1.0, 1.0, epsabs=1e-14, epsrel=1e-13)
        edges_chk = kn_cdf_edges(E_chk, 50)
        for bi in (0, 49):
            pb, _ = integrate.quad(pdf_chk, float(edges_chk[bi]), float(edges_chk[bi + 1]), epsabs=1e-14, epsrel=1e-13)
            max_bin_err = max(max_bin_err, abs(4_000_000.0 * (pb / tot_chk) - 80_000.0))
    add("10", "exact 64-bit KN bin borders (exp=80000)", True, True, CheckResult("10", "KN exact bin borders", max_bin_err < 0.001, "|exp-80000|<0.001", f"max_err={max_bin_err:.2e}", "<0.001"))

    # --- Test 11a: Direction small (9 x 1M + 100k + 2) ---
    group_meta["11a"] = {"seed": planned_seed(11), "inputs": {"n_dirs": 9, "n_per_dir": 1_000_000, "n_near_nz": 100_000}}
    add("11a", "RIGHT reference", False, True, _eval_t11a())
    add("11a", "turns as if always along z", False, False, _eval_t11a(always_z=True))
    add("11a", "g is always 1", False, False, _eval_t11a(g_always_one=True))
    add("11a", "old dot new off 0.0008 (dot only)", True, False, _eval_t11a(add_dot_bias=0.0008))
    add("11a", "phi shifted 0.01 rad (comp only)", True, False, _eval_t11a(phi_shift=0.01))
    add("11a", "phi + 0.0009*cos(18*phi)/s (chi2 only)", True, False, _eval_t11a(phi_chi2_bump=0.0009))
    # Point 20: near-pole cosines |c| in [0.999999, 1) must NOT be excluded from 36-bin chi2
    n_p20 = 20_000
    c_p20 = np.full(n_p20, np.float32(1.0 - 5e-7), dtype=np.float32)  # 0.9999995, strictly < 1
    phi_p20 = np.linspace(-PI, PI, n_p20, endpoint=False, dtype=np.float64).astype(np.float32)
    dx_p20 = np.zeros(n_p20, dtype=np.float32)
    dy_p20 = np.zeros(n_p20, dtype=np.float32)
    dz_p20 = np.ones(n_p20, dtype=np.float32)
    # Biased phi=0 at |c|=0.9999995 -> previously excluded (chi2=0 PASS), now caught (chi2>>89.9 FAIL)!
    gx_b, gy_b, gz_b, _ = turn_vec(dx_p20, dy_p20, dz_p20, c_p20, np.zeros(n_p20, dtype=np.float32), "f32")
    add("11a", "near-pole |cos|=0.9999995 biased phi caught", True, False, check_test11a_turn([(0.0, 0.0, 1.0)], [c_p20], [np.zeros(n_p20, dtype=np.float32)], [(gx_b, gy_b, gz_b)], allow_no_near_nz=True))
    # Uniform phi at |c|=0.9999995 -> still PASS
    gx_u, gy_u, gz_u, _ = turn_vec(dx_p20, dy_p20, dz_p20, c_p20, phi_p20, "f32")
    add("11a", "RIGHT near-pole |cos|=0.9999995 uniform phi", True, True, check_test11a_turn([(0.0, 0.0, 1.0)], [c_p20], [phi_p20], [(gx_u, gy_u, gz_u)], allow_no_near_nz=True))

    # Point 41: azimuth bias ONLY in the 100,000 near -z batch (passes dot and comp, fails ONLY on chi2!)
    n_nz41 = 100_000
    seed11 = planned_seed(11)
    ph41 = np.arange(n_nz41, dtype=np.uint32)
    wx41, wy41, wz41, ww41 = draws_vec(ph41, 20, 0, seed11)
    rho41 = 10.0 ** (-7.0 + 6.0 * unit_vec(wx41, np.float64))
    ang41 = 2.0 * PI * unit_vec(wy41, np.float64)
    dxa41 = (rho41 * np.cos(ang41)).astype(np.float32)
    dya41 = (rho41 * np.sin(ang41)).astype(np.float32)
    dza41 = (-np.sqrt(1.0 - rho41 * rho41)).astype(np.float32)
    cnz41 = (np.float32(2.0) * unit_vec(wz41, np.float32) - np.float32(1.0)).astype(np.float32)
    phinz41 = (np.float32(PI) * (np.float32(2.0) * unit_vec(ww41, np.float32) - np.float32(1.0))).astype(np.float32)
    # Checker row 41 recipe: in each half of a bin, nudge phi toward the adjacent bin when that neighbor is fuller,
    # by 0.000989 / (max(|cos phi|, |sin phi|) * max(0.01, sin theta)), leaving over-cap rows unchanged.
    bin_w41 = 2.0 * PI / 36.0
    u41 = (phinz41.astype(np.float64) + PI) / bin_w41
    bins41 = np.clip(np.floor(u41).astype(np.int64), 0, 35)
    frac41 = u41 - bins41
    cnts41 = np.bincount(bins41, minlength=36)
    dl41 = cnts41[(bins41 - 1) % 36] - cnts41[bins41]
    dr41 = cnts41[(bins41 + 1) % 36] - cnts41[bins41]
    sgn41 = np.where((frac41 < 0.5) & (dl41 > 0), -1.0, np.where((frac41 >= 0.5) & (dr41 > 0), 1.0, 0.0))
    s_th41 = np.sqrt(np.maximum(0.0, 1.0 - cnz41.astype(np.float64) ** 2))
    denom41 = np.maximum(np.abs(np.cos(phinz41.astype(np.float64))), np.abs(np.sin(phinz41.astype(np.float64)))) * np.maximum(0.01, s_th41)
    phinz41_b = (phinz41.astype(np.float64) + sgn41 * 0.000989 / denom41).astype(np.float32)
    gx41r, gy41r, gz41r, _ = turn_vec(dxa41, dya41, dza41, cnz41, phinz41, "f32")
    gx41, gy41, gz41, _ = turn_vec(dxa41, dya41, dza41, cnz41, phinz41_b, "f32")
    ex41, ey41, ez41, _ = turn_vec(dxa41.astype(np.float64), dya41.astype(np.float64), dza41.astype(np.float64), cnz41.astype(np.float64), phinz41.astype(np.float64), "f64")
    comp_err41 = np.maximum(np.maximum(np.abs(gx41.astype(np.float64) - ex41), np.abs(gy41.astype(np.float64) - ey41)), np.abs(gz41.astype(np.float64) - ez41))
    over41 = comp_err41 > 0.000998
    gx41[over41] = gx41r[over41]
    gy41[over41] = gy41r[over41]
    gz41[over41] = gz41r[over41]
    r_41 = check_test11a_turn([(dxa41, dya41, dza41)], [cnz41], [phinz41], [(gx41, gy41, gz41)])
    # Also note RIGHT near -z batch chi2 directly in output
    r_41_ok = check_test11a_turn([(dxa41, dya41, dza41)], [cnz41], [phinz41], [(gx41r, gy41r, gz41r)])
    add("11a", "RIGHT near -z batch uniform phi (point 41)", True, True, r_41_ok)
    add("11a", "near -z biased phi caught by chi2 only (point 41)", True, False, r_41)
    # Point 41: harness nearNzChi2 must be present and a finite number (missing, null, text, bool, 95.05 all FAIL)
    add("11a", "RIGHT nearNzChi2=34.44 accepted (point 41)", True, True, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": 34.44}))
    add("11a", "nearNzChi2 missing rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0}))
    add("11a", "nearNzChi2 null rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": None}))
    add("11a", "nearNzChi2 text rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": "34.44"}))
    add("11a", "nearNzChi2 true rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": True}))
    add("11a", "nearNzChi2 false rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": False}))
    add("11a", "nearNzChi2=95.05 rejected (point 41)", True, False, check_test11a_harness({"worstDot": 0.0, "worstComp": 0.0, "worstChi2": 30.0, "nearNzChi2": 95.05}))
    add("11a", "omitting near_nz_chi2 in summary rejected (point 41)", True, False, check_test11a_summary(0.0, 0.0, 30.0))

    # --- Test 11b: Direction engine (200k tilted 30 deg to x) ---
    d30 = (0.5, 0.0, math.sqrt(3.0) / 2.0)
    group_meta["11b"] = {"seed": planned_seed(11), "inputs": {"photons": 200_000, "direction": list(d30)}}
    s11b = RunSettings(seed=planned_seed(11), photons=200_000, beam_size=0.0, direction=d30)
    add("11b", "RIGHT reference", False, True, check_test11b_engine(simulate(s11b, table, "f32"), d30))
    add("11b", "turns as if always along z", True, False, check_test11b_engine(simulate(s11b, table, "f32", mut={"turn_always_z": True}), d30))
    # Point 42: row 42 boundary photon where unrounded d30 passes (0.000499998) but f32-rounded d30 fails (0.000500006)
    out11b_bdy = simulate(s11b, table, "f32")
    rec_bdy = out11b_bdy.record.copy()
    z42 = np.float32(0.5008)
    y42 = np.float32(math.sqrt(1.0 - float(z42) * float(z42)))
    c42 = np.float32(0.4342055320739746)
    rec_bdy[0, 9] = np.uint32(1)
    rec_bdy[0, 10] = c42.view(np.uint32)
    rec_bdy[0, 11] = np.float32(0.0).view(np.uint32)
    rec_bdy[0, 12] = y42.view(np.uint32)
    rec_bdy[0, 13] = z42.view(np.uint32)
    out11b_bdy.record = rec_bdy
    add("11b", "boundary photon fails with f32-rounded direction (point 42)", True, False, check_test11b_engine(out11b_bdy, d30))

    # --- Test 12: Hit counts (14M) ---
    group_meta["12"] = {"seed": planned_seed(12), "inputs": {"photons": 14_000_000}}
    out12_ok = heavy_res["out12_ok"]
    add("12", "RIGHT reference", False, True, check_test12_hits(out12_ok))
    add("12", "photoelectric x 1.5", False, False, check_test12_hits(heavy_res["out12_pe"]))
    add("12", "same word for path and type", False, False, check_test12_hits(heavy_res["out12_sp"]))
    add("12", "compton off 0.2%", True, False, check_test12_hits(_clone_mut(out12_ok, {"compton_scale": 1.002})))
    add("12", "photoelectric off 0.5%", True, False, check_test12_hits(_clone_mut(out12_ok, {"pe_counter_scale": 1.005})))
    add("12", "escaped energy off 0.2%", True, False, check_test12_hits(_clone_mut(out12_ok, {"escaped_energy_scale": 1.002})))

    # --- Test 13: Cutoff (14M, cutoff 100 keV) ---
    group_meta["13"] = {"seed": planned_seed(13), "inputs": {"photons": 14_000_000, "cutoff": 100.0}}
    add("13", "RIGHT reference", False, True, check_test13_cutoff(heavy_res["out13_ok"]))
    add("13", "cutoff fixed at 10 keV", False, False, check_test13_cutoff(heavy_res["out13_10"]))
    add("13", "cutoff 5% too high", False, False, check_test13_cutoff(heavy_res["out13_105"]))

    # --- Test 14 / 9.2 invariants ---
    group_meta["14"] = {"seed": planned_seed(14), "inputs": {"photons": 100_000}}
    s14 = RunSettings(seed=planned_seed(14), photons=100_000)
    out14_ok = simulate(s14, table, "f32")
    add("14", "RIGHT reference", False, True, check_run_invariants(out14_ok, s14))
    add("14", "lowest 8 bits of deposit cut off", False, False, check_run_invariants(simulate(s14, table, "f32", mut={"drop_low_bits": 8}), s14))
    add("14", "dose picture one slice too deep", False, False, check_run_invariants(simulate(s14, table, "f32", mut={"picture_slice_offset": 1}), s14))
    add("14", "error word nonzero", True, False, check_run_invariants(_clone_mut(out14_ok, {"error_word_bias": (0, 1)}), s14))
    add("14", "finished mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"finished_bias": -1}), s14))
    add("14", "photon sum mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"photon_sum_bias": 1}), s14))
    add("14", "endings mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"left_counter_bias": 1}), s14))
    add("14", "first_hits+no_hit mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"no_hit_scale": 1.01}), s14))
    add("14", "header seed mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"header_seed_bias": 1}), s14))
    add("14", "header run_number mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"header_run_number_bias": 1}), s14))
    add("14", "header photons mismatch", True, False, check_run_invariants(_clone_mut(out14_ok, {"header_photons_bias": 1}), s14))
    add("14", "0xDEADBEEF filler left", True, False, check_run_invariants(_clone_mut(out14_ok, {"filler_left": True}), s14))
    # Point 11: uint64 wrap-around (+2^63 + 2^63 = 2^64 == 0 mod 2^64) caught by Python int sums
    add("14", "picture column +2^64 wrap caught", True, False, check_run_invariants(_clone_mut(out14_ok, {"u64_wrap_picture_col": True}), s14))

    # --- Test 15a: Error counters small (Point 28: real input list & all 9 words) ---
    group_meta["15a"] = {"seed": planned_seed(15), "inputs": {"t15a_bits_len": len(T15A_BITS)}}
    add("15a", "RIGHT reference", False, True, _eval_t15a())
    add("15a", "one counter never goes up", False, False, _eval_t15a(drop_word=4))
    add("15a", "check lets NaN through", False, False, _eval_t15a(bad_nan=True))
    add("15a", "boundary strict inequality", True, False, _eval_t15a(bad_boundary=True))
    add("15a", "check ignores infinity", True, False, _eval_t15a(ignore_inf=True))
    for w_idx in range(9):
        add("15a", f"word {w_idx} wrong count", True, False, _eval_t15a(wrong_word=w_idx))

    # --- Test 15 static: engine.wgsl 9 check() calls ---
    group_meta["15_static"] = {"seed": 0, "inputs": {"n_checks": len(EXPECTED_ENGINE_CHECKS)}}
    outcomes.extend(_eval_t15_static())

    # --- Section 9.1 constants check (make_table.py, exact match, hex, strings, page.ts) ---
    group_meta["constants"] = {"seed": 0, "inputs": {"languages": ["wgsl", "ts", "py"]}}
    outcomes.extend(_eval_constants_checks())

    # --- Section 9.1 verify_engine_run_meta, job_time, counters_text, T3/T10 summaries, case names, versions ---
    group_meta["meta"] = {"seed": planned_seed(17), "inputs": {"photons": 1_000_000, "photonsPerJob": 200_000}}
    group_meta["job_time"] = {"seed": planned_seed(9), "inputs": {"photons": 1000, "photonsPerJob": 1000}}
    group_meta["3"] = {"seed": planned_seed(3), "inputs": {"metrics": 8}}
    outcomes.extend(_eval_meta_checks(table))

    # --- Test 15b: Error counters engine (3 runs from §9.3, Gaps 14 & 21) ---
    group_meta["15b"] = {"seed": planned_seed(15), "inputs": {"cases": ["E=5", "T=5", "dir=(0,0,1.2)"]}}
    s15b_e5 = RunSettings(seed=planned_seed(15), photons=1000, start_energy=5.0)
    s15b_t5 = RunSettings(seed=planned_seed(15), photons=1000)
    s15b_d12 = RunSettings(seed=planned_seed(15), photons=1000, direction=(0.0, 0.0, 1.2))
    out15b_e5 = simulate(s15b_e5, table, "f32")
    out15b_t5 = simulate(s15b_t5, np.full(512, 5.0, dtype=np.float32), "f32")
    out15b_d12 = simulate(s15b_d12, table, "f32")
    ref15b_d12 = simulate(s15b_d12, table, "f64")
    add("15b", "RIGHT reference", False, True, check_test15b_engine(out15b_e5, out15b_t5, out15b_d12, ref15b_d12))
    # Point 6: Compton counted BEFORE scatter/checks -> dir=(0,0,1.2) photons stopping at w2266 still incremented compton!
    p6_ok = out15b_d12.compton >= int(out15b_d12.errors[6]) and int(out15b_d12.errors[6]) >= 700
    add("15b", "Compton counted before scatter/turn checks (point 6)", True, True, CheckResult("15b", "Compton count order", p6_ok, "compton >= w2266", f"compton={out15b_d12.compton}, w2266={int(out15b_d12.errors[6])}", "compton>=w2266"))
    add("15b", "E=5: w2260=999", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"error_word_set": (0, 999)}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "E=5: finished=1", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"finished_set": 1}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "E=5: dose nonzero", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"slice0_set": 1}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "E=5: dose +2^64 wrap caught", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"u64_wrap_slices": True}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "T=5: w2261=999", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"error_word_set": (1, 999)}), out15b_d12, ref15b_d12))
    add("15b", "T=5: finished=1", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"finished_set": 1}), out15b_d12, ref15b_d12))
    add("15b", "T=5: dose nonzero", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"slice0_set": 1}), out15b_d12, ref15b_d12))
    # Gap 14: balance energy for 699/301 and 951/49 (and passing 700/300, 950/50); vary 2266 alone (822+177=999) for sum
    e_counts_15b = int(counts_vec(np.array([np.float32(ELECTRON_MASS_KEV)], dtype=np.float32), np.float32)[0])

    def _clone_15b_balanced(base_out: RunOutput, w2266: int, fin: int) -> RunOutput:
        c = _clone_mut(base_out, {"error_word_set": (6, w2266), "finished_set": fin})
        target_e = fin * e_counts_15b
        sl_sum = sum(int(x) for x in c.counters[C_SLICE : C_SLICE + SLICES])
        if sl_sum <= target_e:
            c.counters[C_LEFT] = np.uint64(target_e - sl_sum)
        else:
            c.counters[C_SLICE : C_SLICE + SLICES] = np.uint64(0)
            c.counters[C_LEFT] = np.uint64(target_e)
        return c

    r15_699 = check_test15b_engine(out15b_e5, out15b_t5, _clone_15b_balanced(out15b_d12, 699, 301), ref15b_d12)
    r15_951 = check_test15b_engine(out15b_e5, out15b_t5, _clone_15b_balanced(out15b_d12, 951, 49), ref15b_d12)
    r15_999 = check_test15b_engine(out15b_e5, out15b_t5, _clone_mut(out15b_d12, {"error_word_set": (6, 822)}), ref15b_d12)
    add("15b", "dir=1.2: w2266=699 (fin=301)", True, False, CheckResult("15b", r15_699.name, r15_699.passed or r15_699.measured != "dir=1.2: w2266=699", r15_699.limit, r15_699.measured, "FAIL on w2266=699 only"))
    add("15b", "dir=1.2: w2266=951 (fin=49)", True, False, CheckResult("15b", r15_951.name, r15_951.passed or r15_951.measured != "dir=1.2: w2266=951", r15_951.limit, r15_951.measured, "FAIL on w2266=951 only"))
    add("15b", "dir=1.2: finished+w2266=999", True, False, CheckResult("15b", r15_999.name, r15_999.passed or r15_999.measured != "dir=1.2: fin+w2266=999", r15_999.limit, r15_999.measured, "FAIL on fin+w2266=999 only"))
    add("15b", "RIGHT dir=1.2: w2266=700 (fin=300, gap 14)", True, True, check_test15b_engine(out15b_e5, out15b_t5, _clone_15b_balanced(out15b_d12, 700, 300), ref15b_d12))
    add("15b", "RIGHT dir=1.2: w2266=950 (fin=50, gap 14)", True, True, check_test15b_engine(out15b_e5, out15b_t5, _clone_15b_balanced(out15b_d12, 950, 50), ref15b_d12))
    # Gaps 14 & 21: isolated wrong versions for the new 15 b) rules
    out15b_nostop = simulate(s15b_d12, table, "f32", mut={"continue_after_w2266": True})
    add("15b", "w2266 counts but photon not stopped", False, False, check_test15b_engine(out15b_e5, out15b_t5, out15b_nostop, ref15b_d12))
    add("15b", "E=5: other error word 2261=1", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"error_word_set": (1, 1)}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "T=5: other error word 2262=1", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"error_word_set": (2, 1)}), out15b_d12, ref15b_d12))
    add("15b", "E=5: counter 1110=1", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"counter_set": (1110, 1)}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "T=5: counter 1111=1", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"counter_set": (1111, 1)}), out15b_d12, ref15b_d12))
    add("15b", "E=5: compton=1 (finished=0)", True, False, check_test15b_engine(_clone_mut(out15b_e5, {"compton_set": 1}), out15b_t5, out15b_d12, ref15b_d12))
    add("15b", "T=5: left=1 (finished=0)", True, False, check_test15b_engine(out15b_e5, _clone_mut(out15b_t5, {"left_set": 1}), out15b_d12, ref15b_d12))
    add("15b", "dir=1.2: slice 0 has +1 count", True, False, check_test15b_engine(out15b_e5, out15b_t5, _clone_mut(out15b_d12, {"counter_set": (0, int(out15b_d12.counters[0]) + 1)}), ref15b_d12))
    out15b_len = simulate(s15b_d12, table, "f32", mut={"turn_use_length": True})
    add("15b", "turn uses length instead of length^2", False, False, check_test15b_engine(out15b_e5, out15b_t5, out15b_len, ref15b_d12))

    # --- Test 15c: High photon numbers ---
    group_meta["15c"] = {"seed": planned_seed(15), "inputs": {"first_photon": 399_980_000, "photons": 20_000, "startEnergy": 511.0}}
    s15c = RunSettings(seed=planned_seed(15), photons=20_000, first_photon=399_980_000, start_energy=511.0)
    ref15c = simulate(s15c, table, mode="f64")
    add("15c", "RIGHT reference", False, True, check_test15c_high_photon(simulate(s15c, table, "f32"), ref15c))
    add("15c", "photon number through 32-bit float", False, False, check_test15c_high_photon(simulate(s15c, table, "f32", mut={"photon_num_f32": True}), ref15c))
    add("15c", "photon number cut to 24 bits", False, False, check_test15c_high_photon(simulate(s15c, table, "f32", mut={"photon_num_24bit": True}), ref15c))

    # --- Test 16: Axes ---
    group_meta["16a"] = {"seed": planned_seed(16, 0), "inputs": {"photons": 200_000, "face": [2.0, -1.0, 0.0]}}
    group_meta["16b"] = {"seed": planned_seed(16, 1), "inputs": {"photons": 1_000_000, "startEnergy": 30.0, "cutoff": 100.0, "face": [1.9, -1.9, 0.0]}}
    group_meta["16c"] = {"seed": planned_seed(16, 2), "inputs": {"photons": 1_000_000, "startEnergy": 30.0, "cutoff": 100.0, "face": [2.1, -2.1, 0.0]}}
    group_meta["16d"] = {"seed": planned_seed(16, 0), "inputs": {"photons": 200_000, "face": [2.0, -1.0, 0.0]}}
    group_meta["16"] = {"seed": planned_seed(16, 0), "inputs": {"seeds": [planned_seed(16, 0), planned_seed(16, 1), planned_seed(16, 2)]}}
    s16a = RunSettings(seed=planned_seed(16, 0), photons=200_000, face=(2.0, -1.0, 0.0))
    ref16a = simulate(s16a, table, mode="f64")
    out16a_ok = simulate(s16a, table, mode="f32")
    add("16a", "RIGHT reference", False, True, check_test16a_axes(out16a_ok))
    add("16d", "RIGHT reference", False, True, check_test16d_vs_f64(out16a_ok, ref16a))

    s16b = RunSettings(seed=planned_seed(16, 1), photons=1_000_000, start_energy=30.0, cutoff=100.0, beam_size=0.0, face=(1.9, -1.9, 0.0))
    out16b_ok = simulate(s16b, table, "f32")
    add("16b", "RIGHT reference", False, True, check_test16b_point(out16b_ok))
    add("16b", "pe+cutoff != sum(first_hits)", True, False, check_test16b_point(_clone_mut(out16b_ok, {"pe_bias": 1})))
    add("16b", "left != no_hit", True, False, check_test16b_point(_clone_mut(out16b_ok, {"left_counter_bias": 1})))
    add("16b", "slice != first_hits * 125829120", True, False, check_test16b_point(_clone_mut(out16b_ok, {"t16b_slice0_plus1": True})))
    add("16b", "profile sum missing 1 count (sum only)", True, False, check_test16b_point(_clone_mut(out16b_ok, {"t16b_prof_sum_miss": True})))
    add("16b", "profile +2^64 wrap caught", True, False, check_test16b_point(_clone_mut(out16b_ok, {"u64_wrap_16b_prof": True})))
    add("16b", "x profile wrong bin", True, False, check_test16b_point(_clone_mut(out16b_ok, {"swap_16b_prof_x_bin": True})))
    add("16b", "y profile wrong bin", True, False, check_test16b_point(_clone_mut(out16b_ok, {"swap_16b_prof_y_bin": True})))
    add("16b", "picture wrong x bin (bin 15 instead of 16)", True, False, check_test16b_point(_clone_mut(out16b_ok, {"t16b_pic_x_bin_wrong": True})))
    add("16a", "start x out of range (7.1)", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_start_x_oob": True})))
    add("16a", "start y out of range (-6.1)", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_start_y_oob": True})))
    add("16a", "missing tails (max_x <= 5)", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_clamp_start_tails": True})))
    add("16a", "missing tails (min_y >= -5)", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_clamp_start_y_tails": True})))
    add("16a", "first hit x out of range", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_hit_x_shift": 5.0})))
    add("16a", "first hit y out of range", True, False, check_test16a_axes(_clone_mut(out16a_ok, {"record_hit_y_shift": 5.0})))
    # Point 43: first-hit tails & presence
    rec_h0 = out16a_ok.record.copy(); rec_h0[:, 5] = np.float32(0.0).view(np.uint32); rec_h0[:, 6] = np.float32(0.0).view(np.uint32)
    out16a_h0 = _clone_mut(out16a_ok, {}); out16a_h0.record = rec_h0
    add("16a", "first hits all at (0,0) (point 43)", True, False, check_test16a_axes(out16a_h0))
    rec_hx = out16a_ok.record.copy(); hx_v = rec_hx[:, 5].view(np.float32); hx_v[hx_v > 5.0] = np.float32(4.9)
    out16a_hx = _clone_mut(out16a_ok, {}); out16a_hx.record = rec_hx
    add("16a", "first hits missing max x>5 (point 43)", True, False, check_test16a_axes(out16a_hx))
    rec_hy = out16a_ok.record.copy(); hy_v = rec_hy[:, 6].view(np.float32); hy_v[hy_v < -5.0] = np.float32(-4.9)
    out16a_hy = _clone_mut(out16a_ok, {}); out16a_hy.record = rec_hy
    add("16a", "first hits missing min y<-5 (point 43)", True, False, check_test16a_axes(out16a_hy))
    rec_nh = out16a_ok.record.copy(); rec_nh[:, 8] = np.uint32(30)
    out16a_nh = _clone_mut(out16a_ok, {}); out16a_nh.record = rec_nh
    add("16a", "no first hits in record (point 43)", True, False, check_test16a_axes(out16a_nh))

    # New limit (Sabian, 2 Jan 2027): 16b and 16c no_hit <= 130 (all-escape + boundary 130/131)
    def _make_16_nohit(base_out: RunOutput, n_nohit: int, x_bin: int) -> RunOutput:
        c = _clone_mut(base_out, {})
        # Adjust first_hits[0], slice[0], picture[0, x_bin], compton, cutoff, no_hit, left, C_LEFT.
        # At 30 keV with cutoff 100 keV, every Compton hit ends at the cutoff, so compton drops by delta too.
        # The record stays as it is: the changed photons are not among the first 1,000.
        delta = n_nohit - int(base_out.no_hit)
        c.no_hit = n_nohit
        c.left = n_nohit
        c.first_hits[0] = np.uint32(int(base_out.first_hits[0]) - delta)
        c.compton = int(base_out.compton) - delta
        c.cutoff = int(base_out.cutoff) - delta
        c.counters[C_SLICE] = np.uint64(int(c.first_hits[0]) * 125_829_120)
        c.counters[C_PICTURE + x_bin] = np.uint64(int(c.first_hits[0]) * 125_829_120)
        c.counters[C_LEFT] = np.uint64(n_nohit * 125_829_120)
        return c

    out16b_allesc = simulate(s16b, table, "f32", mut={"path_bias": 100.0})
    r16b_allesc = check_test16b_point(out16b_allesc)
    r16b_allesc_92 = check_run_invariants(out16b_allesc, s16b, label="14_16b")
    rec_nh_16b = int(np.sum(out16b_allesc.record[:, 8] == 30))
    ok_16b_allesc = (
        (not r16b_allesc.passed)
        and r16b_allesc_92.passed
        and r16b_allesc.measured == "no_hit=1000000>130"
        and out16b_allesc.compton == 0
        and rec_nh_16b == 1000
    )
    add(
        "16b", "every photon leaves without a hit", False, False,
        CheckResult(
            "16b", r16b_allesc.name, not ok_16b_allesc, r16b_allesc.limit,
            f"{r16b_allesc.measured}; compton={out16b_allesc.compton}; rec_nohit={rec_nh_16b}; 9.2={r16b_allesc_92.measured}",
            "FAIL on no_hit only (9.2 OK, compton=0, rec_nohit=1000)",
        ),
    )
    out16b_130 = _make_16_nohit(out16b_ok, 130, 16)
    r16b_130 = check_test16b_point(out16b_130)
    add("16b", "RIGHT boundary no_hit=130", True, True, CheckResult("16b", r16b_130.name, r16b_130.passed and out16b_130.compton == out16b_130.cutoff, r16b_130.limit, f"{r16b_130.measured}; compton={out16b_130.compton}; cutoff={out16b_130.cutoff}", "PASS, compton==cutoff"))
    out16b_131 = _make_16_nohit(out16b_ok, 131, 16)
    r16b_131 = check_test16b_point(out16b_131)
    add("16b", "boundary no_hit=131 fails", True, False, CheckResult("16b", r16b_131.name, r16b_131.passed or out16b_131.compton != out16b_131.cutoff, r16b_131.limit, f"{r16b_131.measured}; compton={out16b_131.compton}; cutoff={out16b_131.cutoff}", "FAIL, compton==cutoff"))
    r16b_131_92 = check_run_invariants(out16b_131, s16b, label="14_16b")
    add("16b", "RIGHT boundary no_hit=131 still satisfies 9.2", True, True, r16b_131_92)
    add("16a", "y profile one bin off", True, False, check_test16a_axes(simulate(s16a, table, "f32", mut={"profile_y_offset": 1})))
    # Gap 19: x profile one bin off for 16 a) alone, failing ONLY on mean_x
    r_16a_px = check_test16a_axes(simulate(s16a, table, "f32", mut={"profile_x_offset": 1}))
    px_errs = [e.strip() for e in r_16a_px.measured.split("; ") if e.strip()]
    px_only_mx = (not r_16a_px.passed) and len(px_errs) > 0 and all("mean_x=" in e for e in px_errs)
    add("16a", "x profile one bin off", True, False, CheckResult("16a", r_16a_px.name, not px_only_mx, r_16a_px.limit, r_16a_px.measured, "FAIL on mean_x only"))

    s16c = RunSettings(seed=planned_seed(16, 2), photons=1_000_000, start_energy=30.0, cutoff=100.0, beam_size=0.0, face=(2.1, -2.1, 0.0))
    out16c_ok = simulate(s16c, table, "f32")
    add("16c", "RIGHT reference", False, True, check_test16c_point(out16c_ok))
    add("16c", "picture in x bin 16 instead of 17", True, False, check_test16c_point(_clone_mut(out16c_ok, {"t16c_pic_x_bin_wrong": True})))
    # Point 21 + Point 11: 16c checks pe+cutoff, left, slice == first_hits * 125829120, and u64 wrap
    add("16c", "pe+cutoff != sum(first_hits)", True, False, check_test16c_point(_clone_mut(out16c_ok, {"pe_bias": 1})))
    add("16c", "left != no_hit", True, False, check_test16c_point(_clone_mut(out16c_ok, {"left_counter_bias": 1})))
    add("16c", "slice != first_hits * 125829120 (first hit shifted)", True, False, check_test16c_point(_clone_mut(out16c_ok, {"first_hits_move_0_to_1": True})))
    add("16c", "profiles +2^64 wrap caught", True, False, check_test16c_point(_clone_mut(out16c_ok, {"u64_wrap_16c_prof": True})))
    out16c_allesc = simulate(s16c, table, "f32", mut={"path_bias": 100.0})
    r16c_allesc = check_test16c_point(out16c_allesc)
    r16c_allesc_92 = check_run_invariants(out16c_allesc, s16c, label="14_16c")
    rec_nh_16c = int(np.sum(out16c_allesc.record[:, 8] == 30))
    ok_16c_allesc = (
        (not r16c_allesc.passed)
        and r16c_allesc_92.passed
        and r16c_allesc.measured == "no_hit=1000000>130"
        and out16c_allesc.compton == 0
        and rec_nh_16c == 1000
    )
    add(
        "16c", "every photon leaves without a hit", False, False,
        CheckResult(
            "16c", r16c_allesc.name, not ok_16c_allesc, r16c_allesc.limit,
            f"{r16c_allesc.measured}; compton={out16c_allesc.compton}; rec_nohit={rec_nh_16c}; 9.2={r16c_allesc_92.measured}",
            "FAIL on no_hit only (9.2 OK, compton=0, rec_nohit=1000)",
        ),
    )
    out16c_130 = _make_16_nohit(out16c_ok, 130, 17)
    r16c_130 = check_test16c_point(out16c_130)
    add("16c", "RIGHT boundary no_hit=130", True, True, CheckResult("16c", r16c_130.name, r16c_130.passed and out16c_130.compton == out16c_130.cutoff, r16c_130.limit, f"{r16c_130.measured}; compton={out16c_130.compton}; cutoff={out16c_130.cutoff}", "PASS, compton==cutoff"))
    out16c_131 = _make_16_nohit(out16c_ok, 131, 17)
    r16c_131 = check_test16c_point(out16c_131)
    add("16c", "boundary no_hit=131 fails", True, False, CheckResult("16c", r16c_131.name, r16c_131.passed or out16c_131.compton != out16c_131.cutoff, r16c_131.limit, f"{r16c_131.measured}; compton={out16c_131.compton}; cutoff={out16c_131.cutoff}", "FAIL, compton==cutoff"))
    r16c_131_92 = check_run_invariants(out16c_131, s16c, label="14_16c")
    add("16c", "RIGHT boundary no_hit=131 still satisfies 9.2", True, True, r16c_131_92)

    def _t16_any_pass(mut: dict) -> CheckResult:
        oa = simulate(s16a, table, "f32", mut=mut)
        ob = simulate(s16b, table, "f32", mut=mut)
        oc = simulate(s16c, table, "f32", mut=mut)
        ra = check_test16a_axes(oa)
        rb = check_test16b_point(ob)
        rc = check_test16c_point(oc)
        rd = check_test16d_vs_f64(oa, ref16a)
        all_ok = ra.passed and rb.passed and rc.passed and rd.passed
        parts = [f"{r.test}:{'P' if r.passed else 'F'}" for r in (ra, rb, rc, rd)]
        first_fail = next((r for r in (ra, rb, rc, rd) if not r.passed), ra)
        return CheckResult("16", "Axes", all_ok, first_fail.limit, " ".join(parts) + f" | {first_fail.measured}", "all pass")

    add("16", "x and y swapped in profiles", False, False, _t16_any_pass({"swap_profile_xy": True}))
    # Gap 17: verify x mirrored fails ALL FOUR of 16a, 16b, 16c, 16d individually
    r_mir = _t16_any_pass({"mirror_x": True})
    mir_all_f = all(tok in r_mir.measured for tok in ("16a:F", "16b:F", "16c:F", "16d:F"))
    add("16", "x mirrored", False, False, CheckResult("16", r_mir.name, not mir_all_f, r_mir.limit, r_mir.measured, "16a:F 16b:F 16c:F 16d:F"))
    add("16", "dose one slice too deep", False, False, _t16_any_pass({"dose_slice_offset": 1}))
    add("16", "x profile one bin off", False, False, _t16_any_pass({"profile_x_offset": 1}))
    add("16", "side profiles from next slice", False, False, _t16_any_pass({"profile_slice_offset": 1}))
    add("16", "dose picture one x bin off (clamped)", False, False, _t16_any_pass({"picture_x_offset": 1, "picture_x_clamp": True}))
    add("16", "profiles with 3 cm instead of 2", False, False, _t16_any_pass({"profile_half_width": 3.0}))
    add("16", "photoelectric energy missing in profiles", False, False, _t16_any_pass({"profile_no_pe": True}))
    add("16", "cutoff energy missing in profiles", False, False, _t16_any_pass({"profile_no_cutoff": True}))
    add("16", "slice of first hit used for all later hits", False, False, _t16_any_pass({"use_first_hit_slice": True}))
    add("16", "x and y bin of first hit used for all later hits", False, False, _t16_any_pass({"use_first_hit_xy": True}))
    add("16d", "slice energy scaled 0.2%", True, False, check_test16d_vs_f64(_clone_mut(out16a_ok, {"slice_energy_scale": 1.002}), ref16a))
    add("16d", "profile energy scaled 0.6%", True, False, check_test16d_vs_f64(_clone_mut(out16a_ok, {"profile_energy_scale": 1.006}), ref16a))
    add("16d", "picture energy scaled 0.6%", True, False, check_test16d_vs_f64(_clone_mut(out16a_ok, {"picture_energy_scale": 1.006}), ref16a))
    # Gap 22: first/last bin of side profiles lost (must fail ONLY on zero_prof_bad, L1 sums stay within limits)
    r_16d_fb = check_test16d_vs_f64(_clone_mut(out16a_ok, {"drop_prof_first_bin": True}), ref16a)
    r_16d_lb = check_test16d_vs_f64(_clone_mut(out16a_ok, {"drop_prof_last_bin": True}), ref16a)
    add("16d", "first bin of side profiles lost", False, False, r_16d_fb)
    add("16d", "last bin of side profiles lost", False, False, r_16d_lb)

    # --- Test 17: Same bits (short: 1M) ---
    group_meta["17s"] = {"seed": planned_seed(17), "inputs": {"photons": 1_000_000, "job_sizes": [200_000, 100_000, 65_536]}}
    s17_a = RunSettings(seed=planned_seed(17), photons=1_000_000, photons_per_job=200_000)
    s17_b = RunSettings(seed=planned_seed(17), photons=1_000_000, photons_per_job=100_000)
    s17_c = RunSettings(seed=planned_seed(17), photons=1_000_000, photons_per_job=65_536)
    s17_r = RunSettings(seed=planned_seed(17), photons=1_000_000, photons_per_job=200_000, reverse_jobs=True)
    b17 = simulate(s17_a, table, "f32")
    add("17s", "RIGHT reference", False, True, check_test17_same_bits(b17, [("J/2", simulate(s17_b, table, "f32")), ("65536", simulate(s17_c, table, "f32")), ("rev", simulate(s17_r, table, "f32"))]))
    b17_f = simulate(s17_a, table, "f32", mut={"f32_job_dose": True})
    add("17s", "dose added in float32 per job", False, False, check_test17_same_bits(b17_f, [("rev", simulate(s17_r, table, "f32", mut={"f32_job_dose": True}))]))
    b17_j = simulate(s17_a, table, "f32", mut={"job_in_rng": True})
    add("17s", "job number used in random numbers", False, False, check_test17_same_bits(b17_j, [("J/2", simulate(s17_b, table, "f32", mut={"job_in_rng": True}))]))
    add("17s", "record differs", True, False, check_test17_same_bits(b17, [("J/2", _clone_mut(b17, {"record_flip_word0": True}))]))

    # --- Test 18: Random beam (100 keV, direction (0.6, 0, 0.8), 14M) ---
    group_meta["18"] = {
        "seed": planned_seed(18),
        "inputs": {
            "photons": 14_000_000,
            "startEnergy": 100.0,
            "face": [0.0, 0.0, 0.0],
            "direction": [0.6, 0.0, 0.8],
            "unreachable_case": {"photons": 1_000_000, "face": [-15.0, 0.0, 15.5], "direction": [0.99, 0.0, 0.14106736]},
        },
    }
    add("18", "RIGHT reference", False, True, check_test18_random_beam(heavy_res["out18_ok"], s18, table))
    add("18", "distance taken along z instead of beam", False, False, check_test18_random_beam(heavy_res["out18_z"], s18, table))
    s18u = RunSettings(seed=planned_seed(18), photons=1_000_000, start_energy=100.0, beam_size=0.0, face=(-15.0, 0.0, 15.5), direction=(0.99, 0.0, 0.14106736))
    add("18", "unreachable slice has 1 hit", True, False, check_test18_random_beam(simulate(s18u, table, "f32", mut={"unreachable_slice_hit": 0}), s18u, table))

    # --- Test 20: Six axes (6 x 14M) ---
    group_meta["20"] = {"seed": planned_seed(20, 0), "inputs": {"seeds": [planned_seed(20, i) for i in range(6)], "photons": 14_000_000}}
    t20_names = [nm for nm, _, _ in t20_cfg]
    t20_ok = [heavy_res[f"t20_ok_{i}"] for i in range(6)]
    t20_x14 = [heavy_res[f"t20_x14_{i}"] for i in range(6)]
    add("20", "RIGHT reference", False, True, check_test20_six_axes(t20_ok, t20_names))
    add("20", "box ends at x=14 instead of 15", False, False, check_test20_six_axes(t20_x14, t20_names))
    t20_pe = list(t20_ok)
    t20_pe[1] = _clone_mut(t20_ok[1], {"pe_counter_scale": 1.01})
    add("20", "-z photoelectric off 1%", True, False, check_test20_six_axes(t20_pe, t20_names))
    t20_c = list(t20_ok)
    t20_c[2] = _clone_mut(t20_ok[2], {"compton_scale": 1.003})
    add("20", "+x compton off 0.3%", True, False, check_test20_six_axes(t20_c, t20_names))
    t20_l = list(t20_ok)
    t20_l[4] = _clone_mut(t20_ok[4], {"escaped_energy_scale": 1.003})
    add("20", "+y escaped energy off 0.3%", True, False, check_test20_six_axes(t20_l, t20_names))

    slipped = sum(1 for o in outcomes if not o.ok)
    return slipped, outcomes, group_meta
