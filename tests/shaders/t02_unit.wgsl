// Small test shader for Test 2: unit(0) and unit(0xffffffff)
@group(1) @binding(0) var<storage, read> t2_in: array<u32>;
@group(1) @binding(1) var<storage, read_write> t2_out: array<f32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&t2_in)) { return; }
  t2_out[i] = unit(t2_in[i]);
}
