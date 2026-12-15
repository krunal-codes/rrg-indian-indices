import test from 'node:test';
import assert from 'node:assert/strict';
import {LatestRequest} from '../src/data/latestRequest.ts';
test('late sector responses cannot replace the newest group or stock selection',()=>{
 const requests=new LatestRequest(),first=requests.begin(),second=requests.begin();
 assert.equal(first.signal.aborted,true);assert.equal(first.isCurrent(),false);assert.equal(second.isCurrent(),true);
 const stock=requests.begin();assert.equal(second.isCurrent(),false);assert.equal(stock.isCurrent(),true);
});
test('leaving India cancels pending work and late error banners',()=>{
 const requests=new LatestRequest(),request=requests.begin();requests.cancel();
 assert.equal(request.isCurrent(),false);assert.equal(request.signal.aborted,true);
 const next=requests.begin();assert.equal(next.isCurrent(),true);
});
