// Small test shader for Test 6: in_job() and photon_number()
@group(1) @binding(0) var<storage, read_write> t6_counts: array<atomic<u32>>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let id = gid.x;
  if (!in_job(id)) { return; }
  let p = photon_number(id);
  if (p < arrayLength(&t6_counts)) {
    atomicAdd(&t6_counts[p], 1u);
  }
}
