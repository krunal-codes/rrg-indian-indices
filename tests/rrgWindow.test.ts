import test from 'node:test';
import assert from 'node:assert/strict';
import {stepWindowEndIndex} from '../src/data/rrgWindow.ts';

test('history step starts at the displayed latest point after loading a classification',()=>{
 assert.equal(stepWindowEndIndex(999,92,6,-1),91);
 assert.equal(stepWindowEndIndex(999,99,6,-1),98);
 assert.equal(stepWindowEndIndex(91,92,6,1),92);
});
test('history stepping respects available tail and short-series boundaries',()=>{
 assert.equal(stepWindowEndIndex(6,92,6,-1),6);
 assert.equal(stepWindowEndIndex(999,3,6,-1),3);
 assert.equal(stepWindowEndIndex(0,0,6,-1),0);
});
