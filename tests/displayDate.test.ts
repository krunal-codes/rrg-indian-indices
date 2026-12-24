import test from 'node:test';
import assert from 'node:assert/strict';
import { formatDisplayDate, formatDatesInText, formatDateInTimeZone } from '../src/data/displayDate.ts';

test('complete dates display in DD-MM-YYYY without shifting the source day', () => {
  assert.equal(formatDisplayDate('2026-01-02'), '02-01-2026');
  assert.equal(formatDisplayDate('2026-12-24T23:59:00-05:00'), '24-12-2026');
  assert.equal(formatDisplayDate(Date.UTC(2026, 3, 5)), '05-04-2026');
  assert.equal(formatDisplayDate('21st Dec 2026'), '21-12-2026');
  assert.equal(formatDisplayDate('Dec 2026'), 'Dec 2026');
  assert.equal(formatDisplayDate(null), '—');
});

test('evidence text formats full dates while preserving reporting periods', () => {
  assert.equal(
    formatDatesInText('Observed 2026-12-24, report dated 18-Dec-2026, quarter Sep 2026'),
    'Observed 24-12-2026, report dated 18-12-2026, quarter Sep 2026',
  );
});

test('operational timestamps display the local calendar date', () => {
  assert.equal(formatDateInTimeZone('2026-12-24T19:00:00Z', 'Asia/Kolkata'), '25-12-2026');
});
