export interface ConnectedChartWindow {
  startDate: string;
  endDate: string;
}

/** Sorted ISO-date observations: never substitute a future observation for a gap. */
export function findPointOnOrBefore<T>(points: readonly T[], date: string, dateOf: (point: T) => string): number {
  let low = 0;
  let high = points.length - 1;
  let result = -1;
  while (low <= high) {
    const middle = Math.floor((low + high) / 2);
    if (dateOf(points[middle]) <= date) {
      result = middle;
      low = middle + 1;
    } else {
      high = middle - 1;
    }
  }
  return result;
}
