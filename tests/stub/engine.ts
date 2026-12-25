// Minimal stub of engine.ts (METHODOLOGY.md §7.5) used ONLY by `run.py stub`.
// Dispatches jobs with an empty compute shader. NEVER counts as an engine pass.

export interface Settings {
  seed: number;
  runNumber: number;
  photons: number;
  photonsPerJob: number;
  startEnergy: number;
  cutoff: number;
  beamSize: number;
  face: [number, number, number];
  direction: [number, number, number];
  reverseJobs?: boolean;
  workgroupSize?: number;
}

export type StubVariant =
  | "right"
  | "ignore_photons_per_job"
  | "ignore_reverse_jobs"
  | "missing_energy_check"
  | "missing_nan_check"
  | "square_only_x"
  | "square_only_plus"
  | "missing_lost_check"
  | "ignore_error_scope";

let expectedTableSha256 = "";

export function setStubTableSha256(hex: string): void {
  expectedTableSha256 = hex;
}

async function sha256Hex(bytes: ArrayBuffer | Uint8Array): Promise<string> {
  const buf = bytes instanceof Uint8Array
    ? bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer
    : bytes;
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function isFiniteNum(x: number): boolean {
  return typeof x === "number" && Number.isFinite(x);
}

function computeEntryFace(face: [number, number, number]): { axis: 0 | 1 | 2; sign: 1 | -1 } | null {
  const [fx, fy, fz] = face;
  const hits: { axis: 0 | 1 | 2; sign: 1 | -1 }[] = [];
  if (fz === 0) hits.push({ axis: 2, sign: 1 });
  else if (fz === 30) hits.push({ axis: 2, sign: -1 });
  if (fx === -15) hits.push({ axis: 0, sign: 1 });
  else if (fx === 15) hits.push({ axis: 0, sign: -1 });
  if (fy === -15) hits.push({ axis: 1, sign: 1 });
  else if (fy === 15) hits.push({ axis: 1, sign: -1 });
  if (hits.length !== 1) return null;
  if (fx < -15 || fx > 15 || fy < -15 || fy > 15 || fz < 0 || fz > 30) return null;
  return hits[0];
}

const EMPTY_SHADER = "override WG: u32 = 64u;\n@compute @workgroup_size(WG) fn main() {}\n";

export async function shaderText(): Promise<string> {
  return EMPTY_SHADER;
}

export async function runWithVariant(
  device: GPUDevice,
  table: Float32Array,
  s: Settings,
  variant: StubVariant = "right"
): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  // Check device lost first (7.5)
  if (variant !== "missing_lost_check") {
    const lost = await Promise.race([device.lost, Promise.resolve(null)]);
    if (lost !== null) {
      throw new Error("GPUDevice is already lost");
    }
  }

  // Whole-number and finite checks
  const nums = [
    s.seed, s.runNumber, s.photons, s.photonsPerJob,
    s.startEnergy, s.cutoff, s.beamSize,
    ...s.face, ...s.direction,
  ];
  if (variant !== "missing_nan_check") {
    for (const v of nums) {
      if (!isFiniteNum(v)) throw new Error(`Setting is NaN or infinite: ${v}`);
    }
  } else {
    for (const v of nums) {
      if (v === Infinity || v === -Infinity) throw new Error(`Setting is infinite: ${v}`);
    }
  }
  if (!Number.isInteger(s.photons) || !Number.isInteger(s.seed) || !Number.isInteger(s.photonsPerJob)) {
    throw new Error("photons, seed, and photonsPerJob must be whole numbers");
  }
  if (!Number.isInteger(s.runNumber) || s.seed < 0 || s.runNumber < 0) {
    throw new Error("seed and runNumber must be non-negative integers");
  }

  if (variant !== "missing_energy_check") {
    if (s.startEnergy < 10 || s.startEnergy > 512) {
      throw new Error(`startEnergy out of range [10, 512]: ${s.startEnergy}`);
    }
  }
  if (s.cutoff < 10) {
    throw new Error(`cutoff below 10: ${s.cutoff}`);
  }
  if (s.photons < 1000 || s.photons > 400_000_000) {
    throw new Error(`photons out of range [1000, 400000000]: ${s.photons}`);
  }
  const wg = s.workgroupSize ?? 64;
  if (s.photonsPerJob < 1) {
    throw new Error(`photonsPerJob below 1: ${s.photonsPerJob}`);
  }
  const maxWorkgroups = Math.ceil(s.photonsPerJob / wg);
  if (maxWorkgroups > 65535) {
    throw new Error(`workgroups per job ${maxWorkgroups} exceeds 65535`);
  }

  // Table hash check
  if (table.length !== 512) {
    throw new Error(`Expected 512 float32 table entries, got ${table.length}`);
  }
  if (expectedTableSha256) {
    const h = await sha256Hex(new Uint8Array(table.buffer, table.byteOffset, table.byteLength));
    if (h !== expectedTableSha256) {
      throw new Error(`table SHA-256 mismatch: ${h} != ${expectedTableSha256}`);
    }
  }

  // Face and direction checks
  const entry = computeEntryFace(s.face);
  if (!entry) {
    throw new Error(`face ${s.face.join(",")} is not on exactly one side of the box`);
  }
  const [dx, dy, dz] = s.direction;
  const dlen = Math.hypot(dx, dy, dz);
  if (Math.abs(dlen - 1) > 0.00001) {
    throw new Error(`direction length ${dlen} is more than 0.00001 from 1`);
  }
  const perp = s.direction[entry.axis] * entry.sign;
  if (perp < 0.01) {
    throw new Error(`direction perpendicular component ${perp} < 0.01 (outward or grazing)`);
  }

  // Beam size checks
  if (s.beamSize < 0) {
    throw new Error(`beamSize below 0: ${s.beamSize}`);
  }
  if (s.beamSize > 0 && entry.axis !== 2) {
    throw new Error("beamSize > 0 is only allowed on z faces");
  }
  if (s.beamSize > 0) {
    const half = s.beamSize / 2;
    if (variant === "square_only_x") {
      if (Math.abs(s.face[0]) + half > 15) {
        throw new Error("beam square sticks out of x face");
      }
    } else if (variant === "square_only_plus") {
      if (s.face[0] + half > 15 || s.face[1] + half > 15) {
        throw new Error("beam square sticks out of + side");
      }
    } else {
      if (Math.abs(s.face[0]) + half > 15 || Math.abs(s.face[1]) + half > 15) {
        throw new Error("beam square sticks out of face");
      }
    }
  }

  const gap = 0.1 / perp;

  const pushScopes = () => {
    if (variant === "ignore_error_scope") return;
    device.pushErrorScope("validation");
    device.pushErrorScope("out-of-memory");
    device.pushErrorScope("internal");
  };
  const popScopes = async (label: string) => {
    if (variant === "ignore_error_scope") return;
    const eInt = await device.popErrorScope();
    const eOom = await device.popErrorScope();
    const eVal = await device.popErrorScope();
    if (eVal || eOom || eInt) {
      throw new Error(`GPU error in ${label}: ${(eVal || eOom || eInt)!.message}`);
    }
  };

  pushScopes();
  const settingsBuf = device.createBuffer({
    size: 64,
    usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
  });
  const result = device.createBuffer({
    size: 2272 * 4,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const record = device.createBuffer({
    size: 16000 * 4,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const mod = device.createShaderModule({ code: EMPTY_SHADER });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module: mod, entryPoint: "main", constants: { WG: wg } },
  });
  await popScopes("setup");

  // Build jobs
  const jobSize = variant === "ignore_photons_per_job" ? s.photons : s.photonsPerJob;
  const jobs: Array<{ first: number; count: number }> = [];
  for (let pos = 0; pos < s.photons; pos += jobSize) {
    jobs.push({ first: pos, count: Math.min(jobSize, s.photons - pos) });
  }
  if (s.reverseJobs && variant !== "ignore_reverse_jobs") {
    jobs.reverse();
  }

  for (const job of jobs) {
    const ab = new ArrayBuffer(64);
    const u32 = new Uint32Array(ab);
    const f32 = new Float32Array(ab);
    u32[0] = s.seed >>> 0;
    u32[1] = s.runNumber >>> 0;
    u32[2] = job.first >>> 0;
    u32[3] = job.count >>> 0;
    f32[4] = s.startEnergy;
    f32[5] = s.cutoff;
    f32[6] = s.beamSize;
    f32[7] = gap;
    f32[8] = s.face[0];
    f32[9] = s.face[1];
    f32[10] = s.face[2];
    u32[11] = s.photons >>> 0;
    f32[12] = s.direction[0];
    f32[13] = s.direction[1];
    f32[14] = s.direction[2];
    u32[15] = 0;

    pushScopes();
    device.queue.writeBuffer(settingsBuf, 0, ab);
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipeline);
    pass.dispatchWorkgroups(Math.ceil(job.count / wg), 1, 1);
    pass.end();
    device.queue.submit([enc.finish()]);
    await popScopes("submit");
  }

  return { result, record };
}

export async function run(
  device: GPUDevice,
  table: Float32Array,
  s: Settings
): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  return runWithVariant(device, table, s, "right");
}
