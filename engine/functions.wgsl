// Bindings and functions of METHODOLOGY.md, sections 7.1 to 7.3.
// The places in the result list (W_..., RESULT_WORDS, ...) come from layout.json, in front of this file.

struct Settings {
  seed: u32,
  run_number: u32,
  first_photon: u32,
  job_photons: u32,
  start_energy: f32,
  cutoff: f32,
  beam_size: f32,
  gap: f32,
  face: vec3<f32>,
  photons: u32,
  direction: vec3<f32>,
  unused: u32,
};

@group(0) @binding(0) var<uniform> settings: Settings;
@group(0) @binding(1) var<storage, read> table: array<f32, 512>;
@group(0) @binding(2) var<storage, read_write> result: array<atomic<u32>, RESULT_WORDS>;
@group(0) @binding(3) var<storage, read_write> record: array<u32, RECORD_PHOTONS * RECORD_WORDS>;

// Upper 32 bits of a x b.
fn mul_high(a: u32, b: u32) -> u32 {
  let al = a & 0xffffu;
  let ah = a >> 16u;
  let bl = b & 0xffffu;
  let bh = b >> 16u;
  let m = ((al * bl) >> 16u) + ((al * bh) & 0xffffu) + ah * bl;
  return ah * bh + ((al * bh) >> 16u) + (m >> 16u);
}

// Philox4x32-10.
fn philox(c: vec4<u32>, k: vec2<u32>) -> vec4<u32> {
  let M0 = 0xD2511F53u;
  let M1 = 0xCD9E8D57u;
  var x = c;
  var key = k;
  for (var round = 1u; round <= 10u; round++) {
    if (round > 1u) {
      key += vec2<u32>(0x9E3779B9u, 0xBB67AE85u);
    }
    x = vec4<u32>(
      mul_high(M1, x.z) ^ x.y ^ key.x,
      M1 * x.z,
      mul_high(M0, x.x) ^ x.w ^ key.y,
      M0 * x.x);
  }
  return x;
}

fn draws(photon: u32, step: u32, block: u32) -> vec4<u32> {
  return philox(vec4<u32>(photon, 0u, step, block), vec2<u32>(settings.seed, 0u));
}

// Never 0, never 1.
fn unit(x: u32) -> f32 {
  return (f32(x >> 9u) + 0.5) * 0x1p-23f;
}

fn check(ok: bool, word: u32) -> bool {
  if (!ok) { atomicAdd(&result[word], 1u); }
  return ok;
}

fn in_job(id: u32) -> bool {
  return id < settings.job_photons;
}

fn photon_number(id: u32) -> u32 {
  return settings.first_photon + id;
}

// The photon starts in front of the face and moves to the face first.
fn start_point(photon: u32) -> vec3<f32> {
  let w = draws(photon, 0u, 0u);
  let p = settings.face + vec3<f32>(
    settings.beam_size * (unit(w.x) - 0.5),
    settings.beam_size * (unit(w.y) - 0.5),
    0.0);
  return (p - settings.gap * settings.direction) + settings.gap * settings.direction;
}

// x = Compton, y = photoelectric, per cm.
fn mu(energy: f32) -> vec2<f32> {
  let t = (log(energy) - 2.302585092994046) * 64.79087295379853;
  let row = clamp(floor(t), 0.0, 254.0);
  let f = clamp(t - row, 0.0, 1.0);
  let i = u32(row);
  let j = i + 256u;
  return vec2<f32>(
    exp(table[i] + f * (table[i + 1u] - table[i])),
    exp(table[j] + f * (table[j + 1u] - table[j])));
}

struct Scatter {
  cosine: f32,
  energy: f32,
  ok: bool,
};

// Klein-Nishina, only for the angle.
fn scatter(photon: u32, step: u32, energy: f32) -> Scatter {
  for (var block = 1u; block <= 128u; block++) {
    let w = draws(photon, step, block);
    let u1 = unit(w.x);
    let u2 = unit(w.y);
    let c = 2.0 * u1 - 1.0;
    let q = min(1.0, 1.0 / (1.0 + (energy / 510.99891) * (1.0 - c)));
    if (u2 < q * q * (q + 1.0 / q - 1.0 + c * c) / 2.0) {
      return Scatter(c, energy * q, true);
    }
  }
  return Scatter(1.0, energy, false);
}

// xyz = new direction with length 1, w = length squared before that.
// Duff and others 2017, listing 3.
fn turn(d: vec3<f32>, cosine: f32, phi: f32) -> vec4<f32> {
  let g = select(-1.0, 1.0, d.z >= 0.0);
  let a = -1.0 / (g + d.z);
  let b = d.x * d.y * a;
  let t1 = vec3<f32>(1.0 + g * d.x * d.x * a, g * b, -g * d.x);
  let t2 = vec3<f32>(b, g + d.y * d.y * a, -d.y);
  let s2 = (1.0 - cosine) * (1.0 + cosine);
  var s = 0.0;
  if (s2 > 0.0) { s = sqrt(s2); }
  let n = cosine * d + s * (cos(phi) * t1 + sin(phi) * t2);
  let w = dot(n, n);
  if (w >= 0.99 && w <= 1.01) {
    return vec4<f32>(n * inverseSqrt(w), w);
  }
  return vec4<f32>(0.0, 0.0, 0.0, w);
}

fn slice_of(z: f32) -> i32 {
  return i32(floor(z));
}

// Never floor(x + the offset), that rounds wrong next to a border.
fn bin_of(x: f32) -> i32 {
  return i32(floor(x)) + 15;
}

fn counts(energy: f32) -> u32 {
  return u32(round(energy * 4194304.0));
}

fn add64(i: u32, value: u32) {
  let old = atomicAdd(&result[2u * i], value);
  if (old + value < old) { atomicAdd(&result[2u * i + 1u], 1u); }
}

fn in_range(x: f32, low: f32, high: f32) -> bool {
  return x >= low && x <= high;
}
