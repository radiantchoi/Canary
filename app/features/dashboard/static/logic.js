// Pure functions of the dashboard page: they take values and return values,
// and touch neither the document nor the network. The page loads this file as
// a module; tests/dashboard/logic.test.js loads it with Node's test runner.

// The Status of a Device item: lost data wins over the verdict, because a
// stale device's verdict is only its last one.
export function statusText(device) {
  if (device.stale) return '데이터 끊김';
  return device.ventilation_needed ? '환기 필요' : '환기 불필요';
}

// When a reading was measured: elapsed time under a day, and the measured
// date and time in the browser's time zone from a day on. Both times are
// unix seconds.
export function measuredAtText(measuredAt, now) {
  const elapsed = now - measuredAt;
  if (elapsed < 60) return '방금';
  if (elapsed < 3600) return `${Math.floor(elapsed / 60)}분 전`;
  if (elapsed < 86400) return `${Math.floor(elapsed / 3600)}시간 전`;
  const d = new Date(measuredAt * 1000);
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${d.getMonth() + 1}월 ${d.getDate()}일 ${hh}:${mm}`;
}

// The Ranges of the graphs: how far back each reaches and the bucket it asks
// for, keyed by the label of its button.
const RANGES = {
  '24시간': { span_s: 86400, bucket_s: 300 },
  '7일': { span_s: 604800, bucket_s: 1800 },
  '30일': { span_s: 2592000, bucket_s: 7200 },
};

// The query parameters of one Range at the browser's time in unix seconds.
export function rangeParams(range, now) {
  const r = RANGES[range];
  if (!r) throw new Error(`unknown range: ${range}`);
  return { from: now - r.span_s, to: now, bucket_s: r.bucket_s };
}

// The arrays uPlot draws for [from, to): one start per epoch-aligned bucket
// that intersects the half-open range, then the three value series in time,
// CO2, temperature and humidity order, with null where a bucket has no Point,
// which breaks the line. Averages pass through as they are.
export function graphData(from, to, bucketS, points) {
  const firstStart = Math.floor(from / bucketS) * bucketS;
  const starts = [];
  for (let s = firstStart; s < to; s += bucketS) starts.push(s);
  const byStart = new Map(points.map((p) => [p.start, p]));
  const series = (field) =>
    starts.map((s) => {
      const p = byStart.get(s);
      return p ? p[field] : null;
    });
  return [starts, series('co2_ppm_avg'), series('temperature_c_avg'), series('humidity_percent_avg')];
}
