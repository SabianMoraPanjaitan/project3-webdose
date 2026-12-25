// Tester stub of functions.wgsl, written ONLY from METHODOLOGY.md §7.1–7.3.
// Used solely by `run.py stub` to verify tests/ before the engine exists.
// NEVER counts as an engine pass.

override WG: u32 = 64u;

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

struct Scatter {
  cosine: f32,
  energy: f32,
  ok: bool,
};

@group(0) @binding(0) var<uniform> settings: Settings;
@group(0) @binding(1) var<storage, read> table: array<f32, 512>;
@group(0) @binding(2) var<storage, read_write> result: array<atomic<u32>, 2272>;
@group(0) @binding(3) var<storage, read_write> record: array<u32, 16000>;

fn mul_high(a: u32, b: u32) -> u32 {
  let al = a & 0xffffu;
  let ah = a >> 16u;
  let bl = b & 0xffffu;
  let bh = b >> 16u;
  let m = ((al * bl) >> 16u) + ((al * bh) & 0xffffu) + ah * bl;
  return ah * bh + ((al * bh) >> 16u) + (m >> 16u);
}

fn philox(c_in: vec4<u32>, k_in: vec2<u32>) -> vec4<u32> {
  let M0: u32 = 0xD2511F53u;
  let M1: u32 = 0xCD9E8D57u;
  var c = c_in;
  var k = k_in;
  for (var r: u32 = 0u; r < 10u; r = r + 1u) {
    if (r > 0u) {
      k.x = k.x + 0x9E3779B9u;
      k.y = k.y + 0xBB67AE85u;
    }
    let hi0 = mul_high(M0, c.x);
    let hi1 = mul_high(M1, c.z);
    let lo0 = M0 * c.x;
    let lo1 = M1 * c.z;
    c = vec4<u32>(hi1 ^ c.y ^ k.x, lo1, hi0 ^ c.w ^ k.y, lo0);
  }
  return c;
}

fn draws(photon: u32, step: u32, block: u32) -> vec4<u32> {
  return philox(vec4<u32>(photon, 0u, step, block), vec2<u32>(settings.seed, 0u));
}

fn unit(x: u32) -> f32 {
  return (f32(x >> 9u) + 0.5) * 0x1p-23f;
}

fn check(ok: bool, word: u32) -> bool {
  if (!ok) {
    atomicAdd(&result[word], 1u);
  }
  return ok;
}

fn in_job(id: u32) -> bool {
  return id < settings.job_photons;
}

fn photon_number(id: u32) -> u32 {
  return settings.first_photon + id;
}

fn start_point(photon: u32) -> vec3<f32> {
  let w = draws(photon, 0u, 0u);
  let p = settings.face + vec3<f32>(
    settings.beam_size * (unit(w.x) - 0.5),
    settings.beam_size * (unit(w.y) - 0.5),
    0.0
  );
  let g = settings.gap * settings.direction;
  return (p - g) + g;
}

fn mu(energy: f32) -> vec2<f32> {
  let t = (log(energy) - 2.302585092994046) * 64.79087295379853;
  let i = i32(clamp(floor(t), 0.0, 254.0));
  let f = clamp(t - f32(i), 0.0, 1.0);
  let c = exp(table[i] + f * (table[i + 1] - table[i]));
  let p = exp(table[256 + i] + f * (table[257 + i] - table[256 + i]));
  return vec2<f32>(c, p);
}

fn scatter(photon: u32, step: u32, energy: f32) -> Scatter {
  for (var block: u32 = 1u; block <= 128u; block = block + 1u) {
    let w = draws(photon, step, block);
    let u1 = unit(w.x);
    let u2 = unit(w.y);
    let c = 2.0 * u1 - 1.0;
    let q = min(1.0, 1.0 / (1.0 + (energy / 510.99891) * (1.0 - c)));
    if (u2 < q * q * (q + 1.0 / q - 1.0 + c * c) * 0.5) {
      return Scatter(c, energy * q, true);
    }
  }
  return Scatter(1.0, energy, false);
}

fn turn(d: vec3<f32>, cosine: f32, phi: f32) -> vec4<f32> {
  let x = d.x;
  let y = d.y;
  let z = d.z;
  let g = select(-1.0, 1.0, z >= 0.0);
  let a = -1.0 / (g + z);
  let b = x * y * a;
  let t1 = vec3<f32>(1.0 + g * x * x * a, g * b, -g * x);
  let t2 = vec3<f32>(b, g + y * y * a, -y);
  let rad = (1.0 - cosine) * (1.0 + cosine);
  let s = select(0.0, sqrt(rad), rad > 0.0);
  let n = cosine * d + s * (cos(phi) * t1 + sin(phi) * t2);
  let w = dot(n, n);
  let xyz = select(vec3<f32>(0.0), n * inverseSqrt(w), w >= 0.99 && w <= 1.01);
  return vec4<f32>(xyz, w);
}

fn slice_of(z: f32) -> i32 {
  return i32(floor(z));
}

fn bin_of(x: f32) -> i32 {
  return i32(floor(x)) + 15;
}

fn counts(energy: f32) -> u32 {
  return u32(round(energy * 4194304.0));
}

fn add64(i: u32, value: u32) {
  let old = atomicAdd(&result[2u * i], value);
  if (old + value < old) {
    atomicAdd(&result[2u * i + 1u], 1u);
  }
}

fn in_range(x: f32, low: f32, high: f32) -> bool {
  return x >= low && x <= high;
}
