// Small test shader for Test 15a: check(), in_range(), and all 9 error words.
// Inputs come as u32 bit patterns so NaN and Inf pass unchanged.
// Exact boundary values are also tested directly from the shader's own constants.
@group(1) @binding(0) var<storage, read> t15_bits: array<u32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&t15_bits)) { return; }
  let x = bitcast<f32>(t15_bits[i]);
  _ = check(in_range(x, 10.0, 512.0), W_ERRORS + 0u);
  _ = check(in_range(x, 0.09, 6.0), W_ERRORS + 1u);
  _ = check(in_range(x, 0.0, 1000.0), W_ERRORS + 2u);
  let xi = i32(t15_bits[i]);
  _ = check(xi >= 0 && xi <= 29, W_ERRORS + 3u);
  _ = check(t15_bits[i] != 0u, W_ERRORS + 4u);
  _ = check(in_range(x, 1.0, 512.0), W_ERRORS + 5u);
  _ = check(in_range(x, 0.99, 1.01), W_ERRORS + 6u);
  _ = check(in_range(x, 0.9999, 1.0001), W_ERRORS + 7u);
  if (t15_bits[i] == 0u) {
    _ = check(false, W_ERRORS + 8u);
  }
  // Exact shader-literal boundary checks (must add 0 errors)
  if (i == 0u) {
    _ = check(in_range(10.0, 10.0, 512.0), W_ERRORS + 0u);
    _ = check(in_range(512.0, 10.0, 512.0), W_ERRORS + 0u);
    _ = check(in_range(0.09, 0.09, 6.0), W_ERRORS + 1u);
    _ = check(in_range(6.0, 0.09, 6.0), W_ERRORS + 1u);
    _ = check(in_range(0.0, 0.0, 1000.0), W_ERRORS + 2u);
    _ = check(in_range(1000.0, 0.0, 1000.0), W_ERRORS + 2u);
    _ = check(0 >= 0 && 0 <= 29 && 29 >= 0 && 29 <= 29, W_ERRORS + 3u);
    _ = check(true, W_ERRORS + 4u);
    _ = check(in_range(1.0, 1.0, 512.0), W_ERRORS + 5u);
    _ = check(in_range(512.0, 1.0, 512.0), W_ERRORS + 5u);
    _ = check(in_range(0.99, 0.99, 1.01), W_ERRORS + 6u);
    _ = check(in_range(1.01, 0.99, 1.01), W_ERRORS + 6u);
    _ = check(in_range(0.9999, 0.9999, 1.0001), W_ERRORS + 7u);
    _ = check(in_range(1.0001, 0.9999, 1.0001), W_ERRORS + 7u);
  }
}
