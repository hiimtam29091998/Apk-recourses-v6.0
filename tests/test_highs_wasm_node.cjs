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
    ['hunter-cycle4',{start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:4,initial_silver:150000,initial_quartz:100000,gold_used_month:24,damage_g:6.12},30000,0],
    ['hunter-skipped',{start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:5,initial_silver:150000,initial_quartz:100000,gold_used_month:24,damage_g:6.12,hunter_missed_dates:['2026-11-19']},25000,0],
  ]){
    const p=optimizer.optimize(config,(lp,opts)=>highs.solve(lp,opts));
    assert.equal(p.totals.hunter_silver_income,award,name);
    assert.equal(p.totals.hunter_extra_spent,fee,name);
    assert.equal(p.totals.core_complete,1,name);
    assert(p.daily.every(d=>d.silver_balance>=d.hunter_silver_income && d.quartz_balance>=0 && d.gold_balance>=0));
    assert.equal(p.totals.silver_end,p.totals.initial_silver+p.totals.silver_exchanged+award-p.totals.silver_event_spent);
    console.log('Actual HiGHS WASM PASS',name,p.stages);
  }
  const base={start_date:'2027-01-04',end_date:'2027-01-31',start_event:'Chợ lấp lánh',initial_quartz:300000,initial_silver:100000,initial_gold:1000,damage_g:6.12,ticket_reserve:25000,gold_used_month:24};
  const rich=optimizer.optimize(base,(lp,opts)=>highs.solve(lp,opts));
  assert.deepEqual([rich.totals.tickets_preparation,rich.totals.tickets_regular,rich.totals.tickets_premium],[20,4,2]);
  assert.equal(rich.totals.core_complete,3);
  assert.equal(rich.totals.gold_spent,0);
  assert.equal(rich.totals.quartz_event_spent,0);
  assert.equal(rich.events.find(e=>e.event==='Chợ lấp lánh').market_coins,1540);
  const low=optimizer.optimize({...base,end_date:'2027-01-04',start_event:'Chuẩn bị toàn diện',initial_quartz:50000,damage_g:0,ticket_reserve:0},(lp,opts)=>highs.solve(lp,opts));
  assert.deepEqual([low.totals.tickets_preparation,low.totals.tickets_regular,low.totals.tickets_premium],[12,0,0]);
  console.log('Actual HiGHS WASM PASS market 7, CP20/full and gate');
})().catch(e=>{console.error(e.stack||e);process.exit(1)});
