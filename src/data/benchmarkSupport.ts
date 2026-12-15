import type {RrgInstrument} from '../types/rrg';

/** Never advertise a benchmark for which a selected item has no computed coordinates. */
export function supportedBenchmarkIds(instruments:Pick<RrgInstrument,'seriesByBenchmark'>[],candidates:string[]){
  return candidates.filter(id=>instruments.every(instrument=>!instrument.seriesByBenchmark||Object.hasOwn(instrument.seriesByBenchmark,id)));
}
