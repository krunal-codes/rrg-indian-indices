import test from 'node:test';
import assert from 'node:assert/strict';
import {stockSymbolsFromCsv} from '../src/data/stockListCsv.ts';
const known=[{symbol:'ITC',name:'ITC Ltd.'},{symbol:'DLF',name:'DLF Limited'},{symbol:'M&M',name:'Mahindra & Mahindra Ltd.'}];
test('CSV reads quoted cells and explicit NSE columns with deduplication',()=>{
 assert.deepEqual(stockSymbolsFromCsv('Stock,NSE Code,Market Cap\n"ITC, Limited",ITC,"3,000"\nDLF,DLF,100\nITC,ITC,100',known),['ITC','DLF']);
});
test('name-only exports resolve exact local names rather than guesses',()=>{
 assert.deepEqual(stockSymbolsFromCsv('Stock,Price\nITC,100\nDLF Limited,200',known),['ITC','DLF']);
 assert.throws(()=>stockSymbolsFromCsv('Stock\nITC\nSome unknown company',known),/No partial list/);
});
test('malformed files and ambiguous names do not yield a partial import',()=>{
 assert.throws(()=>stockSymbolsFromCsv('Stock\n"unfinished',known),/unfinished/);
 assert.throws(()=>stockSymbolsFromCsv('Stock\nDLF Limited',[...known,{symbol:'OTHER',name:'DLF Ltd'}]),/No partial list/);
});
