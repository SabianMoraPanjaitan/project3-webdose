export interface Settings { seed: number; runNumber: number; photons: number; photonsPerJob: number;
  startEnergy: number; cutoff: number; beamSize: number;
  face: [number, number, number]; direction: [number, number, number];
  reverseJobs?: boolean; workgroupSize?: number }     // the last two only for the same-bits test

export async function run(device: GPUDevice, table: Float32Array, s: Settings): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  throw new Error("not built yet");
}

export async function shaderText(): Promise<string> {
  throw new Error("not built yet");
}
