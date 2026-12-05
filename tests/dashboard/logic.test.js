import assert from 'node:assert/strict';
import { test } from 'node:test';

import { measuredAtText, rangeParams, statusText } from '../../app/features/dashboard/static/logic.js';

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

test('rangeParams: from, to and bucket_s of each range at a given time', () => {
  assert.deepEqual(rangeParams('24시간', 3000001), { from: 2913601, to: 3000001, bucket_s: 300 });
  assert.deepEqual(rangeParams('7일', 3000001), { from: 2395201, to: 3000001, bucket_s: 1800 });
  assert.deepEqual(rangeParams('30일', 3000001), { from: 408001, to: 3000001, bucket_s: 7200 });
});
