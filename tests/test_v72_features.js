'use strict';
const assert=require('node:assert/strict'),cp=require('node:child_process'),path=require('node:path');
const s=require('../app/src/main/assets/optimizer.js');
const adapter=path.join(__dirname,'solve_lp_scipy.py');
const pyDir=path.resolve(__dirname,'../reference');
function solve(lp){const p=cp.spawnSync('python',[adapter],{input:lp,encoding:'utf8',timeout:60000,maxBuffer:24*1024*1024});if(p.status!==0)throw Error('LP oracle '+p.stderr);return JSON.parse(p.stdout);}
const variants=[
 {start_date:'2026-11-22',end_date:'2026-11-22',start_event:'Chuẩn bị toàn diện',initial_quartz:0,initial_gold:1000,gold_used_month:24,silver_used_month:250000,damage_g:6.12},
 {start_date:'2026-11-22',end_date:'2026-11-22',start_event:'Chuẩn bị toàn diện',initial_quartz:0,initial_gold:500,gold_used_month:24,ongoing_core_bought:1,ongoing_core_payment:'gold'},
 {start_date:'2026-11-22',end_date:'2026-11-22',start_event:'Chuẩn bị toàn diện',initial_quartz:7000,initial_gold:0,gold_used_month:24,ongoing_core_bought:1,ongoing_core_payment:'quartz'},
 {start_date:'2026-11-16',end_date:'2026-12-13',start_event:'Chợ lấp lánh',initial_quartz:100000,initial_silver:50000,damage_g:6.12},
 {start_date:'2026-11-16',end_date:'2026-12-13',start_event:'Chuẩn bị toàn diện',initial_quartz:500000,initial_silver:100000,initial_gold:5000,damage_g:6.12}
];
for(const [i,config] of variants.entries()){
 const r=s.optimize(config,solve);
 const py=cp.spawnSync('python',['-c',`import json,sys;sys.path.insert(0,${JSON.stringify(pyDir)});from optimizer_dynamic import optimize;r=optimize(json.loads(sys.stdin.read()));print(json.dumps({'stages':r['stages'],'totals':r['totals'],'events':r['events']}))`],{input:JSON.stringify(config),encoding:'utf8',timeout:60000,maxBuffer:24*1024*1024});
 if(py.status)throw Error('Python optimizer '+py.stderr);
 const b=JSON.parse(py.stdout);
 assert.deepEqual(r.stages,b.stages,`stage scores of case ${i}`);
 for(const k of ['gold_gained','bonus_bought','core_complete','gold_end','gold_spent','quartz_end','silver_end'])assert.equal(r.totals[k],b.totals[k],`${k} case ${i}`);
 assert.deepEqual(r.events.map(e=>[e.event,e.payment_method,e.core_bought,e.gold_spent]),b.events.map(e=>[e.event,e.payment_method,e.core_bought,e.gold_spent]));
 assert(r.daily.every(x=>Math.min(x.quartz_balance,x.silver_balance,x.gold_balance)>=0));
 assert(r.events.every(x=>!(x.gold_spent>0&&x.quartz_spent>0)));
 assert.equal(r.totals.gold_end,r.totals.initial_gold+r.totals.gold_gained-r.totals.gold_spent);
 console.log('v7.2 parity case',i,'passed:',r.stages,'gold spent',r.totals.gold_spent);
}
const names=['Chợ lấp lánh','Trường bắn đoạt bảo','Chuẩn bị toàn diện','Thợ săn tiền thưởng'];
for(const name of names){const d=s.validate({start_date:'2026-11-16',end_date:'2026-12-13',start_event:name});const w=s.weeksFor(d).weeks;assert.equal(w[0].event,name);for(let i=1;i<w.length;i++)assert.equal(w[i].event,names[(names.indexOf(name)+i)%4]);}
assert.equal(s.reward(6.12),15000);assert.equal(s.reward(5),12000);
assert.throws(()=>s.validate({...variants[1],ongoing_core_payment:'none'}));
console.log('ALL V7.2 REALTIME EVENT AND BUNDLE PAYMENT TESTS PASSED');
