'use strict';
const a=require('assert/strict'),cp=require('child_process'),path=require('path'),fs=require('fs');
const opt=require('../app/src/main/assets/optimizer.js');
const adapter=path.join(__dirname,'solve_lp_scipy.py');
function solve(lp){const p=cp.spawnSync('python',[adapter],{input:lp,encoding:'utf8',timeout:100000,maxBuffer:40*1024*1024,env:{...process.env,OPENBLAS_NUM_THREADS:'1'}});if(p.status!==0)throw Error(p.stderr);return JSON.parse(p.stdout);}
const base={start_date:'2027-01-04',end_date:'2027-01-31',start_event:'Chợ lấp lánh',initial_quartz:300000,initial_silver:100000,initial_gold:1000,damage_g:6.12,ticket_reserve:25000,gold_used_month:24};
const cases={rich:{},low:{end_date:'2027-01-04',start_event:'Chuẩn bị toàn diện',initial_quartz:50000,damage_g:0,ticket_reserve:0},used:{start_date:'2027-01-29',end_date:'2027-02-01',start_event:'Chuẩn bị toàn diện',initial_quartz:500000,ticket_cp_used_month:19,ticket_regular_used_month:3,ticket_premium_used_month:1},legacyMarket:{start_date:'2027-01-07',end_date:'2027-01-10',ongoing_core_bought:6,ongoing_bonus_bought:10},hunter:{end_date:'2027-01-10',start_event:'Thợ săn tiền thưởng',hunter_cycle_start:5,initial_silver:150000},off:{tickets_enabled:false}};
if(process.argv[2]){cases.main=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));}
for(const [label,override] of Object.entries(cases)){
 const cfg={...base,...override},r=opt.optimize(cfg,solve);
 const p=cp.spawnSync('python',['-c',`import json,sys;sys.path[:0]=[${JSON.stringify(path.resolve(__dirname,'../reference'))},${JSON.stringify(path.resolve(__dirname,'../app/src/main/python'))}];from optimizer_dynamic import optimize;r=optimize(json.load(sys.stdin));print(json.dumps({'stages':r['stages'],'ticket_stages':r['ticket_stages'],'totals':r['totals']}))`],{input:JSON.stringify(cfg),encoding:'utf8',timeout:200000,env:{...process.env,OPENBLAS_NUM_THREADS:'1'}});
 if(p.status!==0)throw Error(p.stderr);const py=JSON.parse(p.stdout);
 a.deepEqual(r.stages,py.stages,label);a.deepEqual(r.ticket_stages,py.ticket_stages,label);
 for(const k of ['tickets_regular','tickets_preparation','tickets_premium','ticket_spent','quartz_end','core_complete','bonus_bought','gold_times','hunter_extra_spent','silver_exchanged','gold_spent'])a.equal(r.totals[k],py.totals[k],label+':'+k);
 a(r.daily.every(x=>x.quartz_balance>=0&&x.silver_balance>=x.hunter_silver_income&&x.gold_balance>=0));
 a(r.events.every(x=>x.event!=='Chuẩn bị toàn diện'));
 if(label==='rich'){a.equal(r.totals.tickets_preparation,20);a.equal(r.totals.tickets_regular,4);a.equal(r.totals.tickets_premium,2);a.equal(r.events.find(x=>x.event==='Chợ lấp lánh').market_coins,1540);fs.writeFileSync(path.join(__dirname,'example_js_result.json'),JSON.stringify(r));}
 console.log('PASS JS/Python '+label+': '+JSON.stringify(r.ticket_stages));
}
