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
