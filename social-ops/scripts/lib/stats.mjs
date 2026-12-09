// Small robust-statistics helpers for outliers.mjs.

export function median(values) {
  if (!values.length) return NaN;
  const s = [...values].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

export function mad(values) {
  const m = median(values);
  return median(values.map((v) => Math.abs(v - m)));
}

/**
 * Robust z of `x` against `values`: (x - median) / (1.4826 * MAD).
 * When MAD is 0 the baseline has no spread and the score is undefined, so this
 * returns null instead of dividing by zero.
 */
export function robustZ(x, values) {
  const scale = 1.4826 * mad(values);
  if (!(scale > 0)) return null;
  return (x - median(values)) / scale;
}
