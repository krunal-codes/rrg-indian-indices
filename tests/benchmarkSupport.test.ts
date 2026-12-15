import test from 'node:test';
import assert from 'node:assert/strict';
import {supportedBenchmarkIds} from '../src/data/benchmarkSupport.ts';
const series={weekly:[],monthly:[]};
test('NSE baskets expose only their actual TRI calculation even with other benchmarks loaded',()=>{
 const selected=[{seriesByBenchmark:{NIFTY_50_TRI:series}},{seriesByBenchmark:{NIFTY_50_TRI:series,NIFTY_50:series}}];
 assert.deepEqual(supportedBenchmarkIds(selected,['NIFTY_50','NIFTY_50_TRI','NIFTY_500']),['NIFTY_50_TRI']);
});
test('stock drills keep supported alternatives while excluding an uncomputed market benchmark',()=>{
 const selected=[{seriesByBenchmark:{NIFTY_50_TRI:series,NIFTY_50:series,NIFTY_500:series}}];
 assert.deepEqual(supportedBenchmarkIds(selected,['NIFTY_TOTAL_MARKET','NIFTY_50','NIFTY_500','NIFTY_50_TRI']),['NIFTY_50','NIFTY_500','NIFTY_50_TRI']);
});
test('a mixed selection with no common calculation advertises none instead of relabelling coordinates',()=>{
 assert.deepEqual(supportedBenchmarkIds([{seriesByBenchmark:{TRI:series}},{seriesByBenchmark:{PR:series}}],['TRI','PR']),[]);
});
