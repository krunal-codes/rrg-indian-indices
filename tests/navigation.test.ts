import test from 'node:test';
import assert from 'node:assert/strict';
import {modules,moduleFromSearch,moduleUrl} from '../src/data/navigation.ts';
test('every workspace survives deep links and unsupported values use India',()=>{
 for(const module of modules)assert.equal(moduleFromSearch(`?module=${module.id}`),module.id);
 for(const search of ['', '?module=unknown','?module=https://example.com'])assert.equal(moduleFromSearch(search),'india');
});
test('module navigation preserves unrelated query parameters and hash',()=>{
 assert.equal(moduleUrl('http://localhost:5188/?module=india&test=1#chart','world'),'/?module=world&test=1#chart');
});
