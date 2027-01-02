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
  | "wrong_workgroups"
  | "wrong_workgroups_y"
  | "wrong_job_photons"
  | "wrong_later_job_settings"
  | "partial_uniform_write"
  | "offset_uniform_write"
  | "copy_into_uniform"
  | "copy_texture_into_uniform"
  | "clear_uniform"
  | "second_uniform_buffer"
  | "mapped_uniform_buffer"
  | "indirect_dispatch"
  | "submit_empty"
  | "missing_energy_check"
  | "missing_nan_check"
  | "square_only_x"
  | "square_only_plus"
  | "missing_lost_check"
  | "ignore_error_scope"
  | "ignore_scope_after_submit"
  | "resolve_empty_object";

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

const EMPTY_SHADER =
  "override WG: u32 = 64u;\n"
  + "@group(0) @binding(0) var<uniform> settings: array<vec4<u32>, 4>;\n"
  + "@compute @workgroup_size(WG) fn main() { let _s = settings[0].x; }\n";

export async function shaderText(): Promise<string> {
  return EMPTY_SHADER;
}

export async function runWithVariant(
  device: GPUDevice,
  table: Float32Array,
  s: Settings,
  variant: StubVariant = "right",
  skipRefusal?: string
): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  // Point 23 mutant: resolves without throwing and without returning buffers
  if (variant === "resolve_empty_object") {
    return {} as { result: GPUBuffer; record: GPUBuffer };
  }

  // Check device lost first (7.5)
  const devLost = await Promise.race([device.lost, Promise.resolve(null)]);
  if (devLost !== null) {
    if (variant !== "missing_lost_check" && skipRefusal !== "device_destroyed") {
      throw new Error("GPUDevice is already lost");
    }
    // Mutant skipping device-lost check: return buffers without throwing on the destroyed device
    const result = device.createBuffer({ size: 2272 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const record = device.createBuffer({ size: 16000 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    return { result, record };
  }

  // Whole-number and finite checks
  const nums: Array<{ name: string; v: number }> = [
    { name: "seed", v: s.seed },
    { name: "runNumber", v: s.runNumber },
    { name: "photons", v: s.photons },
    { name: "photonsPerJob", v: s.photonsPerJob },
    { name: "startEnergy", v: s.startEnergy },
    { name: "cutoff", v: s.cutoff },
    { name: "beamSize", v: s.beamSize },
    { name: "face0", v: s.face[0] },
    { name: "face1", v: s.face[1] },
    { name: "face2", v: s.face[2] },
    { name: "dir0", v: s.direction[0] },
    { name: "dir1", v: s.direction[1] },
    { name: "dir2", v: s.direction[2] },
  ];
  for (const item of nums) {
    const v = item.v;
    if (variant === "missing_nan_check" && Number.isNaN(v)) continue;
    if (skipRefusal === "start_energy_nan" && item.name === "startEnergy" && Number.isNaN(v)) continue;
    if (skipRefusal === "cutoff_nan" && item.name === "cutoff" && Number.isNaN(v)) continue;
    if (skipRefusal === "cutoff_inf" && item.name === "cutoff" && !Number.isFinite(v) && !Number.isNaN(v)) continue;
    if (skipRefusal === "beam_size_nan" && item.name === "beamSize" && Number.isNaN(v)) continue;
    if (skipRefusal === "dir_nan" && item.name === "dir0" && Number.isNaN(v)) continue;
    if (!isFiniteNum(v)) throw new Error(`Setting ${item.name} is NaN or infinite: ${v}`);
  }
  if (skipRefusal !== "photons_1000_5" && !Number.isInteger(s.photons)) {
    throw new Error("photons must be a whole number");
  }
  if (skipRefusal !== "seed_1_5" && !Number.isInteger(s.seed)) {
    throw new Error("seed must be a whole number");
  }
  if (skipRefusal !== "photons_per_job_1000_5" && !Number.isInteger(s.photonsPerJob)) {
    throw new Error("photonsPerJob must be a whole number");
  }
  if (!Number.isInteger(s.runNumber) || s.seed < 0 || s.runNumber < 0) {
    throw new Error("seed and runNumber must be non-negative integers");
  }

  if (variant !== "missing_energy_check") {
    if (skipRefusal !== "energy_9" && s.startEnergy < 10) {
      throw new Error(`startEnergy out of range [10, 512]: ${s.startEnergy}`);
    }
    if (skipRefusal !== "energy_513" && s.startEnergy > 512) {
      throw new Error(`startEnergy out of range [10, 512]: ${s.startEnergy}`);
    }
  }
  if (skipRefusal !== "cutoff_9" && s.cutoff < 10) {
    throw new Error(`cutoff below 10: ${s.cutoff}`);
  }
  if (skipRefusal !== "photons_999" && s.photons < 1000) {
    throw new Error(`photons out of range [1000, 400000000]: ${s.photons}`);
  }
  if (skipRefusal !== "photons_400000001" && s.photons > 400_000_000) {
    throw new Error(`photons out of range [1000, 400000000]: ${s.photons}`);
  }
  const wg = s.workgroupSize ?? 64;
  if (skipRefusal !== "photonsPerJob_0" && s.photonsPerJob < 1) {
    throw new Error(`photonsPerJob below 1: ${s.photonsPerJob}`);
  }
  const maxWorkgroups = Math.ceil(Math.max(1, s.photonsPerJob) / wg);
  if (skipRefusal !== "workgroups_65536" && maxWorkgroups > 65535) {
    throw new Error(`workgroups per job ${maxWorkgroups} exceeds 65535`);
  }

  // Table hash check
  if (table.length !== 512) {
    throw new Error(`Expected 512 float32 table entries, got ${table.length}`);
  }
  if (expectedTableSha256 && skipRefusal !== "bad_table_byte") {
    const h = await sha256Hex(new Uint8Array(table.buffer, table.byteOffset, table.byteLength));
    if (h !== expectedTableSha256) {
      throw new Error(`table SHA-256 mismatch: ${h} != ${expectedTableSha256}`);
    }
  }

  // Face and direction checks
  let entry = computeEntryFace(s.face);
  if (!entry) {
    const [fx, fy, fz] = s.face;
    const isInsideBox = fx > -15 && fx < 15 && fy > -15 && fy < 15 && fz > 0 && fz < 30;
    const isEdge15_0_0 = fx === 15 && fy === 0 && fz === 0;
    const isFace15_0_40 = fx === 15 && fy === 0 && fz === 40;
    if ((skipRefusal === "face_inside_box" && isInsideBox) || (skipRefusal === "face_15_dir_001" && isEdge15_0_0)) {
      entry = { axis: 2, sign: 1 };
    } else if (skipRefusal === "face_15_0_40" && isFace15_0_40) {
      entry = { axis: 0, sign: -1 };
    } else {
      throw new Error(`face ${s.face.join(",")} is not on exactly one side of the box`);
    }
  }
  const [dx, dy, dz] = s.direction;
  const dlen = Math.hypot(dx, dy, dz);
  if (skipRefusal === "dir_len_1001" && Math.abs(dlen - 1.001) < 1e-4) {
    // Only skip the 1.001 refusal; keep 1.00005 refused
  } else {
    const dlenTol = skipRefusal === "dir_len_100005" ? 0.0001 : 0.00001;
    if (Math.abs(dlen - 1) > dlenTol) {
      throw new Error(`direction length ${dlen} is more than ${dlenTol} from 1`);
    }
  }
  const perp = s.direction[entry.axis] * entry.sign;
  if (skipRefusal === "dir_out_of_box") {
    if (perp >= 0 && perp < 0.01) throw new Error(`direction perp ${perp} < 0.01`);
  } else if (skipRefusal === "grazing_dir") {
    if (perp < 0.005) throw new Error(`direction perp ${perp} < 0.005`);
  } else if (perp < 0.01) {
    throw new Error(`direction perpendicular component ${perp} < 0.01 (outward or grazing)`);
  }

  // Beam size checks
  if (skipRefusal !== "beam_neg1" && s.beamSize < 0) {
    throw new Error(`beamSize below 0: ${s.beamSize}`);
  }
  if (skipRefusal !== "beam1_on_side_face" && s.beamSize > 0 && entry.axis !== 2) {
    throw new Error("beamSize > 0 is only allowed on z faces");
  }
  if (s.beamSize > 0 && entry.axis === 2) {
    const half = s.beamSize / 2;
    if (variant === "square_only_x") {
      if (Math.abs(s.face[0]) + half > 15) {
        throw new Error("beam square sticks out of x face");
      }
    } else if (variant === "square_only_plus" || skipRefusal === "beam10_face_n14_0_0") {
      if (skipRefusal === "beam10_face_n14_0_0") {
        if (s.face[0] + half > 15 || Math.abs(s.face[1]) + half > 15) {
          throw new Error("beam square sticks out of face");
        }
      } else if (s.face[0] + half > 15 || s.face[1] + half > 15) {
        throw new Error("beam square sticks out of + side");
      }
    } else if (skipRefusal === "beam10_face_0_14_0") {
      if (Math.abs(s.face[0]) + half > 15 || s.face[1] - half < -15) {
        throw new Error("beam square sticks out of face");
      }
    } else if (skipRefusal === "beam10_face_14_0_0") {
      if (s.face[0] - half < -15 || Math.abs(s.face[1]) + half > 15) {
        throw new Error("beam square sticks out");
      }
    } else if (skipRefusal === "beam10_face_0_n14_0") {
      if (Math.abs(s.face[0]) + half > 15 || s.face[1] + half > 15) {
        throw new Error("beam square sticks out");
      }
    } else {
      if (Math.abs(s.face[0]) + half > 15 || Math.abs(s.face[1]) + half > 15) {
        throw new Error("beam square sticks out of face");
      }
    }
  }

  const gap = perp !== 0 ? 0.1 / perp : 0.1;

  const scopes: GPUErrorFilter[] = [];
  if (variant !== "ignore_error_scope") {
    if (skipRefusal !== "scope_validation") scopes.push("validation");
    if (skipRefusal !== "scope_oom") scopes.push("out-of-memory");
    if (skipRefusal !== "scope_internal") scopes.push("internal");
  }
  const pushScopes = () => {
    for (const sc of scopes) device.pushErrorScope(sc);
  };
  const popScopes = async (label: string) => {
    for (let i = scopes.length - 1; i >= 0; i--) {
      const kind = scopes[i];
      const e = await device.popErrorScope();
      if (e) {
        if (label === "setup") {
          if (skipRefusal === "scope_validation_setup" && kind === "validation") continue;
          if (skipRefusal === "scope_oom_setup" && kind === "out-of-memory") continue;
          if (skipRefusal === "scope_internal_setup" && kind === "internal") continue;
        }
        if (label === "submit") {
          if (variant === "ignore_scope_after_submit") continue;
          if (skipRefusal === "scope_validation_after_submit" && kind === "validation") continue;
          if (skipRefusal === "scope_oom_after_submit" && kind === "out-of-memory") continue;
          if (skipRefusal === "scope_internal_after_submit" && kind === "internal") continue;
        }
        throw new Error(`GPU error in ${label}: ${e.message}`);
      }
    }
  };

  pushScopes();
  const useMappedUniform = variant === "mapped_uniform_buffer";
  const useOffsetUniform = variant === "offset_uniform_write";
  const settingsBuf = device.createBuffer({
    size: useOffsetUniform ? 80 : 64,
    usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
    mappedAtCreation: useMappedUniform,
  });
  if (useMappedUniform) {
    settingsBuf.unmap();
  }
  const secondSettingsBuf = variant === "second_uniform_buffer"
    ? device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST })
    : null;
  const stageCopyBuf = variant === "copy_into_uniform"
    ? device.createBuffer({ size: 64, usage: GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST })
    : null;
  const stageTex = variant === "copy_texture_into_uniform"
    ? device.createTexture({
      size: [1, 1, 1],
      format: "rgba8unorm",
      usage: GPUTextureUsage.COPY_SRC | GPUTextureUsage.COPY_DST,
    })
    : null;
  const indirectBuf = variant === "indirect_dispatch"
    ? device.createBuffer({ size: 12, usage: GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST })
    : null;
  const result = device.createBuffer({
    size: 2272 * 4,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const record = device.createBuffer({
    size: 16000 * 4,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const mod = device.createShaderModule({ code: EMPTY_SHADER });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module: mod, entryPoint: "main", constants: { WG: wg } },
  });
  const bg0 = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [{ binding: 0, resource: { buffer: secondSettingsBuf ?? settingsBuf, offset: 0, size: 64 } }],
  });
  await popScopes("setup");

  // Build jobs (avoid launching huge stub loops when testing specific skipRefusal cases)
  const isStubSkipLoop =
    (skipRefusal === "photonsPerJob_0" && s.photonsPerJob < 1)
    || (skipRefusal === "photons_400000001" && s.photons > 400_000_000)
    || (skipRefusal === "workgroups_65536" && maxWorkgroups > 65535)
    || (skipRefusal === "photons_999" && s.photons < 1000)
    || (skipRefusal === "photons_1000_5" && !Number.isInteger(s.photons))
    || Boolean(skipRefusal)
    || variant === "missing_energy_check"
    || variant === "missing_nan_check"
    || variant === "square_only_x"
    || variant === "square_only_plus"
    || variant === "ignore_error_scope"
    || variant === "ignore_scope_after_submit";
  const safePhotons = isStubSkipLoop ? 1 : Math.max(1, Math.floor(s.photons));
  const safeJobSize = isStubSkipLoop ? 1 : Math.max(1, variant === "ignore_photons_per_job" ? safePhotons : s.photonsPerJob);
  const jobs: Array<{ first: number; count: number }> = [];
  for (let pos = 0; pos < safePhotons; pos += safeJobSize) {
    jobs.push({ first: pos, count: Math.min(safeJobSize, safePhotons - pos) });
  }
  if (s.reverseJobs && variant !== "ignore_reverse_jobs") {
    jobs.reverse();
  }

  for (let jobIdx = 0; jobIdx < jobs.length; jobIdx++) {
    const job = jobs[jobIdx];
    const ab = new ArrayBuffer(64);
    const u32 = new Uint32Array(ab);
    const f32 = new Float32Array(ab);
    u32[0] = s.seed >>> 0;
    u32[1] = s.runNumber >>> 0;
    u32[2] = job.first >>> 0;
    const reportedJobPhotons = variant === "wrong_job_photons" ? Math.max(1, job.count - 1) : job.count;
    u32[3] = reportedJobPhotons >>> 0;
    f32[4] = s.startEnergy;
    f32[5] = s.cutoff;
    f32[6] = (variant === "wrong_later_job_settings" && jobIdx === 1) ? (s.beamSize + 2) : s.beamSize;
    f32[7] = gap;
    f32[8] = s.face[0];
    f32[9] = s.face[1];
    f32[10] = s.face[2];
    u32[11] = safePhotons >>> 0;
    f32[12] = s.direction[0];
    f32[13] = s.direction[1];
    f32[14] = s.direction[2];
    u32[15] = 0;

    pushScopes();
    if (variant === "offset_uniform_write") {
      device.queue.writeBuffer(settingsBuf, 16, ab);
    } else if (variant === "copy_into_uniform" && stageCopyBuf) {
      device.queue.writeBuffer(stageCopyBuf, 0, ab);
    } else {
      device.queue.writeBuffer(secondSettingsBuf ?? settingsBuf, 0, ab);
    }
    if (variant === "partial_uniform_write" && jobIdx === jobs.length - 1) {
      const patch = new Float32Array([8.0]);
      device.queue.writeBuffer(settingsBuf, 24, patch);
    }
    const enc = device.createCommandEncoder();
    if (variant === "copy_into_uniform" && stageCopyBuf) {
      enc.copyBufferToBuffer(stageCopyBuf, 0, settingsBuf, 0, 64);
    }
    if (variant === "copy_texture_into_uniform" && stageTex && jobIdx === jobs.length - 1) {
      device.queue.writeTexture({ texture: stageTex }, new Float32Array([8.0]), { bytesPerRow: 4 }, [1, 1, 1]);
      enc.copyTextureToBuffer({ texture: stageTex }, { buffer: settingsBuf, offset: 24 }, [1, 1, 1]);
    }
    if (variant === "clear_uniform" && jobIdx === jobs.length - 1) {
      enc.clearBuffer(settingsBuf, 0, 64);
    }
    const baseWgs = skipRefusal === "workgroups_65536" ? 1 : Math.ceil(job.count / wg);
    const wgs = variant === "wrong_workgroups" ? Math.max(1, baseWgs - 1) : baseWgs;
    const wgy = (variant === "wrong_workgroups_y" && jobIdx === 1) ? 2 : 1;
    if (variant === "indirect_dispatch" && indirectBuf) {
      device.queue.writeBuffer(indirectBuf, 0, new Uint32Array([wgs, 1, 1]));
    }
    const pass = enc.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bg0);
    if (variant === "indirect_dispatch" && indirectBuf) {
      pass.dispatchWorkgroupsIndirect(indirectBuf, 0);
    } else {
      pass.dispatchWorkgroups(wgs, wgy, 1);
    }
    pass.end();
    if (variant === "submit_empty") {
      enc.finish();
      device.queue.submit([]);
    } else {
      device.queue.submit([enc.finish()]);
    }
    await popScopes("submit");
  }

  settingsBuf.destroy();
  secondSettingsBuf?.destroy();
  stageCopyBuf?.destroy();
  stageTex?.destroy();
  indirectBuf?.destroy();
  return { result, record };
}

export async function run(
  device: GPUDevice,
  table: Float32Array,
  s: Settings
): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  return runWithVariant(device, table, s, "right");
}
