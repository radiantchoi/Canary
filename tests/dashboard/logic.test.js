import assert from 'node:assert/strict';
import { test } from 'node:test';

import { measuredAtText, statusText } from '../../app/features/dashboard/static/logic.js';

test('statusText: stale shows 데이터 끊김 whatever the verdict', () => {
  assert.equal(statusText({ stale: true, ventilation_needed: true }), '데이터 끊김');
  assert.equal(statusText({ stale: true, ventilation_needed: false }), '데이터 끊김');
});

test('statusText: not stale shows the verdict', () => {
  assert.equal(statusText({ stale: false, ventilation_needed: true }), '환기 필요');
  assert.equal(statusText({ stale: false, ventilation_needed: false }), '환기 불필요');
});

test('measuredAtText: elapsed time and older local date labels', () => {
  const measured = Math.floor(new Date(2026, 0, 2, 3, 4, 0).getTime() / 1000);
  const cases = [
    [0, '방금'],
    [59, '방금'],
    [60, '1분 전'],
    [3599, '59분 전'],
    [3600, '1시간 전'],
    [86399, '23시간 전'],
    [86400, '1월 2일 03:04'],
  ];
  for (const [elapsed, expected] of cases) {
    assert.equal(measuredAtText(measured, measured + elapsed), expected);
  }
});
