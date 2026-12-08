// Run AFTER workflow has packaged highs.js/highs.wasm for offline Android use.
const assert=require('node:assert/strict');
const path=require('node:path');
const loadHighs=require('../app/src/main/assets/highs.js');
const optimizer=require('../app/src/main/assets/optimizer.js');
(async()=>{
  const highs=await loadHighs({locateFile:file=>path.join(__dirname,'../app/src/main/assets',file)});
  assert.equal(typeof highs.solve,'function');
  for(const [name,config,award,fee] of [
    ['hunter-normal',{start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:1,initial_silver:150000,initial_quartz:100000,gold_used_month:24,damage_g:6.12},30000,0],
    ['hunter-cycle4',{start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:4,initial_silver:150000,initial_quartz:100000,gold_used_month:24,damage_g:6.12},30000,40000],
    ['hunter-skipped',{start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:5,initial_silver:150000,initial_quartz:100000,gold_used_month:24,damage_g:6.12,hunter_missed_dates:['2026-11-19']},25000,40000],
  ]){
    const p=optimizer.optimize(config,(lp,opts)=>highs.solve(lp,opts));
    assert.equal(p.totals.hunter_silver_income,award,name);
    assert.equal(p.totals.hunter_extra_spent,fee,name);
    assert.equal(p.totals.core_complete,1,name);
    assert(p.daily.every(d=>d.silver_balance>=d.hunter_silver_income && d.quartz_balance>=0 && d.gold_balance>=0));
    assert.equal(p.totals.silver_end,p.totals.initial_silver+p.totals.silver_exchanged+award-p.totals.silver_event_spent);
    console.log('Actual HiGHS WASM PASS',name,p.stages);
  }
})().catch(e=>{console.error(e.stack||e);process.exit(1)});
