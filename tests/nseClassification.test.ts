import test from 'node:test';
import assert from 'node:assert/strict';
import {nseGroupDrillId,selectNseChartGroups} from '../src/data/nseClassification.ts';
test('official basket drilldown carries stable classification codes and levels',()=>{
 assert.equal(nseGroupDrillId('SUB_NSE_IN080101001'),'nse-basic:IN080101001');
 assert.equal(nseGroupDrillId('IND_NSE_IN080101'),'nse-industry:IN080101');
 assert.equal(nseGroupDrillId('SEC_NSE_IN0801'),'nse-sector:IN0801');
 assert.equal(nseGroupDrillId('NIFTY_IT'),null);
});
test('NSE chart fallback finds confirmed monthly groups beyond unavailable entries',()=>{
 const point={date:'30th Nov 2026',rsRatio:95,rsMomentum:97,price:100};
 const groups=Array.from({length:25},(_,i)=>({id:`EMPTY-${i}`,series:{weekly:[point],monthly:[]}}));
 groups.push({id:'READY',series:{weekly:[point],monthly:[point]}});
 const result=selectNseChartGroups(groups,'monthly');
 assert.deepEqual(result.ready,['READY']);assert.deepEqual(result.plotted,['READY']);
});
test('NSE chart selection withholds partial-only groups and caps confirmed Leading/Improving choices',()=>{
 const point={date:'30th Nov 2026',rsRatio:95,rsMomentum:102,price:100};
 const groups=Array.from({length:25},(_,i)=>({id:`READY-${i}`,series:{weekly:[point],monthly:[point]}}));
 groups.unshift({id:'PARTIAL',series:{weekly:[],monthly:[{...point,isPartial:true}]}} as typeof groups[number]);
 const result=selectNseChartGroups(groups,'monthly');
 assert.equal(result.ready.length,25);assert.equal(result.plotted.length,20);assert.ok(!result.plotted.includes('PARTIAL'));
});
