import test from 'node:test';
import assert from 'node:assert/strict';
import {replaceCheckedType,toggleCheckedView} from '../src/data/rrgSelection.ts';
const catalog=[{id:'SECTOR',assetType:'Index' as const},{id:'NEW_SECTOR',assetType:'Index' as const},{id:'STOCK',assetType:'Stock' as const},{id:'ETF',assetType:'ETF' as const}];
test('loading a stock drill preserves the selected sector and ETF checks',()=>{
 const next=replaceCheckedType(new Set(['SECTOR','STOCK','ETF']),catalog,'Stock',['NEW_STOCK']);
 assert.deepEqual([...next],['SECTOR','ETF','NEW_STOCK']);
});
test('changing the NSE hierarchy does not empty a retained stock selection',()=>{
 const next=replaceCheckedType(new Set(['SECTOR','STOCK','ETF']),catalog,'Index',['NEW_SECTOR']);
 assert.deepEqual([...next],['STOCK','ETF','NEW_SECTOR']);
});
test('select all/deselect all affects only visible rows, preserving other tabs and hidden rows',()=>{
 const before=new Set(['SECTOR','STOCK','ETF']);
 assert.deepEqual([...toggleCheckedView(before,['SECTOR'],false)],['STOCK','ETF']);
 assert.deepEqual([...toggleCheckedView(before,['NEW_SECTOR'],true)],['SECTOR','STOCK','ETF','NEW_SECTOR']);
});
