'use strict';
const assert=require('node:assert/strict');
const child=require('node:child_process');
const path=require('node:path');
const opt=require('../app/src/main/assets/optimizer.js');
const adapter=path.join(__dirname,'solve_lp_scipy.py');
const pyDir=path.resolve(__dirname,'../reference');
function solve(lp){const r=child.spawnSync('python',[adapter],{input:lp,encoding:'utf8',timeout:60000,maxBuffer:30*1024*1024});if(r.status)throw Error(`LP oracle: ${r.stderr}`);return JSON.parse(r.stdout);}
const base={start_date:'2026-11-16',end_date:'2026-11-22',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:1,initial_quartz:100000,initial_silver:150000,gold_used_month:24,damage_g:6.12};
for(const [label,change] of Object.entries({
 normal:{},fee4:{hunter_cycle_start:4},fee5:{hunter_cycle_start:5},
 empty:{hunter_cycle_start:1,initial_quartz:0,initial_silver:0,silver_used_month:250000},
 missed:{hunter_cycle_start:4,hunter_missed_dates:['2026-11-17'],initial_quartz:0,silver_used_month:250000},
 previously_paid:{start_date:'2026-11-19',ongoing_core_bought:2,ongoing_hunter_extra_paid:true,hunter_cycle_start:4,initial_quartz:0,silver_used_month:250000},
})){
 const cfg={...base,...change},a=opt.optimize(cfg,solve);
 const proc=child.spawnSync('python',['-c',`import sys,json;sys.path.insert(0,${JSON.stringify(pyDir)});from optimizer_dynamic import optimize;r=optimize(json.loads(sys.stdin.read()));print(json.dumps({'stages':r['stages'],'totals':r['totals'],'daily':r['daily'],'events':r['events']}))`],{input:JSON.stringify(cfg),encoding:'utf8',timeout:60000,maxBuffer:30*1024*1024});
 if(proc.status)throw Error(proc.stderr);
 const b=JSON.parse(proc.stdout);
 assert.deepEqual(a.stages,b.stages,`${label} objective`);
 for(const key of ['silver_exchanged','hunter_silver_income','hunter_extra_spent','hunter_silver_net','silver_end','gold_end','quartz_end','core_complete'])assert.equal(a.totals[key],b.totals[key],`${label}: ${key}`);
 assert.deepEqual(a.daily.map(x=>[x.date,x.hunter_silver_income,x.hunter_extra_spent,x.silver_balance]),b.daily.map(x=>[x.date,x.hunter_silver_income,x.hunter_extra_spent,x.silver_balance]),`${label} daily`);
 assert.deepEqual(a.events.map(x=>[x.hunter_cycle_index,x.core_bought,x.hunter_extra_spent]),b.events.map(x=>[x.hunter_cycle_index,x.core_bought,x.hunter_extra_spent]));
 assert(a.daily.every(x=>x.silver_balance-x.hunter_silver_income>=0));
 console.log(`PASS JS / Python Hunter ${label}: ${a.totals.hunter_silver_income} silver earned, ${a.totals.hunter_extra_spent} surcharge`);
}
for(const [damage,expected] of [[1.2,0],[1.208,60],[1.999999,5940],[2,6000],[5,12000],[6.12,15000],[24.5,30000]])assert.equal(opt.reward(damage),expected);
console.log('PASS all Hunter v7.3 JS/Python parity and boss boundaries');
