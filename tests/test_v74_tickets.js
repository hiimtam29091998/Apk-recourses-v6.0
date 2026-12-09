'use strict';
const a=require('assert/strict'), cp=require('child_process'), path=require('path');
const opt=require('../app/src/main/assets/optimizer.js');
const adapter=path.join(__dirname,'solve_lp_scipy.py');
function solve(lp){const p=cp.spawnSync('python',[adapter],{input:lp,encoding:'utf8',timeout:90000,maxBuffer:40*1024*1024});if(p.status!==0)throw Error(p.stderr);return JSON.parse(p.stdout);}
const base={start_date:'2027-01-01',end_date:'2027-01-31',start_event:'Chợ lấp lánh',initial_quartz:200000,initial_silver:100000,initial_gold:0,damage_g:6.12,ticket_reserve:25000,silver_used_month:0,gold_used_month:0};
for(const [label,override] of Object.entries({complete:{},off:{tickets_enabled:false},used:{ticket_regular_used_month:3,ticket_cp_used_month:19,ticket_premium_used_month:2}})){
 const cfg={...base,...override},r=opt.optimize(cfg,solve);
 const p=cp.spawnSync('python',['-c',`import json,sys;sys.path[:0]=[${JSON.stringify(path.resolve(__dirname,'../reference'))},${JSON.stringify(path.resolve(__dirname,'../app/src/main/python'))}];from optimizer_dynamic import optimize;r=optimize(json.load(sys.stdin));print(json.dumps({'stages':r['stages'],'ticket_stages':r['ticket_stages'],'totals':r['totals'],'daily':r['daily']}))`],{input:JSON.stringify(cfg),encoding:'utf8',timeout:90000});
 if(p.status!==0)throw Error(p.stderr);const py=JSON.parse(p.stdout);
 a.deepEqual(r.stages,py.stages);a.deepEqual(r.ticket_stages,py.ticket_stages);
 for(const k of ['tickets_regular','tickets_preparation','tickets_premium','ticket_spent','quartz_end','core_complete','bonus_bought','gold_times','hunter_extra_spent'])a.equal(r.totals[k],py.totals[k],`${label}:${k}`);
 a.deepEqual(r.daily.map(x=>[x.date,x.quartz_balance,x.silver_balance,x.ticket_spent]),py.daily.map(x=>[x.date,x.quartz_balance,x.silver_balance,x.ticket_spent]),label);
 a.equal(r.totals.hunter_extra_spent,0);
 a(r.daily.every(x=>x.quartz_balance>=0&&x.silver_balance>=0));
 console.log('PASS '+label+': '+JSON.stringify(r.ticket_stages));
}
