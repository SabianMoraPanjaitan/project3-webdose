// Small test shader for Test 1: Philox (3 official + 4096 random inputs)
struct PhiloxIn {
  c: vec4<u32>,
  k: vec2<u32>,
  pad: vec2<u32>,
};
@group(1) @binding(0) var<storage, read> t1_in: array<PhiloxIn>;
@group(1) @binding(1) var<storage, read_write> t1_out: array<vec4<u32>>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&t1_in)) { return; }
  t1_out[i] = philox(t1_in[i].c, t1_in[i].k);
}
