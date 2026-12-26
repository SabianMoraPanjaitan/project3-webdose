// Test 3: GPU math accuracy check (METHODOLOGY.md §9.3).
// Self-contained: holds its own WGSL shaders. Both the harness and the page call runDeviceTest().

export const LOG_ABS_LIMIT = 2 ** -21; // absolute error on [0.5, 2]
export const LOG_ULP_LIMIT = 4; // ULP error elsewhere and for 1M energies [10, 512] (Sabian, 25 Dec 2026: 3 -> 4 ULP)
export const EXP_ULP_BASE = 3; // exp ULP = 3 + 2 * |x|
export const EXP_ULP_SLOPE = 2;
export const SIN_ABS_LIMIT = 2 ** -11; // absolute error on all 2^23 angles
export const COS_ABS_LIMIT = 2 ** -11;
export const DIV_ULP_LIMIT = 2.5; // ULP error for division
export const INVSQRT_ULP_LIMIT = 2; // ULP error for inverseSqrt

const PI_F64 = 3.141592653589793;
const UNIT_COUNT = 1 << 23; // 8,388,608
const CHUNK = 1 << 21; // 2,097,152 (32,768 workgroups of 64)
const RAND_COUNT = 1_000_000;
const SEED_T3 = 2000300;

const _dv = new DataView(new ArrayBuffer(8));

function ulp32(exact: number): number {
  const ax = Math.abs(exact);
  if (!Number.isFinite(ax)) return NaN;
  if (ax < 2 ** -126) return 2 ** -149;
  _dv.setFloat64(0, ax, false);
  const exp = ((_dv.getUint32(0, false) >>> 20) & 0x7ff) - 1023;
  return 2 ** (exp - 23);
}

function makeRng(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const SHADER_LOG = /* wgsl */ `
@group(0) @binding(0) var<storage, read> inp: array<f32>;
@group(0) @binding(1) var<storage, read_write> out: array<f32>;
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&inp)) { return; }
  out[i] = log(inp[i]);
}
`;

const SHADER_EXP = /* wgsl */ `
@group(0) @binding(0) var<storage, read> inp: array<f32>;
@group(0) @binding(1) var<storage, read_write> out: array<f32>;
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&inp)) { return; }
  out[i] = exp(inp[i]);
}
`;

const SHADER_SINCOS = /* wgsl */ `
@group(0) @binding(0) var<storage, read> inp: array<f32>;
@group(0) @binding(1) var<storage, read_write> out_sin: array<f32>;
@group(0) @binding(2) var<storage, read_write> out_cos: array<f32>;
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&inp)) { return; }
  let x = inp[i];
  out_sin[i] = sin(x);
  out_cos[i] = cos(x);
}
`;

const SHADER_DIV = /* wgsl */ `
@group(0) @binding(0) var<storage, read> num: array<f32>;
@group(0) @binding(1) var<storage, read> den: array<f32>;
@group(0) @binding(2) var<storage, read_write> out: array<f32>;
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&num)) { return; }
  out[i] = num[i] / den[i];
}
`;

const SHADER_INVSQRT = /* wgsl */ `
@group(0) @binding(0) var<storage, read> inp: array<f32>;
@group(0) @binding(1) var<storage, read_write> out: array<f32>;
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&inp)) { return; }
  out[i] = inverseSqrt(inp[i]);
}
`;

const ERROR_SCOPES: readonly GPUErrorFilter[] = ["validation", "out-of-memory", "internal"];

async function isDeviceLost(device: GPUDevice): Promise<boolean> {
  try {
    return (await Promise.race([device.lost, Promise.resolve(null)])) !== null;
  } catch {
    return true;
  }
}

async function runInErrorScopes<T>(
  device: GPUDevice,
  fn: () => T | Promise<T>
): Promise<{ ok: boolean; value?: T }> {
  let pushed = 0;
  let value: T | undefined;
  let threw = false;
  try {
    for (const sc of ERROR_SCOPES) {
      device.pushErrorScope(sc);
      pushed++;
    }
    value = await fn();
  } catch {
    threw = true;
  }
  let scopeFailed = false;
  for (let i = 0; i < pushed; i++) {
    try {
      const err = await device.popErrorScope();
      if (err) scopeFailed = true;
    } catch {
      scopeFailed = true;
    }
  }
  if (threw || scopeFailed) return { ok: false };
  return { ok: true, value };
}

function safeDestroy(...bufs: Array<GPUBuffer | undefined>): void {
  for (const b of bufs) {
    try {
      b?.destroy();
    } catch {
      // ignore cleanup error after GPU fault
    }
  }
}

async function runUnary(
  device: GPUDevice,
  code: string,
  input: Float32Array
): Promise<Float32Array | null> {
  const n = input.length;
  const bytes = n * 4;
  let inBuf: GPUBuffer | undefined;
  let outBuf: GPUBuffer | undefined;
  let readBuf: GPUBuffer | undefined;
  try {
    const setup = await runInErrorScopes(device, () => {
      inBuf = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
      });
      outBuf = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
      });
      readBuf = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
      });
      device.queue.writeBuffer(inBuf, 0, input.buffer, input.byteOffset, input.byteLength);
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({
        layout: "auto",
        compute: { module: mod, entryPoint: "main" },
      });
      const bg = device.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: { buffer: inBuf } },
          { binding: 1, resource: { buffer: outBuf } },
        ],
      });
      return { pipe, bg };
    });
    if (!setup.ok || !setup.value || !outBuf || !readBuf) return null;

    const { pipe, bg } = setup.value;
    const outB = outBuf;
    const readB = readBuf;
    const sub = await runInErrorScopes(device, () => {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(Math.ceil(n / 64));
      pass.end();
      enc.copyBufferToBuffer(outB, 0, readB, 0, bytes);
      device.queue.submit([enc.finish()]);
    });
    if (!sub.ok) return null;

    await readB.mapAsync(GPUMapMode.READ);
    if (await isDeviceLost(device)) {
      try { readB.unmap(); } catch { /* ignore */ }
      return null;
    }
    const res = new Float32Array(readB.getMappedRange().slice(0));
    readB.unmap();
    return res;
  } catch {
    return null;
  } finally {
    safeDestroy(inBuf, outBuf, readBuf);
  }
}

async function runSinCos(
  device: GPUDevice,
  input: Float32Array
): Promise<{ sin: Float32Array; cos: Float32Array } | null> {
  const n = input.length;
  const bytes = n * 4;
  let inBuf: GPUBuffer | undefined;
  let sinBuf: GPUBuffer | undefined;
  let cosBuf: GPUBuffer | undefined;
  let rSin: GPUBuffer | undefined;
  let rCos: GPUBuffer | undefined;
  try {
    const setup = await runInErrorScopes(device, () => {
      inBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      sinBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      cosBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      rSin = device.createBuffer({ size: bytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      rCos = device.createBuffer({ size: bytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      device.queue.writeBuffer(inBuf, 0, input.buffer, input.byteOffset, input.byteLength);
      const mod = device.createShaderModule({ code: SHADER_SINCOS });
      const pipe = device.createComputePipeline({
        layout: "auto",
        compute: { module: mod, entryPoint: "main" },
      });
      const bg = device.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: { buffer: inBuf } },
          { binding: 1, resource: { buffer: sinBuf } },
          { binding: 2, resource: { buffer: cosBuf } },
        ],
      });
      return { pipe, bg };
    });
    if (!setup.ok || !setup.value || !sinBuf || !cosBuf || !rSin || !rCos) return null;

    const { pipe, bg } = setup.value;
    const sB = sinBuf;
    const cB = cosBuf;
    const rsB = rSin;
    const rcB = rCos;
    const sub = await runInErrorScopes(device, () => {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(Math.ceil(n / 64));
      pass.end();
      enc.copyBufferToBuffer(sB, 0, rsB, 0, bytes);
      enc.copyBufferToBuffer(cB, 0, rcB, 0, bytes);
      device.queue.submit([enc.finish()]);
    });
    if (!sub.ok) return null;

    await Promise.all([rsB.mapAsync(GPUMapMode.READ), rcB.mapAsync(GPUMapMode.READ)]);
    if (await isDeviceLost(device)) {
      try { rsB.unmap(); } catch { /* ignore */ }
      try { rcB.unmap(); } catch { /* ignore */ }
      return null;
    }
    const sin = new Float32Array(rsB.getMappedRange().slice(0));
    const cos = new Float32Array(rcB.getMappedRange().slice(0));
    rsB.unmap();
    rcB.unmap();
    return { sin, cos };
  } catch {
    return null;
  } finally {
    safeDestroy(inBuf, sinBuf, cosBuf, rSin, rCos);
  }
}

async function runBinary(
  device: GPUDevice,
  code: string,
  a: Float32Array,
  b: Float32Array
): Promise<Float32Array | null> {
  const n = a.length;
  const bytes = n * 4;
  let aBuf: GPUBuffer | undefined;
  let bBuf: GPUBuffer | undefined;
  let outBuf: GPUBuffer | undefined;
  let readBuf: GPUBuffer | undefined;
  try {
    const setup = await runInErrorScopes(device, () => {
      aBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      bBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      outBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      readBuf = device.createBuffer({ size: bytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      device.queue.writeBuffer(aBuf, 0, a.buffer, a.byteOffset, a.byteLength);
      device.queue.writeBuffer(bBuf, 0, b.buffer, b.byteOffset, b.byteLength);
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({
        layout: "auto",
        compute: { module: mod, entryPoint: "main" },
      });
      const bg = device.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: { buffer: aBuf } },
          { binding: 1, resource: { buffer: bBuf } },
          { binding: 2, resource: { buffer: outBuf } },
        ],
      });
      return { pipe, bg };
    });
    if (!setup.ok || !setup.value || !outBuf || !readBuf) return null;

    const { pipe, bg } = setup.value;
    const outB = outBuf;
    const readB = readBuf;
    const sub = await runInErrorScopes(device, () => {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg);
      pass.dispatchWorkgroups(Math.ceil(n / 64));
      pass.end();
      enc.copyBufferToBuffer(outB, 0, readB, 0, bytes);
      device.queue.submit([enc.finish()]);
    });
    if (!sub.ok) return null;

    await readB.mapAsync(GPUMapMode.READ);
    if (await isDeviceLost(device)) {
      try { readB.unmap(); } catch { /* ignore */ }
      return null;
    }
    const res = new Float32Array(readB.getMappedRange().slice(0));
    readB.unmap();
    return res;
  } catch {
    return null;
  } finally {
    safeDestroy(aBuf, bBuf, outBuf, readBuf);
  }
}

export async function runDeviceTest(
  device: GPUDevice
): Promise<{ pass: boolean; worst: Record<string, number> }> {
  const rng = makeRng(SEED_T3);
  let pass = true;
  const worst: Record<string, number> = {
    log_unit_abs_mid: 0,
    log_unit_ulp_out: 0,
    log_energy_ulp: 0,
    exp_ulp_ratio: 0,
    sin_abs: 0,
    cos_abs: 0,
    div_ulp: 0,
    invsqrt_ulp: 0,
  };

  if (await isDeviceLost(device)) {
    return { pass: false, worst };
  }

  // 1) All 2^23 unit values: log, sin, cos (split into 4 chunks of 2^21)
  const chunkBuf = new Float32Array(CHUNK);
  const angBuf = new Float32Array(CHUNK);
  for (let start = 0; start < UNIT_COUNT; start += CHUNK) {
    for (let j = 0; j < CHUNK; j++) {
      const u = Math.fround((start + j + 0.5) * 2 ** -23);
      chunkBuf[j] = u;
      angBuf[j] = Math.fround(PI_F64 * (2 * u - 1));
    }
    const logOut = await runUnary(device, SHADER_LOG, chunkBuf);
    if (logOut === null) return { pass: false, worst };
    for (let j = 0; j < CHUNK; j++) {
      const x = chunkBuf[j];
      const exact = Math.log(x);
      const got = logOut[j];
      if (!Number.isFinite(got)) {
        pass = false;
        worst.log_unit_abs_mid = Infinity;
        worst.log_unit_ulp_out = Infinity;
        continue;
      }
      const err = Math.abs(got - exact);
      if (x >= 0.5 && x <= 2.0) {
        if (err > worst.log_unit_abs_mid) worst.log_unit_abs_mid = err;
        if (err > LOG_ABS_LIMIT) pass = false;
      } else {
        const uErr = err / ulp32(exact);
        if (uErr > worst.log_unit_ulp_out) worst.log_unit_ulp_out = uErr;
        if (uErr > LOG_ULP_LIMIT) pass = false;
      }
    }

    const sc = await runSinCos(device, angBuf);
    if (sc === null) return { pass: false, worst };
    for (let j = 0; j < CHUNK; j++) {
      const a = angBuf[j];
      const gs = sc.sin[j];
      const gc = sc.cos[j];
      if (!Number.isFinite(gs) || !Number.isFinite(gc)) {
        pass = false;
        worst.sin_abs = Infinity;
        worst.cos_abs = Infinity;
        continue;
      }
      const es = Math.abs(gs - Math.sin(a));
      const ec = Math.abs(gc - Math.cos(a));
      if (es > worst.sin_abs) worst.sin_abs = es;
      if (ec > worst.cos_abs) worst.cos_abs = ec;
      if (es > SIN_ABS_LIMIT || ec > COS_ABS_LIMIT) pass = false;
    }
  }

  // 2) 1M energies [10, 512]: log
  const energies = new Float32Array(RAND_COUNT);
  for (let i = 0; i < RAND_COUNT; i++) energies[i] = Math.fround(10 + rng() * 502);
  const logE = await runUnary(device, SHADER_LOG, energies);
  if (logE === null) return { pass: false, worst };
  for (let i = 0; i < RAND_COUNT; i++) {
    const exact = Math.log(energies[i]);
    const got = logE[i];
    if (!Number.isFinite(got)) {
      pass = false;
      worst.log_energy_ulp = Infinity;
      continue;
    }
    const uErr = Math.abs(got - exact) / ulp32(exact);
    if (uErr > worst.log_energy_ulp) worst.log_energy_ulp = uErr;
    if (uErr > LOG_ULP_LIMIT) pass = false;
  }

  // 3) 1M values [-11, 2]: exp
  const expIn = new Float32Array(RAND_COUNT);
  for (let i = 0; i < RAND_COUNT; i++) expIn[i] = Math.fround(-11 + rng() * 13);
  const expOut = await runUnary(device, SHADER_EXP, expIn);
  if (expOut === null) return { pass: false, worst };
  for (let i = 0; i < RAND_COUNT; i++) {
    const x = expIn[i];
    const exact = Math.exp(x);
    const got = expOut[i];
    if (!Number.isFinite(got)) {
      pass = false;
      worst.exp_ulp_ratio = Infinity;
      continue;
    }
    const limit = EXP_ULP_BASE + EXP_ULP_SLOPE * Math.abs(x);
    const ratio = (Math.abs(got - exact) / ulp32(exact)) / limit;
    if (ratio > worst.exp_ulp_ratio) worst.exp_ulp_ratio = ratio;
    if (ratio > 1) pass = false;
  }

  // 4) 1M divisions: top [0, 512], bottom [0.09, 511]
  const num = new Float32Array(RAND_COUNT);
  const den = new Float32Array(RAND_COUNT);
  for (let i = 0; i < RAND_COUNT; i++) {
    num[i] = Math.fround(rng() * 512);
    den[i] = Math.fround(0.09 + rng() * (511 - 0.09));
  }
  const divOut = await runBinary(device, SHADER_DIV, num, den);
  if (divOut === null) return { pass: false, worst };
  for (let i = 0; i < RAND_COUNT; i++) {
    const exact = num[i] / den[i];
    const got = divOut[i];
    if (!Number.isFinite(got)) {
      pass = false;
      worst.div_ulp = Infinity;
      continue;
    }
    const uErr = exact === 0 ? Math.abs(got) : Math.abs(got - exact) / ulp32(exact);
    if (uErr > worst.div_ulp) worst.div_ulp = uErr;
    if (uErr > DIV_ULP_LIMIT) pass = false;
  }

  // 5) 1M inverseSqrt [0.99, 1.01]
  const sqIn = new Float32Array(RAND_COUNT);
  for (let i = 0; i < RAND_COUNT; i++) sqIn[i] = Math.fround(0.99 + rng() * 0.02);
  const sqOut = await runUnary(device, SHADER_INVSQRT, sqIn);
  if (sqOut === null) return { pass: false, worst };
  for (let i = 0; i < RAND_COUNT; i++) {
    const exact = 1 / Math.sqrt(sqIn[i]);
    const got = sqOut[i];
    if (!Number.isFinite(got)) {
      pass = false;
      worst.invsqrt_ulp = Infinity;
      continue;
    }
    const uErr = Math.abs(got - exact) / ulp32(exact);
    if (uErr > worst.invsqrt_ulp) worst.invsqrt_ulp = uErr;
    if (uErr > INVSQRT_ULP_LIMIT) pass = false;
  }

  if (await isDeviceLost(device)) {
    return { pass: false, worst };
  }

  return { pass, worst };
}
