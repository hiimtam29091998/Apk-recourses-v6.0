/* Khoang Thach v7: exact lexicographic integer model in portable JavaScript.
 * Browser worker calls HiGHS WebAssembly; test harness may supply an alternate exact MILP solver.
 * Logic ported line-by-line from v5.0 Python, retaining the same constraints and balances.
 */
(function(root){
'use strict';
const DAY=86400000, ANCHOR='2026-11-16', DEFAULT_END='2028-04-30';
const NAMES=['Trường bắn đoạt bảo','Chuẩn bị toàn diện','Thợ săn tiền thưởng','Chợ lấp lánh'];
const MARKET_BONUS_LIMIT=12;
const CORE=[5,2,6,6],KIND=['silver','quartz','silver','silver'];
const milliDate=s=>Date.parse(s+'T00:00:00Z');
const iso=ms=>new Date(ms).toISOString().slice(0,10);
const addDays=(s,n)=>iso(milliDate(s)+n*DAY);
const weekday=s=>(new Date(milliDate(s)).getUTCDay()+6)%7;
const monthEnd=s=>addDays(s.slice(0,7)+'-01',new Date(Date.UTC(Number(s.slice(0,4)),Number(s.slice(5,7)),0)).getUTCDate()-1);
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const validISO=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(milliDate(s))&&iso(milliDate(s))===s;
const dateDiff=(a,b)=>Math.round((milliDate(a)-milliDate(b))/DAY);
const eventIndexForDay=day=>Math.floor(dateDiff(day,ANCHOR)/7);
const eventData=(n,d)=>{
 const monday=addDays(ANCHOR,n*7),idx=(NAMES.indexOf(d.start_event)+n-eventIndexForDay(d.start_date)+40000)%4,event_start=addDays(monday,1),event_end=addDays(monday,idx===0?5:6);
 const shift=(Number(monday.slice(0,4))-2026)*12+Number(monday.slice(5,7))-11;
 const base=d.damage_g+(d.forecast_mode==='growth'?shift*d.monthly_growth_g:0);
 const actual=d.boss_entries[monday],damage=actual?actual.best:Math.round(Math.max(0,base)*1e4)/1e4;
 return {date:monday,global_week:n+1,week_end:addDays(monday,6),event_start,event_end,deadline:event_end,event:NAMES[idx],kind:KIND[idx],core_units:CORE[idx],reward_boss:reward(damage),damage_g:damage,damage_source:actual?'thực tế':'dự báo',hits:actual?actual.hits:[]};
};
function reward(g){
 if(!finite(g)||g<0)throw Error('Sát thương boss phải là số không âm.');
 if(g>24.5)throw Error('Chưa có quy tắc thưởng boss trên 24,5G; hãy cập nhật mốc thưởng.');
 const damage=Math.round(g*1e9);
 if(damage<=1200000000)return 0;
 let earned=0;
 for(const [lo,hi] of [[1200000000,2000000000],[2000000000,5000000000],[5000000000,7200000000],[7200000000,14000000000],[14000000000,24500000000]]){
  const step=(hi-lo)/100;
  const complete=Math.min(100,Math.floor(Math.max(0,Math.min(hi,damage)-lo)/step));
  earned+=complete*60;
 }
 return earned;
}
function validate(raw){
 if(!raw||typeof raw!=='object'||Array.isArray(raw))throw Error('Hồ sơ không hợp lệ.');
 const old=!Object.hasOwn(raw,'start_date');
 const d={start_date:ANCHOR,end_date:DEFAULT_END,initial_quartz:9052,initial_silver:0,
  silver_used_month:old?(raw.silver_used_nov??70000):0,
  gold_used_month:old?(raw.gold_used_nov??6):0,damage_g:5.82,forecast_mode:'fixed',
  monthly_growth_g:0.04,boss_entries:{},completion_mode:'auto',
  ongoing_core_bought:0,ongoing_bonus_bought:0,initial_gold:0,ongoing_core_payment:'none',start_event:null,
  hunter_cycle_start:1,hunter_mission_mode:'all',hunter_missed_dates:[],ongoing_hunter_extra_paid:false,
  tickets_enabled:true,ticket_reserve:25000,ticket_regular_used_month:0,ticket_cp_used_month:2,ticket_premium_used_month:0, ...raw};
 // Legacy profiles had Nov-2026 quotas. New fields only apply to the selected start month.
 if(!validISO(d.start_date)||!validISO(d.end_date)||d.start_date<ANCHOR||d.end_date<d.start_date)
   throw Error('Ngày bắt đầu/kết thúc không hợp lệ. Ngày kết thúc phải sau ngày bắt đầu.');
 if(dateDiff(d.end_date,d.start_date)>3652)throw Error('Khoảng kế hoạch vượt 10 năm. Hãy chia thành các giai đoạn để bảo đảm hiệu năng trên điện thoại.');
 for(const k of ['initial_quartz','initial_silver','silver_used_month','gold_used_month','ongoing_core_bought','ongoing_bonus_bought','initial_gold','ticket_reserve','ticket_regular_used_month','ticket_cp_used_month','ticket_premium_used_month']){
  if(!Number.isSafeInteger(d[k])||d[k]<0||d[k]>1e10)throw Error(k+' phải là số nguyên không âm.');
 }
 if(typeof d.tickets_enabled!=='boolean')throw Error('Bật/tắt vé không hợp lệ.');
 if(![0,25000,50000].includes(d.ticket_reserve)||d.ticket_regular_used_month>4||d.ticket_cp_used_month>20||d.ticket_premium_used_month>2)throw Error('Dự phòng hoặc hạn mức vé không hợp lệ.');
 if(![1,2,3,4,5].includes(d.hunter_cycle_start))throw Error('Vị trí chu kỳ Thợ săn phải từ 1 đến 5.');
 if(!['all','none'].includes(d.hunter_mission_mode))throw Error('Chế độ nhiệm vụ Thợ săn không hợp lệ.');
 if(!Array.isArray(d.hunter_missed_dates)||d.hunter_missed_dates.length>3660||d.hunter_missed_dates.some(x=>!validISO(x)))throw Error('Ngày bỏ lỡ nhiệm vụ Thợ săn không hợp lệ.');
 d.hunter_missed_dates=[...new Set(d.hunter_missed_dates)].sort();
 if(typeof d.ongoing_hunter_extra_paid!=='boolean')throw Error('Trạng thái đã trả phí Thợ săn phải là đúng/sai.');
 if(d.silver_used_month>250000||d.gold_used_month>24)throw Error('Hạn mức đổi bạc hoặc vàng của tháng bắt đầu đã vượt quy định.');
 if(!finite(d.damage_g)||d.damage_g<0||d.damage_g>24.5||!finite(d.monthly_growth_g)||Math.abs(d.monthly_growth_g)>1)throw Error('Sát thương hoặc tăng trưởng boss không hợp lệ.');
 if(!['fixed','growth','manual'].includes(d.forecast_mode)||!['auto','early','sunday'].includes(d.completion_mode))throw Error('Chế độ dự báo hoặc hoàn thành không hợp lệ.');
 let entries=d.boss_entries||{};
 if(typeof entries!=='object'||Array.isArray(entries)||Object.keys(entries).length>1500)throw Error('Danh sách boss không hợp lệ.');
 const clean={};for(const [day,item] of Object.entries(entries)){
  if(!validISO(day)||day<ANCHOR||weekday(day)!==0)throw Error('Ngày boss không hợp lệ: '+day);
  const xs=(Array.isArray(item)?item:[item]).filter(v=>v!==null&&v!==''&&v!==undefined).map(Number);
  if(xs.length>20||xs.some(x=>!finite(x)||x<0||x>24.5))throw Error('Tối đa 20 sát thương, mỗi lượt 0–24,5G.');
  if(xs.length)clean[day]={hits:xs,best:Math.max(...xs),mode:'thực tế'};
 }
 d.boss_entries=clean;
 const n=eventIndexForDay(d.start_date);
 if(d.start_event==null)d.start_event=NAMES[((n%4)+4)%4]; // migrate legacy profiles
 if(!NAMES.includes(d.start_event))throw Error('Sự kiện của tuần bắt đầu không hợp lệ.');
 const current=eventData(n,d);
 if(!['none','gold','quartz'].includes(d.ongoing_core_payment))throw Error('Phương thức thanh toán sự kiện đã mua không hợp lệ.');
 if(current.kind==='quartz'&&d.ongoing_core_bought){
  if(!['gold','quartz'].includes(d.ongoing_core_payment))throw Error('Phải chọn phương thức của lượt Chuẩn bị toàn diện đã mua.');
 } else if(d.ongoing_core_payment!=='none')throw Error('Chỉ nhập phương thức thanh toán khi đang mua dở Chuẩn bị toàn diện.');
 const active=d.start_date>current.event_start && d.start_date<=current.event_end;
 if(!active&&(d.ongoing_core_bought||d.ongoing_bonus_bought))throw Error('Không thể nhập lượt đã mua nếu đầu ngày bắt đầu không nằm giữa sự kiện.');
 // Legacy optional Hunter upgrade is excluded from v7.4 planning.
 d.ongoing_hunter_extra_paid=false;
 if(d.ongoing_core_bought>current.core_units||d.ongoing_bonus_bought>(current.event==='Chợ lấp lánh'?MARKET_BONUS_LIMIT:0))
   throw Error('Số lượt đã mua trong sự kiện hiện tại vượt giới hạn.');
 d.snapshot_type='start_of_day';
 return d;
}
function weeksFor(d){
 const weeks=[],all=[];
 const start=eventIndexForDay(d.start_date),end=eventIndexForDay(d.end_date);
 let hunterCount=0;
 for(let n=start;n<=end;n++){
  const w=eventData(n,d);
  w.hunter_cycle_index=w.event==='Thợ săn tiền thưởng'?(d.hunter_cycle_start-1+hunterCount++)%5+1:0;
  w.hunter_extra_required=false; // optional Hunter upgrade is no longer purchased
  all.push(w);
  if(w.event_start<=d.end_date&&w.event_end>=d.start_date){
   w.index=weeks.length+1;w.deadline=w.event_end<d.end_date?w.event_end:d.end_date;
   w.first_buy_day=w.event_start>d.start_date?w.event_start:d.start_date;
   w.core_before=n===start?d.ongoing_core_bought:0;
   w.bonus_before=n===start?d.ongoing_bonus_bought:0;
   w.payment_before=n===start?d.ongoing_core_payment:'none';
   w.hunter_extra_before=n===start?d.ongoing_hunter_extra_paid:false;
   weeks.push(w);
  }
 }
 return {weeks,all};
}

class LPBuilder{
 constructor(){this.cols=[];this.rows=[];}
 add(name,lo,hi){const i=this.cols.length;this.cols.push({name:'v'+i,lo,hi});return i;}
 rule(terms,lo=-Infinity,hi=Infinity){this.rows.push({terms:{...terms},lo,hi});}
 static expr(entries){let s='';for(let [k,val] of entries){if(!val)continue;const a=Math.abs(val);s+=(s?(val>=0?' + ':' - '):(val<0?'- ':''))+(a===1?'':a+' ')+'v'+k;}return s||'0';}
 asLP(objective,extra=[]){const lines=['Minimize',' obj: '+LPBuilder.expr(Object.entries(objective)),'Subject To'];
 const all=this.rows.concat(extra);all.forEach((r,i)=>{
  const expr=LPBuilder.expr(Object.entries(r.terms));
  if(expr==='0'){
    if(r.lo>0||r.hi<0)throw Error('Ràng buộc không khả thi.');
    return; // Drop tautological constant-only rows: portable CPLEX LP parsers reject them.
  }
  if(Number.isFinite(r.lo)&&Number.isFinite(r.hi)&&r.lo===r.hi)lines.push(' c'+i+': '+expr+' = '+r.lo);
  else {if(Number.isFinite(r.lo))lines.push(' c'+i+'l: '+expr+' >= '+r.lo);if(Number.isFinite(r.hi))lines.push(' c'+i+'h: '+expr+' <= '+r.hi);}
 });
 lines.push('Bounds');this.cols.forEach((c,i)=>lines.push(' '+c.lo+' <= v'+i+' <= '+c.hi));
 lines.push('Generals');for(let i=0;i<this.cols.length;i+=24)lines.push(' '+this.cols.slice(i,i+24).map(c=>c.name).join(' '));lines.push('End');return lines.join('\n');
 }
 solve(objective,extra,solver,timeLimit=65){const lp=this.asLP(objective,extra);const result=solver(lp,{output_flag:false,time_limit:timeLimit,mip_rel_gap:0});
  if(result.Status!=='Optimal')throw Error('HiGHS chưa chứng minh được nghiệm tối ưu ('+result.Status+'). Không tạo lịch suy đoán.');
  return this.cols.map((c,i)=>{const x=result.Columns?.[c.name]?.Primal;if(!Number.isFinite(x)||Math.abs(x-Math.round(x))>1e-4)throw Error('Nghiệm không nguyên: '+c.name);return Math.round(x);});
 }
}
const put=(o,k,v)=>{if(v)o[k]=v;};
function groupTransactions(transactions,daily){
 const m=new Map();for(const t of transactions){if(!m.has(t.date))m.set(t.date,[]);m.get(t.date).push(t);}
 const rows=[];for(const day of daily){const txs=m.get(day.date);if(!txs)continue;
 let qs=0,sg=0,sp=0,qe=0,qg=0,gain=0,gspent=0,gt=0,core=0,bonus=0,ticketCost=0;const ticketCounts={regular:0,preparation:0,premium:0};const events=[];
 for(const t of txs){sg+=t.silver_gained;sp+=t.silver_used;gain+=t.gold_gained;gspent+=t.gold_spent||0;
  if(t.type==='Đổi bạc')qs+=t.quartz_used;
  else if(t.type==='Mua vàng'){qg+=t.quartz_used;gt+=t.gold_times||0;}
  else if(t.type.startsWith('Mua vé ')){ticketCost+=t.quartz_used;ticketCounts[t.ticket_type]+=t.ticket_count||0;}
  else if(t.type.startsWith('Mua ')){qe+=t.quartz_used;if(t.type==='Mua Cốt lõi')core+=(t.quartz_used+t.silver_used)/5000+(t.gold_spent||0)/500;if(t.type==='Mua Chợ bổ sung')bonus+=t.silver_used/10000;}
  if(t.event&&!events.includes(t.event))events.push(t.event);
 }
 const labels=[];if(qs)labels.push('Đổi bạc');if(day.hunter_silver_income)labels.push('Thưởng nhiệm vụ Thợ săn');labels.push(...events);if(qg)labels.push('Mua vàng');
 if(qe!==day.event_quartz||ticketCost!==day.ticket_spent)throw Error('Lệch phân loại vé / sự kiện ngày '+day.date);
 rows.push({date:day.date,event:events.join('; ')||'·',action:labels.join(' + ')||'·',quartz_income:day.quartz_income,quartz_to_silver:qs,silver_gained:sg,silver_spent:sp,hunter_silver_income:day.hunter_silver_income||0,hunter_extra_spent:day.hunter_extra_spent||0,quartz_event_spent:qe,ticket_spent:ticketCost,tickets_regular:ticketCounts.regular,tickets_preparation:ticketCounts.preparation,tickets_premium:ticketCounts.premium,quartz_to_gold:qg,gold_times:gt,gold_gained:gain,gold_spent:gspent,quartz_end:day.quartz_balance,silver_end:day.silver_balance,gold_end:day.gold_balance,core_units:core,bonus_units:bonus,transaction_count:txs.length,details:txs});
 }
 return rows;
}
function optimize(raw,solver){
 const d=validate(raw),group=weeksFor(d),weeks=group.weeks,days=Array.from({length:dateDiff(d.end_date,d.start_date)+1},(_,i)=>addDays(d.start_date,i));
 const months=[...new Set(days.map(x=>x.slice(0,7)))],dayIds=new Map(days.map((x,i)=>[x,i]));
 const deadlineIndex=weeks.map(w=>dayIds.get(w.deadline)),mondays=new Map(group.all.map(w=>[w.date,w]));
 const earned=days.map(x=>1176+(weekday(x)<6?9000:0)+(mondays.get(x)?.reward_boss||0));
 const skipped=new Set(d.hunter_missed_dates),hunterByDay=new Map();
 weeks.forEach((w,i)=>{if(w.event==='Thợ săn tiền thưởng')days.forEach((day,j)=>{if(day>=w.event_start&&day<=w.event_end&&weekday(day)>=1&&weekday(day)<=6)hunterByDay.set(j,i);});});
 const hunterAwards=days.map((day,j)=>hunterByDay.has(j)&&d.hunter_mission_mode==='all'&&!skipped.has(day)?5000:0);
 const model=new LPBuilder(),core=weeks.map((w,i)=>model.add('core'+i,0,w.core_units-w.core_before)),full=weeks.map((w,i)=>model.add('full'+i,0,1));
 const extras=new Map(),silver=new Map(),goldByDay=new Map(),payGold=new Map(),coreGold=new Map(),hunterFee=new Map();
 // Optional 40,000-silver Hunter spending was removed by user in v7.4.
 weeks.forEach((w,i)=>{if(w.event==='Chợ lấp lánh')extras.set(i,model.add('extra'+i,0,MARKET_BONUS_LIMIT-w.bonus_before));});
 days.forEach((x,j)=>{if([0,5,6].includes(weekday(x))||x.slice(8)==='01'||x===monthEnd(x)||x===d.end_date||x===d.start_date)silver.set(j,model.add('silver'+x,0,50));});
 // Exchange gold at event deadlines or on the last day of a month/plan.
 const gDays=new Set(days.map((x,j)=>x===monthEnd(x)||x===d.end_date?j:null).filter(x=>x!==null));
 deadlineIndex.forEach(j=>gDays.add(j));
 [...gDays].sort((a,b)=>a-b).forEach(j=>goldByDay.set(j,model.add('gold'+days[j],0,24-(days[j].slice(0,7)===d.start_date.slice(0,7)?d.gold_used_month:0))));
 weeks.forEach((w,i)=>{
  if(w.kind!=='quartz')return;
  const count=w.core_units-w.core_before,locked=w.payment_before;
  payGold.set(i,model.add('payGold'+i,locked==='gold'?1:0,locked==='quartz'?0:1));
  coreGold.set(i,model.add('goldUnits'+i,0,count));
  model.rule({[coreGold.get(i)]:1,[core[i]]:-1},-Infinity,0);
  model.rule({[coreGold.get(i)]:1,[payGold.get(i)]:-count},-Infinity,0);
  model.rule({[coreGold.get(i)]:1,[core[i]]:-1,[payGold.get(i)]:-count},-count,Infinity);
 });
 weeks.forEach((w,i)=>{model.rule({[core[i]]:1,[full[i]]:-(w.core_units-w.core_before)},0,Infinity);if(extras.has(i))model.rule({[extras.get(i)]:1,[full[i]]:-(MARKET_BONUS_LIMIT-w.bonus_before)},-Infinity,0);});
 months.forEach(m=>{const terms={};for(const [j,v] of silver)if(days[j].startsWith(m))terms[v]=1;model.rule(terms,-Infinity,Math.floor((250000-(m===d.start_date.slice(0,7)?d.silver_used_month:0))/5000));
  const gt={};for(const [j,v] of goldByDay)if(days[j].startsWith(m))gt[v]=1;model.rule(gt,-Infinity,24-(m===d.start_date.slice(0,7)?d.gold_used_month:0));});
 // Monthly tickets: 4 regular 5K, 18 Preparation 5K, 2 premium 20K.
 // First-month used allowances are configurable; later months reserve 2 Preparation core slots.
 const ticketTypes=['regular','preparation','premium'],ticketPrice={regular:5000,preparation:5000,premium:20000};
 const ticketCaps={regular:4,preparation:18,premium:2};
 const ticketUsed={regular:d.ticket_regular_used_month,preparation:d.ticket_cp_used_month,premium:d.ticket_premium_used_month};
 const ticketMonth=new Map(),ticketActive=new Map(),ticketAtEnd=new Map(),monthLastIndex=new Map();
 months.forEach(m=>{monthLastIndex.set(m,Math.max(...days.map((x,j)=>x.startsWith(m)?j:-1)));});
 if(d.tickets_enabled){
  months.forEach((m,mi)=>{
   const vars={};ticketTypes.forEach(typ=>{
    const used=mi===0?ticketUsed[typ]:(typ==='preparation'?2:0);
    vars[typ]=model.add('ticket_'+typ+'_'+m,0,Math.max(0,(typ==='preparation'?20:ticketCaps[typ])-used));
   });
   ticketMonth.set(m,vars);ticketAtEnd.set(monthLastIndex.get(m),vars);
   const cur=model.add('ticket_active_'+m,0,1);ticketActive.set(m,cur);
  });
  months.forEach((m,mi)=>{
   const vars=ticketMonth.get(m),cur=ticketActive.get(m),prev=mi?ticketActive.get(months[mi-1]):null;
   const total=Object.fromEntries(Object.values(vars).map(v=>[v,1]));total[cur]=-24;
   model.rule(total,-Infinity,0);
   if(prev!==null)model.rule({[cur]:1,[prev]:-1},0,Infinity);
   const trigger={[cur]:1};if(prev!==null)trigger[prev]=-1;
   Object.values(vars).forEach(v=>trigger[v]=-1);
   model.rule(trigger,-Infinity,0);
  });
 }
 const due=new Map();deadlineIndex.forEach((j,i)=>{if(!due.has(j))due.set(j,[]);due.get(j).push(i);});
 let inc=0,hunterBefore=0,qterms={},sterms={},gterms={};
 days.forEach((x,j)=>{
  inc+=earned[j];if(silver.has(j)){qterms[silver.get(j)]=-5000;sterms[silver.get(j)]=5000;}
  for(const i of due.get(j)||[]){if(weeks[i].kind==='quartz'){qterms[core[i]]=-5000;qterms[coreGold.get(i)]=5000;gterms[coreGold.get(i)]=-500;}else sterms[core[i]]=-5000;if(extras.has(i))sterms[extras.get(i)]=-10000;if(hunterFee.has(i))sterms[full[i]]=(sterms[full[i]]||0)-hunterFee.get(i);}
  if(goldByDay.has(j)){qterms[goldByDay.get(j)]=-5000;gterms[goldByDay.get(j)]=500;}
  const month=x.slice(0,7);
  if(ticketAtEnd.has(j))for(const [typ,v] of Object.entries(ticketAtEnd.get(j)))qterms[v]=-ticketPrice[typ];
  const qrow={...qterms};
  if(d.tickets_enabled&&d.ticket_reserve){const mi=months.indexOf(month);
   const active=(j===monthLastIndex.get(month))?ticketActive.get(month):(mi?ticketActive.get(months[mi-1]):null);
   if(active!==null)qrow[active]=-d.ticket_reserve;
  }
  model.rule(qrow,-d.initial_quartz-inc,Infinity);model.rule(sterms,-d.initial_silver-hunterBefore,Infinity);model.rule(gterms,-d.initial_gold,Infinity);
  hunterBefore+=hunterAwards[j];
 });
 const objs=[Object.fromEntries(full.map(v=>[v,-1])),Object.fromEntries(core.map(v=>[v,-1])),Object.fromEntries([...extras.values()].map(v=>[v,-1])),Object.fromEntries([...goldByDay.values()].map(v=>[v,-1]))];
 let extra=[],stages=[],sol=null;
 objs.forEach(o=>{
  if(Object.keys(o).length)sol=model.solve(o,extra,solver);
  const score=-Object.entries(o).reduce((a,[k,v])=>a+sol[k]*v,0)||0;
  stages.push(score);
  if(Object.keys(o).length)extra.push({terms:Object.fromEntries(Object.entries(o).map(([k,v])=>[k,-v])),lo:score,hi:score});
 });
 // NEW v6.1 PRIORITY: earliest Market first, without sacrificing any of the
 // four already-certified objective levels (full core events, core units,
 // Market extras, total gold). This is an *exact* lexicographic tie-break,
 // not a weighted sum which could trade a high-priority result for a lower one.
 // Markets appear in chronological order because `weeks` does.
 const earlyMarketPriority=[];
 const orderedMarkets=[...extras.entries()];
 for(const [eventIndex,variable] of orderedMarkets){
  // A feasible, certified solution already attaining the universal upper bound
  // (MARKET_BONUS_LIMIT) PROVES this Market is maximal. In that case no new MILP solve is needed.
  if(sol[variable]!==MARKET_BONUS_LIMIT-weeks[eventIndex].bonus_before){
   sol=model.solve({[variable]:-1},extra,solver,65);
  }
  const bought=sol[variable];
  if(!Number.isInteger(bought)||bought<0||bought>MARKET_BONUS_LIMIT-weeks[eventIndex].bonus_before)throw Error('Lượt Chợ ưu tiên không hợp lệ.');
  extra.push({terms:{[variable]:1},lo:bought,hi:bought});
  earlyMarketPriority.push({event_index:eventIndex+1,date:weeks[eventIndex].event_start,bought:bought+weeks[eventIndex].bonus_before,missed:MARKET_BONUS_LIMIT-bought-weeks[eventIndex].bonus_before});
 }
 // Ticket objectives come AFTER core, Market, gross gold and chronological Market priority.
 const ticketScores={regular:0,preparation:0,premium:0};
 for(const typ of ticketTypes){
  const vars=[...ticketMonth.values()].map(m=>m[typ]);
  if(!vars.length)continue;
  const obj=Object.fromEntries(vars.map(v=>[v,-1]));
  sol=model.solve(obj,extra,solver,90);
  const total=vars.reduce((a,v)=>a+sol[v],0);
  ticketScores[typ]=total;
  extra.push({terms:Object.fromEntries(vars.map(v=>[v,1])),lo:total,hi:total});
 }
 // Use quartz for Comprehensive Preparation where feasible without sacrificing
 // core completion, bonus count, or gross gold conversion; otherwise use gold.
 if(coreGold.size){
  try{const v=[...coreGold.values()];sol=model.solve(Object.fromEntries(v.map(j=>[j,1])),extra,solver,50);
   const chosen=v.reduce((a,j)=>a+sol[j],0);extra.push({terms:Object.fromEntries(v.map(j=>[j,1])),lo:chosen,hi:chosen});
  }catch(e){/* valid certified result retained */}
 }
 // Only after fixing every earlier Market may we prefer earlier gold purchases.
 // This optional financial scheduling tie-break cannot change bonus positions.
 const earlier=Object.fromEntries([...goldByDay].map(([j,v])=>[v,-(days.length-j)]));
 try{sol=model.solve(earlier,extra,solver,20);}catch(e){/* Keep certified solution, including chronological Market priority. */}
 // Recheck every fixed higher-priority score after the final scheduling pass.
 if(stages[0]!==full.reduce((a,j)=>a+sol[j],0)||
    stages[1]!==core.reduce((a,j)=>a+sol[j],0)||
    stages[2]!==orderedMarkets.reduce((a,[,j])=>a+sol[j],0)||
    stages[3]!==[...goldByDay.values()].reduce((a,j)=>a+sol[j],0)||
    earlyMarketPriority.some(x=>sol[extras.get(x.event_index-1)]+weeks[x.event_index-1].bonus_before!==x.bought)){
  throw Error('Lịch sau ưu tiên Chợ làm thay đổi kết quả tối ưu cấp cao.');
 }
 let q=d.initial_quartz,s=d.initial_silver,g=d.initial_gold,goldTotal=0;const daily=[];
 days.forEach((day,j)=>{
  const m=day.slice(0,7),b=mondays.get(day),boss=b?.reward_boss||0,mission=weekday(day)<6?9000:0;
  q+=earned[j];let sx=silver.has(j)?sol[silver.get(j)]*5000:0;q-=sx;s+=sx;
  let sc=0,qc=0;for(const i of due.get(j)||[]){const c=sol[core[i]]*5000,bonus=extras.has(i)?sol[extras.get(i)]*10000:0;if(weeks[i].kind==='quartz')qc+=c-sol[coreGold.get(i)]*5000;else sc+=c+bonus;if(hunterFee.has(i))sc+=hunterFee.get(i)*sol[full[i]];}
  const gt=goldByDay.has(j)?sol[goldByDay.get(j)]:0;q-=gt*5000;g+=gt*500;goldTotal+=gt*500;
  let gc=0;for(const i of due.get(j)||[])if(coreGold.has(i))gc+=sol[coreGold.get(i)]*500;
  q-=qc;s-=sc;g-=gc;
  const ticketDay=ticketAtEnd.get(j)||{};
  const ticketCost=ticketTypes.reduce((a,t)=>a+(ticketDay[t]===undefined?0:sol[ticketDay[t]]*ticketPrice[t]),0);
  q-=ticketCost;
  if(q<0||s<0||g<0)throw Error('Dùng bạc nhiệm vụ Thợ săn trước khi nhận: '+day);
  s+=hunterAwards[j];
  daily.push({date:day,month:m,weekday:weekday(day),boss,mission,workshop:1176,quartz_income:earned[j],hunter_silver_income:hunterAwards[j],hunter_extra_spent:(due.get(j)||[]).reduce((a,i)=>a+(hunterFee.has(i)?hunterFee.get(i)*sol[full[i]]:0),0),silver_exchanged:sx,gold_times:gt,gold_gained:gt*500,event_silver:sc,event_quartz:qc,event_gold:gc,ticket_spent:ticketCost,
   tickets_regular:ticketDay.regular===undefined?0:sol[ticketDay.regular],
   tickets_preparation:ticketDay.preparation===undefined?0:sol[ticketDay.preparation],
   tickets_premium:ticketDay.premium===undefined?0:sol[ticketDay.premium],quartz_balance:q,silver_balance:s,gold_balance:g});
 });
 const balances={quartz:daily.map(r=>r.quartz_balance),silver:daily.map(r=>r.silver_balance),gold:daily.map(r=>r.gold_balance)},purchases=[];
 weeks.forEach((w,i)=>{
  const begin=dayIds.get(w.first_buy_day),end=deadlineIndex[i];
  const goldCount=coreGold.has(i)?sol[coreGold.get(i)]:0;
  for(const [cat,cost,count,resource] of [['Cốt lõi',5000,sol[core[i]]-goldCount,w.kind],['Cốt lõi',500,goldCount,'gold'],['Chợ bổ sung',10000,extras.has(i)?sol[extras.get(i)]:0,'silver'],]){
   for(let n=0;n<count;n++){
    const sat=Math.max(begin,Math.min(end,dateDiff(addDays(w.date,5),d.start_date))); let order=d.completion_mode==='sunday'?[end]:d.completion_mode==='auto'?[sat,...Array.from({length:sat-begin},(_,k)=>begin+k),...Array.from({length:end-sat},(_,k)=>sat+k+1)]:Array.from({length:end-begin+1},(_,k)=>begin+k);
    let chosen=end;for(const j of order){if(j===end||balances[resource].slice(j,end).every((value,k)=>value-(resource==='silver'?hunterAwards[j+k]:0)>=cost+(resource==='quartz'&&d.tickets_enabled&&sol[ticketActive.get(days[j+k].slice(0,7))]?d.ticket_reserve:0))){chosen=j;break;}}
    purchases.push({date:days[chosen],event_index:w.index,event:w.event,category:cat,resource,cost});
    for(let j=chosen;j<end;j++)balances[resource][j]-=cost;
   }
  }
 });
 const byDate=new Map();for(const p of purchases){if(!byDate.has(p.date))byDate.set(p.date,[]);byDate.get(p.date).push(p);}
 daily.forEach((r,j)=>{r.event_silver=(byDate.get(r.date)||[]).filter(p=>p.resource==='silver').reduce((a,b)=>a+b.cost,0);r.event_quartz=(byDate.get(r.date)||[]).filter(p=>p.resource==='quartz').reduce((a,b)=>a+b.cost,0);r.event_gold=(byDate.get(r.date)||[]).filter(p=>p.resource==='gold').reduce((a,b)=>a+b.cost,0);r.quartz_balance=balances.quartz[j];r.silver_balance=balances.silver[j];r.gold_balance=balances.gold[j];r.hunter_extra_spent=(byDate.get(r.date)||[]).filter(p=>p.category==='Phí Thợ săn').reduce((a,p)=>a+p.cost,0);if(r.silver_balance-r.hunter_silver_income<0)throw Error('Dùng thưởng Thợ săn trước khi nhận '+r.date);if(r.quartz_balance<0||r.silver_balance<0||r.gold_balance<0)throw Error('Âm tài nguyên khi mua sớm '+r.date);});
 for(const p of purchases){const w=weeks[p.event_index-1];if(p.date<w.event_start||p.date>w.deadline||weekday(p.date)===0||(w.event==='Trường bắn đoạt bảo'&&weekday(p.date)===6))throw Error('Giao dịch ngoài thời gian sự kiện.');}
 const transactions=[];let qr=d.initial_quartz,sr=d.initial_silver,gr=d.initial_gold;
 for(const r of daily){qr+=r.quartz_income;const day=r.date;
  if(r.silver_exchanged){const x=r.silver_exchanged;qr-=x;sr+=x;transactions.push({date:day,moment:'Sau thu nhập trong ngày',type:'Đổi bạc',quartz_used:x,silver_used:0,silver_gained:x,gold_gained:0,gold_spent:0,quartz_left:qr,silver_left:sr,gold_left:gr});}
  if(r.gold_times){const x=r.gold_times*5000;qr-=x;gr+=r.gold_gained;transactions.push({date:day,moment:'Trước thanh toán sự kiện',type:'Mua vàng',quartz_used:x,silver_used:0,silver_gained:0,gold_gained:r.gold_gained,gold_spent:0,gold_times:r.gold_times,quartz_left:qr,silver_left:sr,gold_left:gr});}
  for(const p of byDate.get(day)||[]){if(p.resource==='silver')sr-=p.cost;else if(p.resource==='gold')gr-=p.cost;else qr-=p.cost;
   transactions.push({date:day,moment:'Trong thời gian sự kiện',type:p.category==='Phí Thợ săn'?'Chi phí bổ sung Thợ săn':'Mua '+p.category,event:p.event,quartz_used:p.resource==='quartz'?p.cost:0,silver_used:p.resource==='silver'?p.cost:0,silver_gained:0,gold_gained:0,gold_spent:p.resource==='gold'?p.cost:0,payment_resource:p.resource,quartz_left:qr,silver_left:sr,gold_left:gr});}
  for(const typ of ticketTypes){const count=r['tickets_'+typ];if(!count)continue;
   const cost=count*ticketPrice[typ];qr-=cost;
   transactions.push({date:day,moment:'Cuối giao dịch trong ngày',type:'Mua vé '+typ,event:'Tiệm đá tím',ticket_type:typ,ticket_count:count,
    quartz_used:cost,silver_used:0,silver_gained:0,gold_gained:0,gold_spent:0,quartz_left:qr,silver_left:sr,gold_left:gr});
  }
  if(qr<0||sr<0||gr<0)throw Error('Dùng bạc nhiệm vụ chưa nhận ngày '+day);
  if(r.hunter_silver_income){sr+=r.hunter_silver_income;transactions.push({date:day,moment:'Cuối ngày, sau khi hoàn thành nhiệm vụ',type:'Thưởng nhiệm vụ Thợ săn',event:'Thợ săn tiền thưởng',quartz_used:0,silver_used:0,silver_gained:r.hunter_silver_income,gold_gained:0,gold_spent:0,quartz_left:qr,silver_left:sr,gold_left:gr});}
  if(qr!==r.quartz_balance||sr!==r.silver_balance||gr!==r.gold_balance)throw Error('Lệch đối soát ngày '+day);
 }
 const events=weeks.map((w,i)=>{
  const ps=purchases.filter(p=>p.event_index===w.index),last=daily[deadlineIndex[i]],spent_s=ps.filter(p=>p.resource==='silver').reduce((a,p)=>a+p.cost,0),spent_q=ps.filter(p=>p.resource==='quartz').reduce((a,p)=>a+p.cost,0),spent_g=ps.filter(p=>p.resource==='gold').reduce((a,p)=>a+p.cost,0);
  const begin=Math.max(0,dateDiff(w.date,d.start_date)),rows=daily.slice(begin,deadlineIndex[i]+1);
  return {...w,core_bought:sol[core[i]]+w.core_before,core_planned:sol[core[i]],core_complete:sol[core[i]]+w.core_before===w.core_units,bonus_bought:extras.has(i)?sol[extras.get(i)]+w.bonus_before:0,bonus_planned:extras.has(i)?sol[extras.get(i)]:0,bonus_limit:extras.has(i)?MARKET_BONUS_LIMIT:0,bonus_missed:extras.has(i)?MARKET_BONUS_LIMIT-sol[extras.get(i)]-w.bonus_before:0,bonus_reason:extras.has(i)&&sol[extras.get(i)]+w.bonus_before<MARKET_BONUS_LIMIT?'Giới hạn tài nguyên/hạn mức sau khi ưu tiên sự kiện cốt lõi, tổng lượt Chợ và tổng vàng. Các Chợ sớm đã được ưu tiên trước.':'',silver_spent:spent_s,quartz_spent:spent_q,gold_spent:spent_g,hunter_silver_income:rows.reduce((a,r)=>a+r.hunter_silver_income,0),hunter_extra_spent:ps.filter(p=>p.category==='Phí Thợ săn').reduce((a,p)=>a+p.cost,0),payment_method:payGold.has(i)?((sol[core[i]]+w.core_before)>0?(sol[payGold.get(i)]?'gold':'quartz'):'none'):'silver',quartz_after_event:last.quartz_balance,silver_after_event:last.silver_balance,gold_after_event:last.gold_balance,completion_date:ps.length?ps.reduce((a,p)=>p.date>a?p.date:a,ps[0].date):null,purchase_days:new Set(ps.map(p=>p.date)).size,mission_income:rows.reduce((a,r)=>a+r.mission,0),workshop_income:rows.reduce((a,r)=>a+r.workshop,0),income_total:rows.reduce((a,r)=>a+r.quartz_income,0)};
 });
 const monthly=months.map(m=>{
  const rows=daily.filter(r=>r.month===m),evs=events.filter(e=>e.date.startsWith(m)),end=rows[rows.length-1],sx=rows.reduce((a,r)=>a+r.silver_exchanged,0),gt=rows.reduce((a,r)=>a+r.gold_times,0);
  return {month:m,quartz_income:rows.reduce((a,r)=>a+r.quartz_income,0),silver_exchanged:sx,gold_times:gt,gold_gained:gt*500,core_complete:evs.filter(e=>e.core_complete).length,core_total:evs.length,market_bonus:evs.reduce((a,e)=>a+e.bonus_bought,0),hunter_silver_income:rows.reduce((a,r)=>a+r.hunter_silver_income,0),hunter_extra_spent:rows.reduce((a,r)=>a+r.hunter_extra_spent,0),silver_spent:rows.reduce((a,r)=>a+r.event_silver,0),quartz_spent:rows.reduce((a,r)=>a+r.event_quartz,0),gold_spent:rows.reduce((a,r)=>a+r.event_gold,0),ticket_regular:rows.reduce((a,r)=>a+r.tickets_regular,0),ticket_preparation:rows.reduce((a,r)=>a+r.tickets_preparation,0),ticket_premium:rows.reduce((a,r)=>a+r.tickets_premium,0),ticket_spent:rows.reduce((a,r)=>a+r.ticket_spent,0),silver_quota_left:250000-(m===d.start_date.slice(0,7)?d.silver_used_month:0)-sx,gold_quota_left:24-(m===d.start_date.slice(0,7)?d.gold_used_month:0)-gt,quartz_end:end.quartz_balance,silver_end:end.silver_balance,gold_end:end.gold_balance};
 });
 const qt=earned.reduce((a,v)=>a+v,0),sx=monthly.reduce((a,r)=>a+r.silver_exchanged,0),qs=monthly.reduce((a,r)=>a+r.quartz_spent,0),ss=monthly.reduce((a,r)=>a+r.silver_spent,0),gt=monthly.reduce((a,r)=>a+r.gold_times,0),gs=monthly.reduce((a,r)=>a+r.gold_spent,0),ticketsSpent=daily.reduce((a,r)=>a+r.ticket_spent,0),end=daily[daily.length-1];
 if(end.quartz_balance!==d.initial_quartz+qt-sx-qs-gt*5000-ticketsSpent||end.silver_balance!==d.initial_silver+sx+hunterAwards.reduce((a,v)=>a+v,0)-ss||end.gold_balance!==d.initial_gold+gt*500-gs||monthly.some(m=>m.gold_quota_left<0||m.silver_quota_left<0))throw Error('Lỗi đối soát tổng hoặc hạn mức.');
 const totals={initial_quartz:d.initial_quartz,initial_silver:d.initial_silver,initial_gold:d.initial_gold,income_quartz:qt,quartz_total:d.initial_quartz+qt,core_complete:events.filter(e=>e.core_complete).length,core_total:events.length,core_units_bought:events.reduce((a,e)=>a+e.core_bought,0),core_units_max:events.reduce((a,e)=>a+e.core_units,0),bonus_bought:events.reduce((a,e)=>a+e.bonus_bought,0),bonus_max:events.filter(e=>e.event==='Chợ lấp lánh').length*MARKET_BONUS_LIMIT,bonus_per_market_max:MARKET_BONUS_LIMIT,silver_exchanged:sx,hunter_silver_income:hunterAwards.reduce((a,v)=>a+v,0),hunter_extra_spent:daily.reduce((a,r)=>a+r.hunter_extra_spent,0),hunter_silver_net:daily.reduce((a,r)=>a+r.hunter_silver_income-r.hunter_extra_spent,0),gold_times:gt,gold_gained:gt*500,gold_spent:gs,gold_end:end.gold_balance,tickets_regular:daily.reduce((a,r)=>a+r.tickets_regular,0),tickets_preparation:daily.reduce((a,r)=>a+r.tickets_preparation,0),tickets_premium:daily.reduce((a,r)=>a+r.tickets_premium,0),ticket_spent:ticketsSpent,ticket_reserve:d.ticket_reserve,quartz_event_spent:qs,silver_event_spent:ss,quartz_end:end.quartz_balance,silver_end:end.silver_balance,note:'Bộ giải HiGHS WebAssembly offline. Ưu tiên các Chợ lấp lánh sớm nhất trong các nghiệm có cùng số lượt cốt lõi, lượt Chợ và tổng vàng. Sự kiện mở thứ Ba; Trường bắn kết thúc thứ Bảy; sự kiện khác Chủ nhật. Thời gian kế hoạch tùy chọn.'};
 const boss_entries=d.boss_entries;const input=Object.fromEntries(Object.entries(d).filter(([k])=>k!=='boss_entries'));
 return {input,boss_entries,totals,events,months:monthly,transactions,transaction_days:groupTransactions(transactions,daily),purchases,checkpoints:daily,daily,stages,ticket_stages:ticketScores,period:{start:d.start_date,end:d.end_date,days:days.length,snapshot:'start_of_day'},early_market_priority:earlyMarketPriority,priority_rule:'core > market > gold > earliest markets > 5K vouchers > Preparation vouchers > 20K vouchers > scheduling',months_count:months.length};
}
root.KhoangThachSolver={optimize,reward,validate,weeksFor,LPBuilder,MARKET_BONUS_LIMIT};
if(typeof module==='object'&&module.exports)module.exports=root.KhoangThachSolver;
})(typeof self!=='undefined'?self:globalThis);
