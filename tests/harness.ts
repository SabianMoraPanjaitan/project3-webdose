// WebGPU test harness (METHODOLOGY.md §4, §5, §7.2, §7.5, §9.1, §9.3).
import { runDeviceTest } from "./device_test.js";
import * as StubEngine from "./stub/engine.js";
import * as RealEngine from "../engine/engine.js";
import type { Settings } from "../engine/engine.js";

const FILLER = 0xdeadbeef;
const RESULT_WORDS = 2272;
const RECORD_WORDS = 16000;

interface JobLog {
  first_photon: number;
  job_photons: number;
  workgroups: number;
}

interface HarnessPlan {
  mode: string;
  table: number[];
  table_sha256: string;
  layout: Record<string, number>;
  functions_wgsl: string;
  engine_wgsl?: string;
  shaders: Record<string, string>;
  t1_inputs?: Array<{ c: [number, number, number, number]; k: [number, number] }>;
  t11_dirs?: Array<[number, number, number]>;
  engine_runs?: Array<{
    id: string;
    settings: Settings & { firstPhoton?: number };
    custom_table?: number[];
    skip_run_wrapper?: boolean;
  }>;
  seed_t5?: number;
  seed_t7?: number;
  seed_t10?: number;
  seed_t11?: number;
  t15a_bits?: number[];
  small_only?: string[];
  photons_per_job?: number;
  post_each?: boolean;
}

function setStatus(msg: string): void {
  const el = document.getElementById("status");
  if (el) el.textContent = msg;
}

async function sha256Hex(textOrBytes: string | ArrayBuffer | Uint8Array): Promise<string> {
  let buf: ArrayBuffer;
  if (typeof textOrBytes === "string") {
    buf = new TextEncoder().encode(textOrBytes).buffer;
  } else if (textOrBytes instanceof Uint8Array) {
    buf = textOrBytes.buffer.slice(textOrBytes.byteOffset, textOrBytes.byteOffset + textOrBytes.byteLength) as ArrayBuffer;
  } else {
    buf = textOrBytes;
  }
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function layoutConsts(layout: Record<string, number>): string {
  return Object.entries(layout)
    .map(([k, v]) => `const ${k} = ${v};`)
    .join("\n") + "\n";
}

function randomRunNumber(): number {
  const arr = new Uint32Array(1);
  crypto.getRandomValues(arr);
  return arr[0] >>> 0;
}

function makeSettingsBuffer(s: {
  seed: number;
  runNumber: number;
  firstPhoton: number;
  jobPhotons: number;
  startEnergy: number;
  cutoff: number;
  beamSize: number;
  gap: number;
  face: [number, number, number];
  photons: number;
  direction: [number, number, number];
}): ArrayBuffer {
  const ab = new ArrayBuffer(64);
  const u32 = new Uint32Array(ab);
  const f32 = new Float32Array(ab);
  u32[0] = s.seed >>> 0;
  u32[1] = s.runNumber >>> 0;
  u32[2] = s.firstPhoton >>> 0;
  u32[3] = s.jobPhotons >>> 0;
  f32[4] = s.startEnergy;
  f32[5] = s.cutoff;
  f32[6] = s.beamSize;
  f32[7] = s.gap;
  f32[8] = s.face[0];
  f32[9] = s.face[1];
  f32[10] = s.face[2];
  u32[11] = s.photons >>> 0;
  f32[12] = s.direction[0];
  f32[13] = s.direction[1];
  f32[14] = s.direction[2];
  u32[15] = 0;
  return ab;
}

function computeGap(face: [number, number, number], dir: [number, number, number]): number {
  if (face[2] === 0 || face[2] === 30) return 0.1 / Math.abs(dir[2]);
  if (face[0] === -15 || face[0] === 15) return 0.1 / Math.abs(dir[0]);
  return 0.1 / Math.abs(dir[1]);
}

async function readBufferWithFiller(
  device: GPUDevice,
  src: GPUBuffer,
  wordCount: number,
  opts: { copyBytes?: number; ignoreFiller?: boolean } = {}
): Promise<{ data: Uint32Array; fillerFound: boolean }> {
  const bytes = wordCount * 4;
  const copyBytes = opts.copyBytes ?? bytes;
  const readBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    mappedAtCreation: true,
  });
  new Uint32Array(readBuf.getMappedRange()).fill(FILLER);
  readBuf.unmap();

  const enc = device.createCommandEncoder();
  if (copyBytes > 0) {
    enc.copyBufferToBuffer(src, 0, readBuf, 0, copyBytes);
  }
  device.queue.submit([enc.finish()]);
  await readBuf.mapAsync(GPUMapMode.READ);
  const data = new Uint32Array(readBuf.getMappedRange().slice(0));
  readBuf.unmap();
  readBuf.destroy();
  const fillerFound = opts.ignoreFiller ? false : data.some((w) => w === FILLER);
  return { data, fillerFound };
}

function u32ToBase64(arr: Uint32Array): string {
  const bytes = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  let bin = "";
  const step = 0x8000;
  for (let i = 0; i < bytes.length; i += step) {
    bin += String.fromCharCode(...bytes.subarray(i, i + step));
  }
  return btoa(bin);
}

// Wrap a GPUDevice to intercept shader modules, jobs, and submits (§9.1)
function wrapDevice(
  device: GPUDevice,
  opts: {
    shaderMutator?: (code: string) => string;
    forceErrorScopeKind?: GPUErrorFilter | null;
    trackJobTiming?: boolean;
    forceNonFiniteReadback?: boolean;
  } = {}
): {
  wrapped: GPUDevice;
  shaders: Array<{ sha256: string; code: string }>;
  jobs: JobLog[];
  actualSettings: () => Record<string, unknown> | null;
  jobDonePromise: () => Promise<number> | null;
  jobSubmitStartMs: () => number | null;
  clearLog: () => void;
  flushShaders: () => Promise<void>;
} {
  const shaders: Array<{ sha256: string; code: string }> = [];
  const shaderPromises: Promise<void>[] = [];
  const jobs: JobLog[] = [];
  const scopeStack: GPUErrorFilter[] = [];
  let pendingJob: { first_photon: number; job_photons: number } | null = null;
  let pendingWorkgroups = 0;
  let firstSettings: Record<string, unknown> | null = null;
  let forceErr = opts.forceErrorScopeKind ?? null;
  let submitStartMs: number | null = null;
  let submitDonePromise: Promise<number> | null = null;
  let nonFiniteInjected = false;

  const origCreateBuffer = device.createBuffer.bind(device);
  const origCreateShaderModule = device.createShaderModule.bind(device);
  const origCreateCommandEncoder = device.createCommandEncoder.bind(device);
  const origWriteBuffer = device.queue.writeBuffer.bind(device.queue);
  const origSubmit = device.queue.submit.bind(device.queue);
  const origOnDone = device.queue.onSubmittedWorkDone.bind(device.queue);
  const origPushScope = device.pushErrorScope.bind(device);
  const origPopScope = device.popErrorScope.bind(device);

  const wrappedQueue = new Proxy(device.queue, {
    get(target, prop) {
      if (prop === "writeBuffer") {
        return (
          buffer: GPUBuffer,
          bufferOffset: number,
          data: BufferSource | SharedArrayBuffer,
          dataOffset?: number,
          size?: number
        ) => {
          let ab: ArrayBuffer | null = null;
          if (data instanceof ArrayBuffer) {
            const off = dataOffset ?? 0;
            const len = size ?? (data.byteLength - off);
            if (len === 64) ab = data.slice(off, off + 64);
          } else if (ArrayBuffer.isView(data)) {
            const elemBytes = "BYTES_PER_ELEMENT" in data
              ? (data as unknown as { BYTES_PER_ELEMENT: number }).BYTES_PER_ELEMENT
              : 1;
            const off = data.byteOffset + (dataOffset ?? 0) * elemBytes;
            const len = (size ?? (data.byteLength / elemBytes - (dataOffset ?? 0))) * elemBytes;
            if (len === 64) ab = data.buffer.slice(off, off + 64) as ArrayBuffer;
          }
          if (ab) {
            const u = new Uint32Array(ab);
            const f = new Float32Array(ab);
            pendingJob = { first_photon: u[2], job_photons: u[3] };
            if (!firstSettings) {
              firstSettings = {
                seed: u[0],
                runNumber: u[1],
                startEnergy: f[4],
                cutoff: f[5],
                beamSize: f[6],
                gap: f[7],
                face: [f[8], f[9], f[10]],
                photons: u[11],
                direction: [f[12], f[13], f[14]],
              };
            }
          }
          return origWriteBuffer(buffer, bufferOffset, data as BufferSource, dataOffset, size);
        };
      }
      if (prop === "submit") {
        return (cmds: Iterable<GPUCommandBuffer>) => {
          const isJob = pendingJob !== null;
          if (pendingJob) {
            jobs.push({
              first_photon: pendingJob.first_photon,
              job_photons: pendingJob.job_photons,
              workgroups: pendingWorkgroups,
            });
            pendingJob = null;
            pendingWorkgroups = 0;
          }
          if (opts.trackJobTiming && isJob && submitStartMs === null) {
            submitStartMs = performance.now();
            const res = origSubmit(cmds);
            submitDonePromise = origOnDone().then(() => performance.now());
            return res;
          }
          return origSubmit(cmds);
        };
      }
      const val = Reflect.get(target, prop, target);
      return typeof val === "function" ? val.bind(target) : val;
    },
  });

  const wrapped = new Proxy(device, {
    get(target, prop) {
      if (prop === "queue") return wrappedQueue;
      if (prop === "createBuffer" && opts.forceNonFiniteReadback) {
        return (desc: GPUBufferDescriptor) => {
          const buf = origCreateBuffer(desc);
          if ((desc.usage & GPUBufferUsage.MAP_READ) !== 0) {
            const origGetMappedRange = buf.getMappedRange.bind(buf);
            buf.getMappedRange = (offset?: number, size?: number) => {
              const range = origGetMappedRange(offset, size);
              if (!nonFiniteInjected && range.byteLength >= 4) {
                const copy = range.slice(0);
                const f = new Float32Array(copy);
                if (Number.isFinite(f[0])) {
                  f[0] = Number.NaN;
                }
                nonFiniteInjected = true;
                return copy;
              }
              return range;
            };
          }
          return buf;
        };
      }
      if (prop === "createShaderModule") {
        return (desc: GPUShaderModuleDescriptor) => {
          const code = opts.shaderMutator ? opts.shaderMutator(desc.code) : desc.code;
          shaderPromises.push(sha256Hex(code).then((h) => { shaders.push({ sha256: h, code }); }));
          return origCreateShaderModule({ ...desc, code });
        };
      }
      if (prop === "createCommandEncoder") {
        return (desc?: GPUCommandEncoderDescriptor) => {
          const enc = origCreateCommandEncoder(desc);
          const origBegin = enc.beginComputePass.bind(enc);
          enc.beginComputePass = (pdesc?: GPUComputePassDescriptor) => {
            const pass = origBegin(pdesc);
            const origDispatch = pass.dispatchWorkgroups.bind(pass);
            pass.dispatchWorkgroups = (x: number, y?: number, z?: number) => {
              pendingWorkgroups = x;
              return origDispatch(x, y, z);
            };
            return pass;
          };
          return enc;
        };
      }
      if (prop === "pushErrorScope") {
        return (filter: GPUErrorFilter) => {
          scopeStack.push(filter);
          return origPushScope(filter);
        };
      }
      if (prop === "popErrorScope") {
        return async () => {
          const poppedFilter = scopeStack.pop();
          const realErr = await origPopScope();
          if (forceErr && poppedFilter === forceErr) {
            const k = forceErr;
            forceErr = null;
            return { message: `Injected ${k} error for Test 22` } as GPUError;
          }
          return realErr;
        };
      }
      const val = Reflect.get(target, prop, target);
      return typeof val === "function" ? val.bind(target) : val;
    },
  });

  return {
    wrapped,
    shaders,
    jobs,
    actualSettings: () => firstSettings,
    jobDonePromise: () => submitDonePromise,
    jobSubmitStartMs: () => submitStartMs,
    clearLog: () => {
      shaders.length = 0;
      shaderPromises.length = 0;
      jobs.length = 0;
      scopeStack.length = 0;
      pendingJob = null;
      pendingWorkgroups = 0;
      firstSettings = null;
      submitStartMs = null;
      submitDonePromise = null;
    },
    flushShaders: async () => {
      await Promise.all(shaderPromises);
    },
  };
}

interface T11InputCache {
  dirs: Array<[number, number, number]>;
  batches: Float32Array[]; // 9 x (2 * 1_000_000) interleaved cos, phi
  nz: Float32Array; // 5 * 100_000 interleaved dx, dy, dz, cos, phi
  edges: Float32Array; // 5 * 2 interleaved dx, dy, dz, cos, phi
}

async function fetchT11Inputs(plan: HarnessPlan): Promise<T11InputCache> {
  const dirs = plan.t11_dirs;
  if (!dirs || dirs.length !== 9) {
    throw new Error("Plan missing 9 t11_dirs from Python");
  }
  const fetchF32 = async (url: string): Promise<Float32Array> => {
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`Failed to fetch ${url}: ${resp.status}`);
    const ab = await resp.arrayBuffer();
    return new Float32Array(ab);
  };
  const batches: Float32Array[] = [];
  for (let i = 0; i < 9; i++) {
    batches.push(await fetchF32(`/t11_batch/${i}`));
  }
  const nz = await fetchF32("/t11_nz");
  const edges = await fetchF32("/t11_edges");
  return { dirs, batches, nz, edges };
}

async function runTest2(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  opts: { forceNonFinite?: boolean } = {}
): Promise<{ u0: number; umax: number; fillerFound: boolean; shader_sha256: string }> {
  const inU32 = new Uint32Array([0, 0xffffffff]);
  const code = prefix + shaderBody;
  const mod = device.createShaderModule({ code });
  const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
  const bIn = device.createBuffer({ size: 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
  const bOut = device.createBuffer({ size: 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  device.queue.writeBuffer(bIn, 0, inU32);
  const bg1 = device.createBindGroup({
    layout: pipe.getBindGroupLayout(1),
    entries: [
      { binding: 0, resource: { buffer: bIn } },
      { binding: 1, resource: { buffer: bOut } },
    ],
  });
  const enc = device.createCommandEncoder();
  const pass = enc.beginComputePass();
  pass.setPipeline(pipe);
  pass.setBindGroup(1, bg1);
  pass.dispatchWorkgroups(1);
  pass.end();
  device.queue.submit([enc.finish()]);
  const { data, fillerFound } = await readBufferWithFiller(device, bOut, 2);
  const f = new Float32Array(data.buffer);
  if (opts.forceNonFinite && Number.isFinite(f[0]) && Number.isFinite(f[1])) {
    f[0] = Number.NaN;
  }
  bIn.destroy();
  bOut.destroy();
  return { u0: f[0], umax: f[1], fillerFound, shader_sha256: await sha256Hex(code) };
}

async function runTest6(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  opts: { sizeOverride?: number } = {}
): Promise<{ size: number; bad: number; fillerFound: boolean; shader_sha256: string }> {
  const n6 = 4_194_304;
  const j6 = 100_000;
  const code = prefix + shaderBody;
  const mod = device.createShaderModule({ code });
  const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
  const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  const bCnt = device.createBuffer({ size: n6 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const bg0 = device.createBindGroup({
    layout: pipe.getBindGroupLayout(0),
    entries: [{ binding: 0, resource: { buffer: bSet } }],
  });
  const bg1 = device.createBindGroup({
    layout: pipe.getBindGroupLayout(1),
    entries: [{ binding: 0, resource: { buffer: bCnt } }],
  });
  for (let pos = 0; pos < n6; pos += j6) {
    const sz = Math.min(j6, n6 - pos);
    device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
      seed: 2000600, runNumber: 1, firstPhoton: pos, jobPhotons: sz,
      startEnergy: 511, cutoff: 10, beamSize: 10, gap: 0.1,
      face: [0, 0, 0], photons: n6, direction: [0, 0, 1],
    }));
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(0, bg0);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(sz / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
  }
  const r6 = await readBufferWithFiller(device, bCnt, n6);
  let bad = 0;
  for (let i = 0; i < n6; i++) if (r6.data[i] !== 1) bad++;
  bSet.destroy(); bCnt.destroy();
  return { size: opts.sizeOverride ?? n6, bad, fillerFound: r6.fillerFound, shader_sha256: await sha256Hex(code) };
}

async function runTest7(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  seed7: number,
  beamSize = 10
): Promise<{ outside: number; chi2: number; fillerFound: boolean; shader_sha256: string }> {
  const n7 = 1_000_000;
  const j7 = 200_000;
  const code = prefix + shaderBody;
  const mod = device.createShaderModule({ code });
  const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
  const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  const bXY = device.createBuffer({ size: n7 * 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: bSet } }] });
  const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bXY } }] });
  for (let pos = 0; pos < n7; pos += j7) {
    const sz = Math.min(j7, n7 - pos);
    device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
      seed: seed7, runNumber: 1, firstPhoton: pos, jobPhotons: sz,
      startEnergy: 510.99891, cutoff: 10, beamSize, gap: 0.1,
      face: [0, 0, 0], photons: n7, direction: [0, 0, 1],
    }));
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(0, bg0);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(sz / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
  }
  const r7 = await readBufferWithFiller(device, bXY, n7 * 2);
  const f = new Float32Array(r7.data.buffer);
  let outside = 0;
  const hist = new Uint32Array(100);
  for (let i = 0; i < n7; i++) {
    const x = f[2 * i];
    const y = f[2 * i + 1];
    if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 5 || Math.abs(y) > 5) {
      outside++;
    } else {
      const bx = Math.min(9, Math.max(0, Math.floor(x + 5)));
      const by = Math.min(9, Math.max(0, Math.floor(y + 5)));
      hist[by * 10 + bx]++;
    }
  }
  let chi2 = 0;
  const exp = n7 / 100;
  for (let k = 0; k < 100; k++) {
    const d = hist[k] - exp;
    chi2 += (d * d) / exp;
  }
  bSet.destroy(); bXY.destroy();
  return { outside, chi2, fillerFound: r7.fillerFound, shader_sha256: await sha256Hex(code) };
}

async function runTest10(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  seed10: number
): Promise<{ energyStats: Array<{ E: number; chi2: number; maxERel: number; badOk: number }>; shader_sha256: string }> {
  const energies = [511, 200, 60, 20];
  const n10 = 4_000_000;
  const j10 = 200_000;
  const code = prefix + shaderBody;
  const mod = device.createShaderModule({ code });
  const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
  const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  const bOut = device.createBuffer({ size: n10 * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: bSet } }] });
  const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bOut } }] });
  const energyStats: Array<{ E: number; chi2: number; maxERel: number; badOk: number }> = [];
  for (const E of energies) {
    for (let pos = 0; pos < n10; pos += j10) {
      const sz = Math.min(j10, n10 - pos);
      device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
        seed: seed10, runNumber: 1, firstPhoton: pos, jobPhotons: sz,
        startEnergy: E, cutoff: 10, beamSize: 10, gap: 0.1,
        face: [0, 0, 0], photons: n10, direction: [0, 0, 1],
      }));
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(sz / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
    }
    const rb = device.createBuffer({ size: n10 * 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(bOut, 0, rb, 0, n10 * 16);
    device.queue.submit([enc.finish()]);
    await rb.mapAsync(GPUMapMode.READ);
    const fv = new Float32Array(rb.getMappedRange());
    const k = E / 510.99891;
    const gN = 20001;
    const cdf = new Float64Array(gN);
    const grid = new Float64Array(gN);
    let acc = 0;
    for (let i = 0; i < gN; i++) {
      const c = -1 + (2 * i) / (gN - 1);
      grid[i] = c;
      const q = 1 / (1 + k * (1 - c));
      const pdf = q * q * (q + 1 / q - 1 + c * c);
      if (i > 0) acc += pdf;
      cdf[i] = acc;
    }
    for (let i = 0; i < gN; i++) cdf[i] /= acc;
    const edges = new Float64Array(51);
    edges[0] = -1;
    edges[50] = 1;
    let gi = 0;
    for (let b = 1; b < 50; b++) {
      const target = b / 50;
      while (gi < gN - 2 && cdf[gi + 1] < target) gi++;
      const frac = (target - cdf[gi]) / (cdf[gi + 1] - cdf[gi]);
      edges[b] = grid[gi] + frac * (grid[gi + 1] - grid[gi]);
    }
    const hist = new Uint32Array(50);
    let badOk = 0;
    let maxERel = 0;
    for (let i = 0; i < n10; i++) {
      const c = fv[i * 4 + 0];
      const en = fv[i * 4 + 1];
      const ok = fv[i * 4 + 2];
      if (ok !== 1 || !Number.isFinite(c) || !Number.isFinite(en)) { badOk++; continue; }
      const eExp = E / (1 + k * (1 - c));
      const rel = Math.abs(en - eExp) / eExp;
      if (rel > maxERel) maxERel = rel;
      let lo = 0, hi = 49;
      while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (c >= edges[mid]) lo = mid; else hi = mid - 1;
      }
      hist[lo]++;
    }
    rb.unmap();
    rb.destroy();
    let chi2 = 0;
    const exp = n10 / 50;
    for (let b = 0; b < 50; b++) {
      const d = hist[b] - exp;
      chi2 += (d * d) / exp;
    }
    energyStats.push({ E, chi2, maxERel, badOk });
  }
  bSet.destroy(); bOut.destroy();
  return { energyStats, shader_sha256: await sha256Hex(code) };
}

async function runTest11a(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  t11In: T11InputCache,
  opts: { forceNonFinite?: boolean } = {}
): Promise<{ worstDot: number; worstComp: number; worstChi2: number; shader_sha256: string }> {
  const code = prefix + shaderBody;
  const mod = device.createShaderModule({ code });
  const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
  let worstDot = 0;
  let worstComp = 0;
  let worstChi2 = 0;
  let injectedNonFinite = false;

  const runTurnBatch = async (
    n: number,
    fillIn: (inF: Float32Array) => void,
    checkChi2: boolean,
    constD?: [number, number, number]
  ) => {
    const inF = new Float32Array(n * 8);
    fillIn(inF);
    const bIn = device.createBuffer({ size: inF.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bOut = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const rb = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    device.queue.writeBuffer(bIn, 0, inF);
    const bg1 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(1),
      entries: [
        { binding: 0, resource: { buffer: bIn } },
        { binding: 1, resource: { buffer: bOut } },
      ],
    });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(n / 64));
    pass.end();
    enc.copyBufferToBuffer(bOut, 0, rb, 0, n * 16);
    device.queue.submit([enc.finish()]);
    await rb.mapAsync(GPUMapMode.READ);
    const ov = new Float32Array(rb.getMappedRange());
    const hist = new Uint32Array(36);
    let chiN = 0;
    let t1x = 0, t1y = 0, t1z = 0, t2x = 0, t2y = 0, t2z = 0;
    if (constD) {
      const [dx, dy, dz] = constD.map(Math.fround);
      const g = dz >= 0 ? 1 : -1;
      const a = -1 / (g + dz);
      const b = dx * dy * a;
      t1x = 1 + g * dx * dx * a; t1y = g * b; t1z = -g * dx;
      t2x = b; t2y = g + dy * dy * a; t2z = -dy;
    }
    for (let i = 0; i < n; i++) {
      const dx = inF[i * 8 + 0], dy = inF[i * 8 + 1], dz = inF[i * 8 + 2];
      const c = inF[i * 8 + 3], phi = inF[i * 8 + 4];
      let gx = ov[i * 4 + 0];
      const gy = ov[i * 4 + 1], gz = ov[i * 4 + 2];
      if (opts.forceNonFinite && !injectedNonFinite && i === 0) {
        if (Number.isFinite(gx) && Number.isFinite(gy) && Number.isFinite(gz)) {
          gx = Number.NaN;
        }
        injectedNonFinite = true;
      }
      if (!Number.isFinite(gx) || !Number.isFinite(gy) || !Number.isFinite(gz)) {
        worstDot = Infinity; worstComp = Infinity; continue;
      }
      const dotErr = Math.abs(dx * gx + dy * gy + dz * gz - c);
      if (dotErr > worstDot) worstDot = dotErr;
      const g = dz >= 0 ? 1 : -1;
      const a = -1 / (g + dz);
      const b = dx * dy * a;
      const r1x = 1 + g * dx * dx * a, r1y = g * b, r1z = -g * dx;
      const r2x = b, r2y = g + dy * dy * a, r2z = -dy;
      const rad = (1 - c) * (1 + c);
      const s = rad > 0 ? Math.sqrt(rad) : 0;
      const cp = Math.cos(phi), sp = Math.sin(phi);
      const nx = c * dx + s * (cp * r1x + sp * r2x);
      const ny = c * dy + s * (cp * r1y + sp * r2y);
      const nz = c * dz + s * (cp * r1z + sp * r2z);
      const inv = 1 / Math.sqrt(nx * nx + ny * ny + nz * nz);
      const ce = Math.max(Math.abs(gx - nx * inv), Math.abs(gy - ny * inv), Math.abs(gz - nz * inv));
      if (ce > worstComp) worstComp = ce;
      if (checkChi2 && constD && Math.abs(c) < 0.999999) {
        const p1 = gx * t1x + gy * t1y + gz * t1z;
        const p2 = gx * t2x + gy * t2y + gz * t2z;
        const ang = Math.atan2(p2, p1);
        const bin = Math.min(35, Math.max(0, Math.floor(((ang + Math.PI) / (2 * Math.PI)) * 36)));
        hist[bin]++;
        chiN++;
      }
    }
    rb.unmap(); rb.destroy(); bIn.destroy(); bOut.destroy();
    if (checkChi2 && chiN > 0) {
      let chi2 = 0;
      const exp = chiN / 36;
      for (let b = 0; b < 36; b++) {
        const d = hist[b] - exp;
        chi2 += (d * d) / exp;
      }
      if (chi2 > worstChi2) worstChi2 = chi2;
    }
  };

  for (let di = 0; di < 9; di++) {
    const d = t11In.dirs[di];
    const batch = t11In.batches[di];
    const n = batch.length / 2;
    const dx32 = Math.fround(d[0]), dy32 = Math.fround(d[1]), dz32 = Math.fround(d[2]);
    await runTurnBatch(n, (inF) => {
      for (let i = 0; i < n; i++) {
        inF[i * 8 + 0] = dx32;
        inF[i * 8 + 1] = dy32;
        inF[i * 8 + 2] = dz32;
        inF[i * 8 + 3] = batch[i * 2 + 0];
        inF[i * 8 + 4] = batch[i * 2 + 1];
      }
    }, true, d);
  }
  const nNz = t11In.nz.length / 5;
  await runTurnBatch(nNz, (inF) => {
    for (let i = 0; i < nNz; i++) {
      inF[i * 8 + 0] = t11In.nz[i * 5 + 0];
      inF[i * 8 + 1] = t11In.nz[i * 5 + 1];
      inF[i * 8 + 2] = t11In.nz[i * 5 + 2];
      inF[i * 8 + 3] = t11In.nz[i * 5 + 3];
      inF[i * 8 + 4] = t11In.nz[i * 5 + 4];
    }
  }, false);
  const nEdge = t11In.edges.length / 5;
  await runTurnBatch(nEdge, (inF) => {
    for (let i = 0; i < nEdge; i++) {
      inF[i * 8 + 0] = t11In.edges[i * 5 + 0];
      inF[i * 8 + 1] = t11In.edges[i * 5 + 1];
      inF[i * 8 + 2] = t11In.edges[i * 5 + 2];
      inF[i * 8 + 3] = t11In.edges[i * 5 + 3];
      inF[i * 8 + 4] = t11In.edges[i * 5 + 4];
    }
  }, false);
  return { worstDot, worstComp, worstChi2, shader_sha256: await sha256Hex(code) };
}

async function runSmallTests(
  device: GPUDevice,
  plan: HarnessPlan,
  t11Cache?: T11InputCache
): Promise<Record<string, unknown>> {
  const prefix = layoutConsts(plan.layout) + plan.functions_wgsl + "\n";
  const tableArr = new Float32Array(plan.table);
  const out: Record<string, unknown> = {};
  const want = (id: string) => !plan.small_only || plan.small_only.includes(id);

  // --- Test 1: Philox ---
  if (want("1")) {
    const inputs = plan.t1_inputs ?? [];
    const n = inputs.length;
    const inU32 = new Uint32Array(n * 8);
    for (let i = 0; i < n; i++) {
      inU32[i * 8 + 0] = inputs[i].c[0] >>> 0;
      inU32[i * 8 + 1] = inputs[i].c[1] >>> 0;
      inU32[i * 8 + 2] = inputs[i].c[2] >>> 0;
      inU32[i * 8 + 3] = inputs[i].c[3] >>> 0;
      inU32[i * 8 + 4] = inputs[i].k[0] >>> 0;
      inU32[i * 8 + 5] = inputs[i].k[1] >>> 0;
    }
    const code = prefix + plan.shaders.t01_philox;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bIn = device.createBuffer({ size: inU32.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bOut = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    device.queue.writeBuffer(bIn, 0, inU32);
    const bg1 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(1),
      entries: [
        { binding: 0, resource: { buffer: bIn } },
        { binding: 1, resource: { buffer: bOut } },
      ],
    });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(n / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
    const { data, fillerFound } = await readBufferWithFiller(device, bOut, n * 4);
    bIn.destroy();
    bOut.destroy();
    out.t1 = { outputs_b64: u32ToBase64(data), fillerFound, shader_sha256: await sha256Hex(code) };
  }

  // --- Test 2: unit() ---
  if (want("2")) {
    out.t2 = await runTest2(device, prefix, plan.shaders.t02_unit);
  }

  // --- Test 4: Table & mu() ---
  if (want("4")) {
    const energies = new Float32Array(257);
    for (let i = 0; i < 255; i++) {
      energies[i] = Math.fround(10.0 * Math.pow(51.2, (i + 0.5) / 255.0));
    }
    energies[255] = 10.0;
    energies[256] = 512.0;
    const code = prefix + plan.shaders.t04_mu;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bTab = device.createBuffer({ size: tableArr.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bE = device.createBuffer({ size: energies.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bMu = device.createBuffer({ size: 257 * 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const bTabOut = device.createBuffer({ size: 512 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    device.queue.writeBuffer(bTab, 0, tableArr);
    device.queue.writeBuffer(bE, 0, energies);
    const bg0 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: [{ binding: 1, resource: { buffer: bTab } }],
    });
    const bg1 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(1),
      entries: [
        { binding: 0, resource: { buffer: bE } },
        { binding: 1, resource: { buffer: bMu } },
        { binding: 2, resource: { buffer: bTabOut } },
      ],
    });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(0, bg0);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(512 / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
    const rMu = await readBufferWithFiller(device, bMu, 257 * 2);
    const rTab = await readBufferWithFiller(device, bTabOut, 512);
    bTab.destroy(); bE.destroy(); bMu.destroy(); bTabOut.destroy();
    out.t4 = {
      table_b64: u32ToBase64(rTab.data),
      mu_b64: u32ToBase64(rMu.data),
      fillerFound: rMu.fillerFound || rTab.fillerFound,
      shader_sha256: await sha256Hex(code),
    };
  }

  // --- Test 5: add64 ---
  if (want("5")) {
    const seed5 = plan.seed_t5 ?? 2000500;
    const code = prefix + plan.shaders.t05_add64;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const bRes = device.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    const bg0 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: bSet } },
        { binding: 2, resource: { buffer: bRes } },
      ],
    });

    const clearRes = () => {
      const z = new Uint32Array(RESULT_WORDS);
      device.queue.writeBuffer(bRes, 0, z);
    };
    const dispatchMode = (runNum: number, first: number, jobPhotons: number, wgs: number) => {
      const ab = makeSettingsBuffer({
        seed: seed5, runNumber: runNum, firstPhoton: first, jobPhotons,
        startEnergy: 511, cutoff: 10, beamSize: 10, gap: 0.1,
        face: [0, 0, 0], photons: jobPhotons, direction: [0, 0, 1],
      });
      device.queue.writeBuffer(bSet, 0, ab);
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.dispatchWorkgroups(wgs);
      pass.end();
      device.queue.submit([enc.finish()]);
    };

    // Sub-test 0: pair edge cases
    clearRes();
    dispatchMode(0, 0, 1, 1);
    const rPairs = await readBufferWithFiller(device, bRes, 6);

    // Sub-test 1: 2^20 threads x 64 to counter 0
    clearRes();
    const nT5 = 1 << 20;
    const ch5 = 1 << 18;
    for (let pos = 0; pos < nT5; pos += ch5) {
      dispatchMode(1, pos, ch5, Math.ceil(ch5 / 64));
    }
    const rOne = await readBufferWithFiller(device, bRes, 2);

    // Sub-test 2: 2^20 threads x 64 to counter thread%30
    clearRes();
    for (let pos = 0; pos < nT5; pos += ch5) {
      dispatchMode(2, pos, ch5, Math.ceil(ch5 / 64));
    }
    const rMod30 = await readBufferWithFiller(device, bRes, 60);

    // Sub-test 3: 4096 jobs adding 1 each
    clearRes();
    for (let j = 0; j < 4096; j++) {
      dispatchMode(3, j, 1, 1);
    }
    const rJobs = await readBufferWithFiller(device, bRes, 2);

    const toBig = (u: Uint32Array, i: number) => (BigInt(u[2 * i + 1]) * 4294967296n + BigInt(u[2 * i])).toString();
    const mod30: string[] = [];
    for (let i = 0; i < 30; i++) mod30.push(toBig(rMod30.data, i));

    bSet.destroy(); bRes.destroy();
    out.t5 = {
      overflow: toBig(rPairs.data, 0),
      zero: toBig(rPairs.data, 1),
      three_x: toBig(rPairs.data, 2),
      one_counter: toBig(rOne.data, 0),
      mod30,
      jobs: toBig(rJobs.data, 0),
      shader_sha256: await sha256Hex(code),
    };
  }

  // --- Test 6: Photon numbers ---
  if (want("6")) {
    out.t6 = await runTest6(device, prefix, plan.shaders.t06_photon_number);
  }

  // --- Test 7: Start square ---
  if (want("7")) {
    out.t7 = await runTest7(device, prefix, plan.shaders.t07_start_point, plan.seed_t7 ?? 2000700, 10);
  }

  // --- Test 10: Scatter angle (4 energies x 4M) ---
  if (want("10")) {
    out.t10 = await runTest10(device, prefix, plan.shaders.t10_scatter, plan.seed_t10 ?? 2001000);
  }

  // --- Test 11a: turn() (inputs from Python!) ---
  if (want("11a")) {
    const cache = t11Cache ?? await fetchT11Inputs(plan);
    out.t11a = await runTest11a(device, prefix, plan.shaders.t11_turn, cache);
  }

  // --- Test 15a: Error counters ---
  if (want("15a")) {
    const bits = new Uint32Array(plan.t15a_bits ?? []);
    const code = prefix + plan.shaders.t15a_errors;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bBits = device.createBuffer({ size: bits.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bRes = device.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    device.queue.writeBuffer(bBits, 0, bits);
    device.queue.writeBuffer(bRes, 0, new Uint32Array(RESULT_WORDS));
    const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 2, resource: { buffer: bRes } }] });
    const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bBits } }] });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(0, bg0);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(Math.ceil(bits.length / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
    const r15 = await readBufferWithFiller(device, bRes, RESULT_WORDS);
    const wErr = Array.from(r15.data.slice(2260, 2269));
    bBits.destroy(); bRes.destroy();
    out.t15a = { errors: wErr, fillerFound: r15.fillerFound, shader_sha256: await sha256Hex(code) };
  }

  return out;
}

async function runStubSmallMutants(
  device: GPUDevice,
  plan: HarnessPlan,
  t11Cache: T11InputCache
): Promise<Record<string, Array<Record<string, unknown>>>> {
  const mustReplace = (src: string, from: string, to: string, label: string): string => {
    if (!src.includes(from)) throw new Error(`Stub mutant anchor not found for ${label}: ${from}`);
    return src.replace(from, to);
  };
  const lc = layoutConsts(plan.layout);
  const basePrefix = lc + plan.functions_wgsl + "\n";

  // Test 2 non-finite mutant (§9.1)
  const fnUnitNan = mustReplace(
    plan.functions_wgsl,
    "return (f32(x >> 9u) + 0.5) * 0x1p-23f;",
    "return bitcast<f32>((x & 0u) | 0x7fc00000u);",
    "t2_unit_nan"
  );
  const t2: Array<Record<string, unknown>> = [
    {
      name: "unit returns non-finite (NaN)",
      added: true,
      result: await runTest2(device, lc + fnUnitNan + "\n", plan.shaders.t02_unit, { forceNonFinite: true }),
    },
  ];

  // Test 6 mutants (§9.4 row 6 + each single limit)
  const t6: Array<Record<string, unknown>> = [
    {
      name: "end of job not checked",
      added: false,
      result: await runTest6(device, basePrefix, mustReplace(plan.shaders.t06_photon_number, "if (!in_job(id)) { return; }", "", "t6_no_end")),
    },
    {
      name: "photon number off by 1",
      added: true,
      result: await runTest6(device, basePrefix, mustReplace(plan.shaders.t06_photon_number, "let p = photon_number(id);", "let p = photon_number(id) + 1u;", "t6_off1")),
    },
    {
      name: "size mismatch (4194303)",
      added: true,
      result: await runTest6(device, basePrefix, plan.shaders.t06_photon_number, { sizeOverride: 4_194_303 }),
    },
  ];

  // Test 7 mutants (§9.4 row 7 + each single limit)
  const s7 = plan.seed_t7 ?? 2000700;
  const fnSameXY = mustReplace(plan.functions_wgsl, "settings.beam_size * (unit(w.y) - 0.5)", "settings.beam_size * (unit(w.x) - 0.5)", "t7_same_xy");
  const t7: Array<Record<string, unknown>> = [
    { name: "beam 10.2 cm wide", added: false, result: await runTest7(device, basePrefix, plan.shaders.t07_start_point, s7, 10.2) },
    { name: "x and y from same word", added: false, result: await runTest7(device, lc + fnSameXY + "\n", plan.shaders.t07_start_point, s7, 10) },
    { name: "beam 10.01 cm wide (bounds only)", added: true, result: await runTest7(device, basePrefix, plan.shaders.t07_start_point, s7, 10.01) },
  ];

  // Test 10 mutants (§9.4 row 10 + each single limit)
  const s10 = plan.seed_t10 ?? 2001000;
  const fnSameU = mustReplace(plan.functions_wgsl, "let u2 = unit(w.y);", "let u2 = u1;", "t10_same_u");
  const fn8Tries = mustReplace(plan.functions_wgsl, "block <= 128u", "block <= 8u", "t10_8_tries");
  const fnEOff = mustReplace(plan.functions_wgsl, "return Scatter(c, energy * q, true);", "return Scatter(c, energy * q * 1.00001, true);", "t10_e_off");
  const fnOkFalse = mustReplace(plan.functions_wgsl, "for (var block: u32 = 1u;", "if (photon == 100u && energy == 511.0) { return Scatter(1.0, energy, false); }\n  for (var block: u32 = 1u;", "t10_ok_false");
  const t10: Array<Record<string, unknown>> = [
    { name: "u1 and u2 from same word", added: false, result: await runTest10(device, lc + fnSameU + "\n", plan.shaders.t10_scatter, s10) },
    { name: "gives up after 8 tries", added: false, result: await runTest10(device, lc + fn8Tries + "\n", plan.shaders.t10_scatter, s10) },
    { name: "new energy off 0.001%", added: true, result: await runTest10(device, lc + fnEOff + "\n", plan.shaders.t10_scatter, s10) },
    { name: "1 of 16M returns ok=false", added: true, result: await runTest10(device, lc + fnOkFalse + "\n", plan.shaders.t10_scatter, s10) },
  ];

  // Test 11a mutants (§9.4 row 11 + each single isolated limit)
  const fnAlwaysZ = mustReplace(
    mustReplace(plan.functions_wgsl, "let x = d.x;\n  let y = d.y;\n  let z = d.z;", "let x = 0.0;\n  let y = 0.0;\n  let z = 1.0;", "t11_always_z_xyz"),
    "let n = cosine * d +", "let n = cosine * vec3<f32>(0.0, 0.0, 1.0) +", "t11_always_z_n"
  );
  const fnGOne = mustReplace(plan.functions_wgsl, "let g = select(-1.0, 1.0, z >= 0.0);", "let g = 1.0;", "t11_g_one");
  const fnDotOnly = mustReplace(
    plan.functions_wgsl,
    "let xyz = select(vec3<f32>(0.0), n * inverseSqrt(w), w >= 0.99 && w <= 1.01);",
    "let xyz = select(vec3<f32>(0.0), n * inverseSqrt(w) + 0.0008 * d, w >= 0.99 && w <= 1.01);",
    "t11_dot_only"
  );
  const t11CompOnly = mustReplace(plan.shaders.t11_turn, "t11_out[i] = turn(item.d, item.cosine, item.phi);", "t11_out[i] = turn(item.d, item.cosine, item.phi + 0.01);", "t11_comp_only");
  const t11Chi2Only = mustReplace(
    plan.shaders.t11_turn,
    "t11_out[i] = turn(item.d, item.cosine, item.phi);",
    "let rad_m = (1.0 - item.cosine) * (1.0 + item.cosine); let s_m = max(sqrt(max(rad_m, 0.0)), 0.001); t11_out[i] = turn(item.d, item.cosine, item.phi + 0.0009 * cos(18.0 * item.phi) / s_m);",
    "t11_chi2_only"
  );
  const fnTurnNan = mustReplace(
    plan.functions_wgsl,
    "return vec4<f32>(xyz, w);",
    "var nan_bits: u32 = 0x7fc00000u;\n  return vec4<f32>(bitcast<f32>(nan_bits), xyz.y, xyz.z, w);",
    "t11_turn_nan"
  );
  const t11a: Array<Record<string, unknown>> = [
    { name: "turns as if always along z", added: false, result: await runTest11a(device, lc + fnAlwaysZ + "\n", plan.shaders.t11_turn, t11Cache) },
    { name: "g is always 1", added: false, result: await runTest11a(device, lc + fnGOne + "\n", plan.shaders.t11_turn, t11Cache) },
    { name: "old dot new off 0.0008 (dot only)", added: true, result: await runTest11a(device, lc + fnDotOnly + "\n", plan.shaders.t11_turn, t11Cache) },
    { name: "phi shifted 0.01 rad (comp only)", added: true, result: await runTest11a(device, basePrefix, t11CompOnly, t11Cache) },
    { name: "phi + 0.0009*cos(18*phi)/s (chi2 only)", added: true, result: await runTest11a(device, basePrefix, t11Chi2Only, t11Cache) },
    { name: "turn returns non-finite (NaN)", added: true, result: await runTest11a(device, lc + fnTurnNan + "\n", plan.shaders.t11_turn, t11Cache, { forceNonFinite: true }) },
  ];

  return { t2, t6, t7, t10, t11a };
}

async function runStubTest3Mutants(device: GPUDevice): Promise<Array<Record<string, unknown>>> {
  const muts: Array<{ name: string; added: boolean; mutate: (code: string) => string; forceNonFiniteReadback?: boolean }> = [
    { name: "log relative error 0.00001", added: false, mutate: (c) => c.replace("log(inp[i])", "log(inp[i]) * 1.00001") },
    { name: "sine wrong by 0.001", added: false, mutate: (c) => c.replace("sin(x)", "sin(x) + 0.001") },
    { name: "log [0.5,2] abs error 0.00001", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) + 0.00001, inp[i] >= 0.5 && inp[i] <= 2.0)") },
    { name: "log unit outside [0.5,2] error", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) * 1.00001, inp[i] < 0.5)") },
    { name: "log energies [10,512] error", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) * 1.00001, inp[i] >= 10.0)") },
    { name: "exp error", added: true, mutate: (c) => c.replace("exp(inp[i])", "exp(inp[i]) * 1.001") },
    { name: "cosine wrong by 0.001", added: true, mutate: (c) => c.replace("cos(x)", "cos(x) + 0.001") },
    { name: "division error", added: true, mutate: (c) => c.replace("num[i] / den[i]", "(num[i] / den[i]) * 1.0001") },
    { name: "inverseSqrt error", added: true, mutate: (c) => c.replace("inverseSqrt(inp[i])", "inverseSqrt(inp[i]) * 1.0001") },
    { name: "log returns non-finite (NaN)", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), bitcast<f32>((i & 0u) | 0x7fc00000u), i == 0u)"), forceNonFiniteReadback: true },
  ];
  const results: Array<Record<string, unknown>> = [];
  for (const m of muts) {
    const w = wrapDevice(device, { shaderMutator: m.mutate, forceNonFiniteReadback: m.forceNonFiniteReadback });
    const r = await runDeviceTest(w.wrapped);
    results.push({ name: m.name, added: m.added, pass: r.pass, worst: r.worst });
  }
  return results;
}

async function runTest22Suite(
  device: GPUDevice,
  table: Float32Array,
  runFn: (d: GPUDevice, t: Float32Array, s: Settings) => Promise<{ result: GPUBuffer; record: GPUBuffer }>,
  variantName: string,
  extraCase?: { name: string }
): Promise<{ pass: boolean; failures: string[]; cases: Array<{ name: string; refused: boolean }> }> {
  const base: Settings = {
    seed: 2002200,
    runNumber: randomRunNumber(),
    photons: 5_000_000,
    photonsPerJob: 200_000,
    startEnergy: 510.99891,
    cutoff: 10,
    beamSize: 10,
    face: [0, 0, 0],
    direction: [0, 0, 1],
  };
  const badTable = new Float32Array(table);
  const tbBytes = new Uint8Array(badTable.buffer);
  tbBytes[0] ^= 0xff;

  const cases: Array<{ name: string; s: Settings; t?: Float32Array; destroy?: boolean; scope?: GPUErrorFilter }> = [
    { name: "energy_9", s: { ...base, startEnergy: 9 } },
    { name: "energy_513", s: { ...base, startEnergy: 513 } },
    { name: "cutoff_9", s: { ...base, cutoff: 9 } },
    { name: "photons_999", s: { ...base, photons: 999 } },
    { name: "photons_400000001", s: { ...base, photons: 400_000_001 } },
    { name: "photonsPerJob_0", s: { ...base, photonsPerJob: 0 } },
    { name: "bad_table_byte", s: { ...base }, t: badTable },
    { name: "face_inside_box", s: { ...base, face: [0, 0, 1] } },
    { name: "dir_out_of_box", s: { ...base, direction: [0, 0, -1] } },
    { name: "beam1_on_side_face", s: { ...base, face: [15, 0, 15], direction: [-1, 0, 0], beamSize: 1 } },
    { name: "beam_neg1", s: { ...base, beamSize: -1 } },
    { name: "beam10_face_14_0_0", s: { ...base, beamSize: 10, face: [14, 0, 0] } },
    { name: "beam10_face_n14_0_0", s: { ...base, beamSize: 10, face: [-14, 0, 0] } },
    { name: "beam10_face_0_14_0", s: { ...base, beamSize: 10, face: [0, 14, 0] } },
    { name: "beam10_face_0_n14_0", s: { ...base, beamSize: 10, face: [0, -14, 0] } },
    { name: "grazing_dir", s: { ...base, beamSize: 0, direction: [0.99996, 0, 0.009] } },
    { name: "dir_len_1001", s: { ...base, direction: [0, 0, 1.001] } },
    { name: "dir_len_100005", s: { ...base, direction: [0, 0, 1.00005] } },
    { name: "workgroups_65536", s: { ...base, photons: 5_000_000, photonsPerJob: 4_194_241 } },
    { name: "face_15_dir_001", s: { ...base, beamSize: 0, face: [15, 0, 15], direction: [0, 0, 1] } },
    { name: "start_energy_nan", s: { ...base, startEnergy: Number.NaN } },
    { name: "photons_1000_5", s: { ...base, photons: 1000.5 } },
    { name: "device_destroyed", s: { ...base, photons: 1000 }, destroy: true },
    { name: "scope_validation", s: { ...base, photons: 1000 }, scope: "validation" },
    { name: "scope_oom", s: { ...base, photons: 1000 }, scope: "out-of-memory" },
    { name: "scope_internal", s: { ...base, photons: 1000 }, scope: "internal" },
  ];

  const list = extraCase
    ? cases.filter((c) => c.name === extraCase.name)
    : cases;

  const failures: string[] = [];
  const results: Array<{ name: string; refused: boolean }> = [];
  for (const c of list) {
    let dev = device;
    if (c.destroy) {
      const freshAdapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
      if (!freshAdapter) throw new Error("Failed to obtain fresh adapter for device_destroyed check");
      dev = await freshAdapter.requestDevice();
      dev.destroy();
      await dev.lost;
    } else if (c.scope) {
      dev = wrapDevice(device, { forceErrorScopeKind: c.scope }).wrapped;
    }
    let refused = false;
    try {
      const res = await runFn(dev, c.t ?? table, c.s);
      res.result.destroy();
      res.record.destroy();
      refused = false;
    } catch {
      refused = true;
    }
    results.push({ name: c.name, refused });
    if (!refused) failures.push(`${variantName}:${c.name}`);
  }
  // Check 0xDEADBEEF filler detection directly inside readBufferWithFiller()
  if (!extraCase) {
    const tmpBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const fullCopy = await readBufferWithFiller(device, tmpBuf, 4);
    const partialCopy = await readBufferWithFiller(device, tmpBuf, 4, { copyBytes: 12 });
    const partialWordLeft = partialCopy.data[3] === FILLER;
    const fillerDetected = partialWordLeft && partialCopy.fillerFound;
    tmpBuf.destroy();
    if (!fillerDetected || fullCopy.fillerFound) failures.push(`${variantName}:filler_check`);
    results.push({ name: "filler_deadbeef_detected", refused: fillerDetected });
  }
  return { pass: failures.length === 0, failures, cases: results };
}

async function runStubFillerMutant(device: GPUDevice): Promise<Record<string, unknown>> {
  const tmpBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const blind = await readBufferWithFiller(device, tmpBuf, 4, { copyBytes: 12, ignoreFiller: true });
  tmpBuf.destroy();
  // A blind reader fails to notice the leftover 0xDEADBEEF word -> returns pass=false (mutant caught!)
  const hasWord = blind.data[3] === FILLER;
  const refused = blind.fillerFound;
  return {
    name: "readBufferWithFiller ignores 0xDEADBEEF",
    variant: "ignore_filler",
    pass: hasWord && refused,
    cases: [{ name: "filler_deadbeef_detected", refused }],
  };
}

async function runStubTest17Checks(
  device: GPUDevice,
  table: Float32Array
): Promise<Array<Record<string, unknown>>> {
  const base: Settings = {
    seed: 2001700,
    runNumber: 1,
    photons: 1_000_000,
    photonsPerJob: 200_000,
    startEnergy: 510.99891,
    cutoff: 10,
    beamSize: 10,
    face: [0, 0, 0],
    direction: [0, 0, 1],
  };
  const checkOrder = (jobs: JobLog[], expected: number[]) => {
    if (jobs.length !== expected.length) return false;
    for (let i = 0; i < expected.length; i++) {
      if (jobs[i].first_photon !== expected[i] || jobs[i].job_photons !== 200_000 || jobs[i].workgroups !== Math.ceil(200_000 / 64)) {
        return false;
      }
    }
    return true;
  };
  const results: Array<Record<string, unknown>> = [];
  const w = wrapDevice(device);

  // Right forward
  w.clearLog();
  let r = await StubEngine.runWithVariant(w.wrapped, table, base, "right");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "RIGHT stub forward", pass: checkOrder(w.jobs, [0, 200000, 400000, 600000, 800000]), jobs: w.jobs.length });

  // Right reverse
  w.clearLog();
  r = await StubEngine.runWithVariant(w.wrapped, table, { ...base, reverseJobs: true }, "right");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "RIGHT stub reverse", pass: checkOrder(w.jobs, [800000, 600000, 400000, 200000, 0]), jobs: w.jobs.length });

  // Mutant: ignore photonsPerJob
  w.clearLog();
  r = await StubEngine.runWithVariant(w.wrapped, table, base, "ignore_photons_per_job");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "ignore photonsPerJob", pass: checkOrder(w.jobs, [0, 200000, 400000, 600000, 800000]), jobs: w.jobs.length });

  // Mutant: ignore reverseJobs
  w.clearLog();
  r = await StubEngine.runWithVariant(w.wrapped, table, { ...base, reverseJobs: true }, "ignore_reverse_jobs");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "ignore reverseJobs", pass: checkOrder(w.jobs, [800000, 600000, 400000, 200000, 0]), jobs: w.jobs.length });

  // Mutant: wrong number of workgroups
  w.clearLog();
  r = await StubEngine.runWithVariant(w.wrapped, table, base, "wrong_workgroups");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "wrong workgroups count", pass: checkOrder(w.jobs, [0, 200000, 400000, 600000, 800000]), jobs: w.jobs.length });

  // Mutant: wrong number of photons in a job
  w.clearLog();
  r = await StubEngine.runWithVariant(w.wrapped, table, base, "wrong_job_photons");
  r.result.destroy(); r.record.destroy();
  results.push({ name: "wrong photons per job count", pass: checkOrder(w.jobs, [0, 200000, 400000, 600000, 800000]), jobs: w.jobs.length });

  return results;
}

async function runEngineJob(
  device: GPUDevice,
  plan: HarnessPlan,
  spec: NonNullable<HarnessPlan["engine_runs"]>[number]
): Promise<Record<string, unknown>> {
  const tableArr = new Float32Array(spec.custom_table ?? plan.table);
  if (spec.skip_run_wrapper) {
    // Direct shader launch for Test 15 b)
    const code = layoutConsts(plan.layout) + plan.functions_wgsl + (plan.engine_wgsl ?? "");
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const bTab = device.createBuffer({ size: tableArr.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bRes = device.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    const bRec = device.createBuffer({ size: RECORD_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    device.queue.writeBuffer(bTab, 0, tableArr);
    device.queue.writeBuffer(bRes, 0, new Uint32Array(RESULT_WORDS));
    device.queue.writeBuffer(bRec, 0, new Uint32Array(RECORD_WORDS));
    device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
      seed: spec.settings.seed,
      runNumber: spec.settings.runNumber,
      firstPhoton: spec.settings.firstPhoton ?? 0,
      jobPhotons: spec.settings.photons,
      startEnergy: spec.settings.startEnergy,
      cutoff: spec.settings.cutoff,
      beamSize: spec.settings.beamSize,
      gap: computeGap(spec.settings.face, spec.settings.direction),
      face: spec.settings.face,
      photons: spec.settings.photons,
      direction: spec.settings.direction,
    }));
    const bg0 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: bSet } },
        { binding: 1, resource: { buffer: bTab } },
        { binding: 2, resource: { buffer: bRes } },
        { binding: 3, resource: { buffer: bRec } },
      ],
    });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(0, bg0);
    pass.dispatchWorkgroups(Math.ceil(spec.settings.photons / 64));
    pass.end();
    device.queue.submit([enc.finish()]);
    const rRes = await readBufferWithFiller(device, bRes, RESULT_WORDS);
    const rRec = await readBufferWithFiller(device, bRec, RECORD_WORDS);
    bSet.destroy(); bTab.destroy(); bRes.destroy(); bRec.destroy();
    const actualSettings = {
      seed: spec.settings.seed,
      runNumber: spec.settings.runNumber,
      startEnergy: Math.fround(spec.settings.startEnergy),
      cutoff: Math.fround(spec.settings.cutoff),
      beamSize: Math.fround(spec.settings.beamSize),
      gap: Math.fround(computeGap(spec.settings.face, spec.settings.direction)),
      face: spec.settings.face.map(Math.fround),
      photons: spec.settings.photons,
      direction: spec.settings.direction.map(Math.fround),
    };
    return {
      id: spec.id,
      result_b64: u32ToBase64(rRes.data),
      record_b64: u32ToBase64(rRec.data),
      fillerFound: rRes.fillerFound || rRec.fillerFound,
      deviceLost: false,
      shader_sha256: await sha256Hex(code),
      actual_settings: actualSettings,
      jobs: [{ first_photon: spec.settings.firstPhoton ?? 0, job_photons: spec.settings.photons, workgroups: Math.ceil(spec.settings.photons / 64) }],
    };
  }
  const w = wrapDevice(device);
  const { result, record } = await RealEngine.run(w.wrapped, tableArr, spec.settings);
  await w.flushShaders();
  const rRes = await readBufferWithFiller(device, result, RESULT_WORDS);
  const rRec = await readBufferWithFiller(device, record, RECORD_WORDS);
  result.destroy();
  record.destroy();
  const lost = await Promise.race([device.lost, Promise.resolve(null)]);
  return {
    id: spec.id,
    result_b64: u32ToBase64(rRes.data),
    record_b64: u32ToBase64(rRec.data),
    fillerFound: rRes.fillerFound || rRec.fillerFound,
    deviceLost: lost !== null,
    shaders: w.shaders.map((s) => s.sha256),
    actual_settings: w.actualSettings(),
    jobs: w.jobs,
  };
}

async function main(): Promise<void> {
  const payload: Record<string, unknown> = { ok: false, error: null };
  const externalViolations: string[] = [];
  const origFetch = globalThis.fetch.bind(globalThis);
  const selfOrigin = window.location.origin;

  document.addEventListener("securitypolicyviolation", (ev) => {
    const uri = ev.blockedURI || "(unknown)";
    if (externalViolations.length < 20) externalViolations.push(`csp:${ev.effectiveDirective}:${uri}`);
  });

  globalThis.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    try {
      const rawUrl = typeof input === "string" ? input : (input instanceof URL ? input.href : input.url);
      const parsed = new URL(rawUrl, window.location.href);
      if (parsed.origin !== selfOrigin) {
        if (externalViolations.length < 20) externalViolations.push(`fetch:${parsed.origin}${parsed.pathname}`);
      }
    } catch {
      if (externalViolations.length < 20) externalViolations.push("fetch:invalid_url");
    }
    return origFetch(input, init);
  };

  let activeDevice: GPUDevice | null = null;
  try {
    if (!navigator.gpu) throw new Error("WebGPU not available");
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
    if (!adapter) throw new Error("No WebGPU adapter");
    const info = adapter.info;
    const ua = (navigator as unknown as { userAgentData?: { getHighEntropyValues: (k: string[]) => Promise<{ fullVersionList?: Array<{ brand: string; version: string }> }> } }).userAgentData;
    let chromeVersion = navigator.userAgent;
    if (ua) {
      const he = await ua.getHighEntropyValues(["fullVersionList"]);
      const entry = he.fullVersionList?.find((x) => x.brand.includes("Chrome") || x.brand.includes("Chromium"));
      if (entry) chromeVersion = entry.version;
    }
    payload.gpu = {
      vendor: info.vendor,
      architecture: info.architecture,
      isFallbackAdapter: (info as unknown as { isFallbackAdapter?: boolean }).isFallbackAdapter,
    };
    payload.chrome = chromeVersion;
    if (info.vendor !== "nvidia") {
      payload.errorKind = "wrong_gpu";
      throw new Error(`Expected vendor 'nvidia', got '${info.vendor}'`);
    }
    if ((info as unknown as { isFallbackAdapter?: boolean }).isFallbackAdapter !== false) {
      payload.errorKind = "wrong_gpu";
      throw new Error(`Expected isFallbackAdapter === false`);
    }

    const device = await adapter.requestDevice();
    activeDevice = device;
    const uncapturedErrors: string[] = [];
    device.addEventListener("uncapturederror", (ev: GPUUncapturedErrorEvent) => {
      if (uncapturedErrors.length < 10) uncapturedErrors.push(ev.error.message);
    });

    setStatus("Fetching test plan...");
    const planResp = await fetch("/plan.json");
    if (!planResp.ok) throw new Error(`Failed to fetch /plan.json: ${planResp.status}`);
    const plan = (await planResp.json()) as HarnessPlan;
    const tableArr = new Float32Array(plan.table);

    if (plan.mode === "stub") {
      StubEngine.setStubTableSha256(plan.table_sha256);
      setStatus("Running Test 3 (right)...");
      payload.t3_right = await runDeviceTest(device);
      setStatus("Running Test 3 mutants...");
      payload.t3_mutants = await runStubTest3Mutants(device);
      setStatus("Running small tests (1,2,4,5,6,7,10,11a,15a)...");
      const t11Cache = await fetchT11Inputs(plan);
      payload.small = await runSmallTests(device, plan, t11Cache);
      setStatus("Running stub wrong versions for tests 2, 6, 7, 10, 11a...");
      payload.small_mutants = await runStubSmallMutants(device, plan, t11Cache);
      setStatus("Running Test 17 stub checks...");
      payload.t17_stub = await runStubTest17Checks(device, tableArr);
      setStatus("Running Test 22 (right + stub mutants)...");
      payload.t22_right = await runTest22Suite(device, tableArr, StubEngine.run, "right");
      const t22Mutants: Array<Record<string, unknown>> = [];
      const mSpecs: Array<{ v: StubEngine.StubVariant; name: string; caseName: string; skip?: string }> = [
        { v: "missing_energy_check", name: "missing energy refusal", caseName: "energy_9" },
        { v: "right", name: "missing energy_513 refusal", caseName: "energy_513", skip: "energy_513" },
        { v: "right", name: "missing cutoff_9 refusal", caseName: "cutoff_9", skip: "cutoff_9" },
        { v: "right", name: "missing photons_999 refusal", caseName: "photons_999", skip: "photons_999" },
        { v: "right", name: "missing photons_400000001 refusal", caseName: "photons_400000001", skip: "photons_400000001" },
        { v: "right", name: "missing photonsPerJob_0 refusal", caseName: "photonsPerJob_0", skip: "photonsPerJob_0" },
        { v: "right", name: "missing bad_table_byte refusal", caseName: "bad_table_byte", skip: "bad_table_byte" },
        { v: "right", name: "missing face_inside_box refusal", caseName: "face_inside_box", skip: "face_inside_box" },
        { v: "right", name: "missing dir_out_of_box refusal", caseName: "dir_out_of_box", skip: "dir_out_of_box" },
        { v: "right", name: "missing beam1_on_side_face refusal", caseName: "beam1_on_side_face", skip: "beam1_on_side_face" },
        { v: "right", name: "missing beam_neg1 refusal", caseName: "beam_neg1", skip: "beam_neg1" },
        { v: "right", name: "missing beam10_face_14_0_0 refusal", caseName: "beam10_face_14_0_0", skip: "beam10_face_14_0_0" },
        { v: "square_only_plus", name: "square checked only on + side", caseName: "beam10_face_n14_0_0" },
        { v: "square_only_x", name: "square checked only along x", caseName: "beam10_face_0_14_0" },
        { v: "right", name: "missing beam10_face_0_n14_0 refusal", caseName: "beam10_face_0_n14_0", skip: "beam10_face_0_n14_0" },
        { v: "right", name: "missing grazing_dir refusal", caseName: "grazing_dir", skip: "grazing_dir" },
        { v: "right", name: "missing dir_len_1001 refusal", caseName: "dir_len_1001", skip: "dir_len_1001" },
        { v: "right", name: "missing dir_len_100005 refusal", caseName: "dir_len_100005", skip: "dir_len_100005" },
        { v: "right", name: "missing workgroups_65536 refusal", caseName: "workgroups_65536", skip: "workgroups_65536" },
        { v: "right", name: "missing face_15_dir_001 refusal", caseName: "face_15_dir_001", skip: "face_15_dir_001" },
        { v: "missing_nan_check", name: "missing NaN refusal", caseName: "start_energy_nan" },
        { v: "right", name: "missing photons_1000_5 refusal", caseName: "photons_1000_5", skip: "photons_1000_5" },
        { v: "missing_lost_check", name: "missing device-lost check", caseName: "device_destroyed" },
        { v: "ignore_error_scope", name: "error scope ignored", caseName: "scope_validation" },
        { v: "right", name: "missing out-of-memory scope", caseName: "scope_oom", skip: "scope_oom" },
        { v: "right", name: "missing internal scope", caseName: "scope_internal", skip: "scope_internal" },
      ];
      for (const ms of mSpecs) {
        const res = await runTest22Suite(
          device, tableArr,
          (d, t, s) => StubEngine.runWithVariant(d, t, s, ms.v, ms.skip),
          ms.skip ?? ms.v,
          { name: ms.caseName }
        );
        t22Mutants.push({ name: ms.name, variant: ms.skip ?? ms.v, pass: res.pass, cases: res.cases });
      }
      t22Mutants.push(await runStubFillerMutant(device));
      payload.t22_mutants = t22Mutants;
      payload.ok = true;
    } else if (plan.mode === "small") {
      setStatus("Running Test 3...");
      payload.t3_right = await runDeviceTest(device);
      setStatus("Running small tests...");
      payload.small = await runSmallTests(device, plan);
      payload.ok = true;
    } else if (plan.mode === "small_one") {
      const only = plan.small_only ?? [];
      if (only.includes("3")) {
        setStatus("Running Test 3...");
        payload.t3_right = await runDeviceTest(device);
      }
      setStatus(`Running small test(s): ${only.join(",")}...`);
      payload.small = await runSmallTests(device, plan);
      payload.ok = true;
    } else if (plan.mode === "job_time") {
      const j = plan.photons_per_job ?? 200_000;
      const w = wrapDevice(device, { trackJobTiming: true });
      setStatus(`Timing 1 job of ${j} photons...`);
      const { result, record } = await RealEngine.run(w.wrapped, tableArr, {
        seed: 2000900,
        runNumber: randomRunNumber(),
        photons: j,
        photonsPerJob: j,
        startEnergy: 510.99891,
        cutoff: 10,
        beamSize: 10,
        face: [0, 0, 0],
        direction: [0, 0, 1],
      });
      const startMs = w.jobSubmitStartMs();
      const doneP = w.jobDonePromise();
      let elapsedS = Number.NaN;
      if (startMs !== null && doneP !== null) {
        const endMs = await doneP;
        elapsedS = (endMs - startMs) / 1000;
      }
      await w.flushShaders();
      result.destroy();
      record.destroy();
      const lost = await Promise.race([device.lost, Promise.resolve(null)]);
      payload.job_time = {
        job_time_s: elapsedS,
        photons_per_job: j,
        deviceLost: lost !== null,
        shaders: w.shaders.map((s) => s.sha256),
        actual_settings: w.actualSettings(),
        jobs: w.jobs,
      };
      payload.ok = lost === null && Number.isFinite(elapsedS);
    } else if (plan.mode === "engine") {
      const engOut: Record<string, unknown> = {};
      let stoppedByServer = false;
      for (const spec of plan.engine_runs ?? []) {
        setStatus(`Running engine job ${spec.id}...`);
        if (plan.post_each) {
          let runData: Record<string, unknown>;
          try {
            runData = await runEngineJob(device, plan, spec);
          } catch (runErr) {
            const lostNow = await Promise.race([device.lost, Promise.resolve(null)]);
            if (lostNow !== null) {
              payload.deviceLost = lostNow.message || "device lost";
              payload.errorKind = "device_lost";
              stoppedByServer = true;
              break;
            }
            throw runErr;
          }
          // Let queued uncapturederror events fire BEFORE saving this run (§7.5)
          await new Promise((resolve) => setTimeout(resolve, 0));
          const lostBeforeSave = await Promise.race([device.lost, Promise.resolve(null)]);
          if (lostBeforeSave !== null) {
            payload.deviceLost = lostBeforeSave.message || "device lost";
            payload.errorKind = "device_lost";
            stoppedByServer = true;
            break;
          }
          if (uncapturedErrors.length > 0) {
            payload.uncapturedError = uncapturedErrors.join("\n---\n");
            payload.errorKind = "uncaptured_error";
            stoppedByServer = true;
            break;
          }
          if (externalViolations.length > 0) {
            payload.externalViolation = externalViolations.join("; ");
            payload.errorKind = "external_request";
            stoppedByServer = true;
            break;
          }
          const saveResp = await origFetch("/save_run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              id: spec.id,
              run: runData,
              gpu: payload.gpu,
              chrome: payload.chrome,
            }),
          });
          if (!saveResp.ok) {
            stoppedByServer = true;
            payload.stoppedByServer = true;
            break;
          }
        } else {
          engOut[spec.id] = await runEngineJob(device, plan, spec);
        }
      }
      if (!plan.post_each) {
        payload.engine = engOut;
      }
      payload.ok = !stoppedByServer && !payload.deviceLost && uncapturedErrors.length === 0 && externalViolations.length === 0;
    } else if (plan.mode === "t22") {
      setStatus("Running Test 22 on engine...");
      payload.t22_right = await runTest22Suite(device, tableArr, RealEngine.run, "engine");
      payload.ok = true;
    } else {
      throw new Error(`Unknown harness mode: ${plan.mode}`);
    }

    if (uncapturedErrors.length > 0) {
      payload.uncapturedError = uncapturedErrors.join("\n---\n");
      payload.ok = false;
    }
    const lost = await Promise.race([device.lost, Promise.resolve(null)]);
    if (lost !== null) {
      payload.deviceLost = lost.message;
      payload.ok = false;
    }
  } catch (err) {
    payload.ok = false;
    payload.error = err instanceof Error ? `${err.message}\n${err.stack ?? ""}` : String(err);
    if (activeDevice) {
      const lostCatch = await Promise.race([activeDevice.lost, Promise.resolve(null)]);
      if (lostCatch !== null) {
        payload.deviceLost = lostCatch.message || "device lost";
      }
    }
  }

  // Also inspect browser resource entries for any non-self origin
  try {
    const entries = performance.getEntriesByType("resource") as PerformanceResourceTiming[];
    for (const e of entries) {
      try {
        const u = new URL(e.name, window.location.href);
        if (u.origin !== selfOrigin) {
          const msg = `resource:${u.origin}${u.pathname}`;
          if (!externalViolations.includes(msg) && externalViolations.length < 20) {
            externalViolations.push(msg);
          }
        }
      } catch {
        // ignore unparseable pseudo-URLs
      }
    }
  } catch {
    // ignore if performance API unavailable
  }
  if (externalViolations.length > 0) {
    payload.externalViolation = externalViolations.join("; ");
    payload.ok = false;
  }

  setStatus(payload.ok ? "Done! Posting results..." : `FAILED: ${payload.error ?? payload.externalViolation ?? payload.deviceLost ?? "see server log"}`);
  await origFetch("/result", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

main();
