// The life of one photon, METHODOLOGY.md section 7.4. The line numbers are the ones of that section.

override WG: u32 = 64u;

// The first 1,000 photons write down what happens to them, each in its own words (section 7.2).
fn note(photon: u32, word: u32, value: u32) {
  if (photon < RECORD_PHOTONS) { record[RECORD_WORDS * photon + word] = value; }
}

fn note_vector(photon: u32, word: u32, v: vec3<f32>) {
  note(photon, word, bitcast<u32>(v.x));
  note(photon, word + 1u, bitcast<u32>(v.y));
  note(photon, word + 2u, bitcast<u32>(v.z));
}

fn count_one(word: u32) {
  atomicAdd(&result[word], 1u);
}

// k, bx and by belong to the hit at p.
fn deposit(n: u32, k: u32, bx: u32, by: u32, p: vec3<f32>) {
  add64(C_SLICE + k, n);
  add64(C_PICTURE + BINS * k + bx, n);
  if (k == 5u || k == 15u || k == 25u) {
    var profile = 0u;
    if (k == 15u) { profile = 2u; }
    if (k == 25u) { profile = 4u; }
    if (abs(p.y) < 2.0) { add64(C_PROFILE + BINS * profile + bx, n); }
    if (abs(p.x) < 2.0) { add64(C_PROFILE + BINS * (profile + 1u) + by, n); }
  }
}

// last = slice of the last hit, or 30 if the photon left the box.
fn finish(photon: u32, hits: u32, last: u32) {
  count_one(W_FINISHED);
  add64(C_PHOTON_SUM, photon);
  note(photon, 14u, hits);
  note(photon, 15u, last);
}

@compute @workgroup_size(WG)
fn main(@builtin(global_invocation_id) invocation: vec3<u32>) {
  // 1
  let id = invocation.x;
  if (id == 0u) {
    atomicStore(&result[W_SEED], settings.seed);
    atomicStore(&result[W_RUN_NUMBER], settings.run_number);
    atomicStore(&result[W_PHOTONS], settings.photons);
  }
  if (!in_job(id)) { return; }
  // 2
  let photon = photon_number(id);
  var p = start_point(photon);
  var d = settings.direction;
  var E = settings.start_energy;
  note(photon, 0u, photon);
  note_vector(photon, 1u, p);
  var hits = 0u;
  // 3
  for (var step = 1u; step <= 200u; step++) {
    // 4
    let w = draws(photon, step, 0u);
    // 5
    if (!check(in_range(E, 10.0, 512.0), W_ERRORS + 0u)) { return; }
    // 6
    let m = mu(E);
    if (!check(in_range(m.x + m.y, 0.09, 6.0), W_ERRORS + 1u)) { return; }
    // 7
    let path = max(-log(unit(w.x)), 0.0) / (m.x + m.y);
    if (!check(in_range(path, 0.0, 1000.0), W_ERRORS + 2u)) { return; }
    // 8
    p = p + path * d;
    if (step == 1u) {
      note(photon, 4u, bitcast<u32>(path));
      note_vector(photon, 5u, p);
    }
    // 9
    let inside = p.z >= 0.0 && p.z < 30.0
      && p.x > -15.0 && p.x < 15.0
      && p.y > -15.0 && p.y < 15.0;
    // 10
    if (!inside) {
      if (step == 1u) {
        count_one(W_NO_HIT);
        note(photon, 8u, 30u);
      }
      count_one(W_LEFT);
      add64(C_LEFT, counts(E));
      finish(photon, hits, 30u);
      return;
    }
    // 11
    let k = slice_of(p.z);
    let bx = bin_of(p.x);
    let by = bin_of(p.y);
    if (!check(k >= 0 && k <= 29 && bx >= 0 && bx <= 29 && by >= 0 && by <= 29, W_ERRORS + 3u)) { return; }
    hits += 1u;
    if (step == 1u) {
      count_one(W_FIRST_HITS + u32(k));
      note(photon, 8u, u32(k));
    }
    // 12
    if (unit(w.y) * (m.x + m.y) < m.y) {
      count_one(W_PHOTOELECTRIC);
      if (step == 1u) { note(photon, 9u, 2u); }
      deposit(counts(E), u32(k), u32(bx), u32(by), p);
      finish(photon, hits, u32(k));
      return;
    }
    // 13
    count_one(W_COMPTON);
    if (step == 1u) { note(photon, 9u, 1u); }
    let s = scatter(photon, step, E);
    if (!check(s.ok, W_ERRORS + 4u)) { return; }
    // 14
    if (!check(in_range(s.energy, 1.0, E), W_ERRORS + 5u)) { return; }
    // 15
    let t = turn(d, s.cosine, 3.141592653589793 * (2.0 * unit(w.z) - 1.0));
    if (!check(in_range(t.w, 0.99, 1.01), W_ERRORS + 6u)) { return; }
    if (!check(in_range(dot(t.xyz, t.xyz), 0.9999, 1.0001), W_ERRORS + 7u)) { return; }
    if (step == 1u) {
      note(photon, 10u, bitcast<u32>(s.cosine));
      note_vector(photon, 11u, t.xyz);
    }
    // 16
    let ends = s.energy <= settings.cutoff;
    let e_new = select(s.energy, 0.0, ends);
    // 17
    deposit(counts(E) - counts(e_new), u32(k), u32(bx), u32(by), p);
    // 18
    if (ends) {
      count_one(W_CUTOFF);
      finish(photon, hits, u32(k));
      return;
    }
    // 19
    E = e_new;
    d = t.xyz;
  }
  // 20
  check(false, W_ERRORS + 8u);
}
