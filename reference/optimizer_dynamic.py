"""Khoáng Thạch v5.0: Tuesday-start events and correct daily deadlines.

Lexicographic MILP (SciPy/HiGHS) accounts for 532 real calendar days:
weekly boss on Monday; missions Monday-Saturday; workshop every day.
Core/bonus purchases may be made on any day inside the event. Constraints
only demand aggregate event payments by its deadline, a mathematically valid
representation because events have no intervening per-purchase deadline.
The result is then scheduled into real daily installment purchases using
remaining-capacity checks, without ever introducing a negative balance.

Silver is intentionally exchanged in 5,000-stone increments (a safe chosen
schedule, not a claim about game's exchange denomination). Costs and gold
purchases are also multiples of 5,000; arbitrary initial silver is supported.
"""
from __future__ import annotations
from datetime import date, timedelta
from collections import defaultdict
import math
import json
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from reporting import group_transactions

START = date(2026, 11, 16)
END = date(2028, 4, 30)  # default only, not a planning limit
NAMES = ('Trường bắn đoạt bảo', 'Chuẩn bị toàn diện', 'Thợ săn tiền thưởng', 'Chợ lấp lánh')
CORE_UNITS = (5, 0, 6, 6)
MARKET_BONUS_LIMIT = 7
EVENT_KIND = ('silver', 'manual', 'silver', 'silver')


BOSS_THRESHOLDS_G = (1.2, 2.0, 5.0, 7.2, 14.0, 24.5)
BOSS_MILESTONE_REWARD = 60
BOSS_BASE_REWARD = 0
BOSS_MAX_CONFIRMED_G = 24.5


def boss_reward(damage_g: float) -> int:
    """Verified 6.12G -> 15,000. Five bands, each with 100 completed steps x 60.

    Integer damage units prevent floating point rounding from unlocking an
    unearned milestone. Beyond 24.5G is intentionally unsupported until the
    game's reward rule is confirmed.
    """
    if isinstance(damage_g, bool) or not isinstance(damage_g, (int, float)) \
            or not math.isfinite(float(damage_g)) or damage_g < 0:
        raise ValueError('Sát thương boss phải là số không âm.')
    if damage_g > BOSS_MAX_CONFIRMED_G:
        raise ValueError('Chưa có quy tắc thưởng boss trên 24,5G; hãy cập nhật mốc thưởng.')
    damage = int(round(float(damage_g) * 1_000_000_000))
    if damage <= 1_200_000_000:
        return 0
    result = BOSS_BASE_REWARD
    for lo, hi in ((1_200_000_000, 2_000_000_000),
                   (2_000_000_000, 5_000_000_000),
                   (5_000_000_000, 7_200_000_000),
                   (7_200_000_000, 14_000_000_000),
                   (14_000_000_000, 24_500_000_000)):
        step = (hi - lo) // 100
        completed = max(0, min(hi, damage) - lo) // step
        result += min(100, completed) * BOSS_MILESTONE_REWARD
    return result

def validated(raw:dict)->dict:
    if not isinstance(raw,dict):raise ValueError('Hồ sơ không hợp lệ.')
    data=dict(raw);old='start_date' not in data
    defaults=dict(start_date=START.isoformat(),end_date=END.isoformat(),initial_quartz=9052,
       initial_silver=0,silver_used_month=(data.get('silver_used_nov',70000) if old else 0),
       gold_used_month=(data.get('gold_used_nov',6) if old else 0),damage_g=5.82,
       forecast_mode='fixed',monthly_growth_g=0.04,boss_entries={},completion_mode='auto',
       ongoing_core_bought=0,ongoing_bonus_bought=0,initial_gold=0,ongoing_core_payment='none',start_event=None,
       hunter_cycle_start=1,hunter_mission_mode='all',hunter_missed_dates=[],ongoing_hunter_extra_paid=False,
       tickets_enabled=True,ticket_reserve=25000,ticket_regular_used_month=0,
       ticket_cp_used_month=0,ticket_premium_used_month=0)
    for k,v in defaults.items():data.setdefault(k,v)
    try:
        first=date.fromisoformat(data['start_date']);last=date.fromisoformat(data['end_date'])
        if first.isoformat()!=data['start_date'] or last.isoformat()!=data['end_date']:
            raise ValueError('Dùng YYYY-MM-DD.')
    except (TypeError,ValueError):raise ValueError('Ngày phải nhập theo YYYY-MM-DD.')
    if first<START or first>last or (last-first).days>3652:
        raise ValueError('Ngày bắt đầu/kết thúc không hợp lệ, hoặc kế hoạch vượt 10 năm.')
    data['_start']=first;data['_end']=last;data['snapshot_type']='start_of_day'
    for fld in ('initial_quartz','initial_silver','silver_used_month','gold_used_month','ongoing_core_bought','ongoing_bonus_bought','initial_gold',
                'ticket_reserve','ticket_regular_used_month','ticket_cp_used_month','ticket_premium_used_month'):
        val=data[fld]
        if isinstance(val,bool) or not isinstance(val,(int,float)) or not math.isfinite(val) or int(val)!=val or not 0<=val<=10**10:
            raise ValueError(f'{fld}: phải nhập số nguyên không âm.')
        data[fld]=int(val)
    if not isinstance(data['tickets_enabled'], bool):
        raise ValueError('Bật/tắt mua vé không hợp lệ.')
    if data['ticket_reserve'] not in (0,25000,50000):
        raise ValueError('Chỉ chọn dự phòng 0, 25000 hoặc 50000 đá.')
    if data['ticket_regular_used_month']>4 or data['ticket_cp_used_month']>20 or data['ticket_premium_used_month']>2:
        raise ValueError('Số vé đã mua vượt hạn mức tháng.')
    if data['hunter_cycle_start'] not in (1,2,3,4,5):
        raise ValueError('Vị trí kỳ Thợ săn đầu tiên phải từ 1 đến 5.')
    if data['hunter_mission_mode'] not in ('all','none'):
        raise ValueError('Chế độ nhiệm vụ Thợ săn phải là all hoặc none.')
    if not isinstance(data['hunter_missed_dates'],list) or len(data['hunter_missed_dates'])>3660:
        raise ValueError('Ngày bỏ lỡ nhiệm vụ Thợ săn không hợp lệ.')
    skipped=set()
    for s in data['hunter_missed_dates']:
        try:
            if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:
                raise ValueError()
        except ValueError:
            raise ValueError('Ngày bỏ lỡ nhiệm vụ phải theo YYYY-MM-DD.')
        skipped.add(s)
    data['hunter_missed_dates']=sorted(skipped)
    if not isinstance(data['ongoing_hunter_extra_paid'],bool):
        raise ValueError('Trạng thái đã thanh toán phí Thợ săn phải là đúng/sai.')
    if data['silver_used_month']>250000 or data['gold_used_month']>24:
        raise ValueError('Hạn mức đổi bạc/vàng đã dùng của tháng bắt đầu vượt mức.')
    try:damage=float(data['damage_g']);growth=float(data['monthly_growth_g'])
    except (ValueError,TypeError):raise ValueError('Sát thương boss không hợp lệ.')
    if not math.isfinite(damage) or not 0<=damage<=BOSS_MAX_CONFIRMED_G or not math.isfinite(growth) or not -1<=growth<=1:
        raise ValueError('Sát thương hoặc tăng trưởng không hợp lệ.')
    data['damage_g']=damage;data['monthly_growth_g']=growth
    if data['forecast_mode'] not in ('fixed','growth','manual') or data['completion_mode'] not in ('auto','early','sunday'):
        raise ValueError('Chế độ dự báo/hoàn thành không hợp lệ.')
    entries=data['boss_entries']
    if not isinstance(entries,dict) or len(entries)>1500:raise ValueError('Danh sách boss không hợp lệ.')
    clean={}
    for day_s,item in entries.items():
        try:day=date.fromisoformat(day_s)
        except Exception:raise ValueError('Ngày boss phải là YYYY-MM-DD.')
        if day<START or day.weekday()!=0:raise ValueError('Ngày boss không phải thứ Hai hợp lệ.')
        items=item if isinstance(item,list) else [item]
        if len(items)>20:raise ValueError('Tối đa 20 lượt đánh boss.')
        hits=[float(x) for x in items if x is not None and str(x)!='']
        if any(not math.isfinite(x) or not 0<=x<=BOSS_MAX_CONFIRMED_G for x in hits):raise ValueError('Sát thương boss phải 0–24,5G.')
        if hits:clean[day_s]={'hits':hits,'best':max(hits),'mode':'thực tế'}
    data['boss_entries']=clean
    global_week=(first-START).days//7
    if data['start_event'] is None:
        data['start_event']=NAMES[global_week%4]  # migrate existing saved profiles
    if data['start_event'] not in NAMES:
        raise ValueError('Sự kiện tuần đầu không hợp lệ.')
    data['_start_week']=global_week
    data['_start_event_index']=NAMES.index(data['start_event'])
    event_ix=data['_start_event_index']
    monday=START+timedelta(weeks=global_week)
    event_start=monday+timedelta(days=1);event_end=monday+timedelta(days=5 if event_ix==0 else 6)
    if data['ongoing_core_payment'] not in ('none','quartz','gold'):
        raise ValueError('Phương thức thanh toán cũ không hợp lệ.')
    # Preparation is managed by the player; legacy payment data must not cause a new charge.
    if event_ix==1:
        data['ongoing_core_bought']=0
        data['ongoing_bonus_bought']=0
    data['ongoing_core_payment']='none'
    active=event_start<first<=event_end
    if not active and (data['ongoing_core_bought'] or data['ongoing_bonus_bought']):
        raise ValueError('Không được khai báo lượt đã mua khi đầu ngày không nằm giữa sự kiện.')
    # v7.5: premium Hunter purchases are optional and not planned.
    # Preserve legacy profile fields but never charge an additional 40,000 silver.
    data['ongoing_hunter_extra_paid']=False
    if data['ongoing_core_bought']>CORE_UNITS[event_ix] or data['ongoing_bonus_bought']>(12 if event_ix==3 else 0):
        raise ValueError('Số lượt đã mua vượt giới hạn sự kiện.')
    return data


def get_weeks(data):
    weeks=[];all_weeks=[]
    first,last=data['_start'],data['_end']
    hunter_count=0
    for i in range((first-START).days//7,(last-START).days//7+1):
        monday=START+timedelta(days=7*i)
        shift=(monday.year-2026)*12+monday.month-11
        base=data['damage_g']+(shift*data['monthly_growth_g'] if data['forecast_mode']=='growth' else 0)
        actual=data['boss_entries'].get(monday.isoformat())
        damage=actual['best'] if actual else round(max(0,base),4)
        event_ix=(data['_start_event_index']+i-data['_start_week'])%4
        event_start=monday+timedelta(days=1)
        event_end=monday+timedelta(days=5 if event_ix==0 else 6)
        hunter_cycle_index=0
        if event_ix==2:
            hunter_cycle_index=(data['hunter_cycle_start']-1+hunter_count)%5+1
            hunter_count+=1
        w=dict(hunter_cycle_index=hunter_cycle_index,
          hunter_extra_required=False,  # optional 40,000 Hunter upgrade removed in v7.4
          date=monday.isoformat(),global_week=i+1,week_end=(monday+timedelta(days=6)).isoformat(),
          event_start=event_start.isoformat(),event_end=event_end.isoformat(),
          event=NAMES[event_ix],kind=EVENT_KIND[event_ix],core_units=CORE_UNITS[event_ix],
          reward_boss=boss_reward(damage),damage_g=damage,
          damage_source=actual['mode'] if actual else 'dự báo',hits=actual['hits'] if actual else [])
        all_weeks.append(w)
        if event_ix!=1 and event_start<=last and event_end>=first:
            w=dict(w,index=len(weeks)+1,deadline=min(event_end,last).isoformat(),
              first_buy_day=max(event_start,first).isoformat(),
              core_before=data['ongoing_core_bought'] if i==(first-START).days//7 else 0,
              bonus_before=data['ongoing_bonus_bought'] if i==(first-START).days//7 else 0,
              payment_before=data['ongoing_core_payment'] if i==(first-START).days//7 else 'none',
              hunter_extra_before=data['ongoing_hunter_extra_paid'] if i==(first-START).days//7 else False)
            weeks.append(w)
    return weeks,all_weeks


def month_last_day(y,m):
    return date(y+1,1,1)-timedelta(days=1) if m==12 else date(y,m+1,1)-timedelta(days=1)


class LPBuilder:
    def __init__(self):self.cols=[];self.rows=[];self.lows=[];self.highs=[]
    def add(self,name,lo,hi):
        i=len(self.cols);self.cols.append((name,lo,hi));return i
    def rule(self,terms,lo=-np.inf,hi=np.inf):
        self.rows.append(terms);self.lows.append(lo);self.highs.append(hi)
    def solve(self,objective,extra=(),timeout=65):
        rows=self.rows+[r for r,_,_ in extra]
        rs=[];cs=[];vs=[]
        for i,row in enumerate(rows):
            for j,c in row.items():
                if c:rs.append(i);cs.append(j);vs.append(c)
        A=coo_matrix((vs,(rs,cs)),shape=(len(rows),len(self.cols))).tocsr()
        c=np.zeros(len(self.cols),dtype=float)
        for j,v in objective.items():c[j]=v
        return milp(c,integrality=np.ones(len(self.cols)),bounds=Bounds(
            [x[1] for x in self.cols],[x[2] for x in self.cols]),
            constraints=LinearConstraint(A,np.array(self.lows+[x[1] for x in extra],float),
                                           np.array(self.highs+[x[2] for x in extra],float)),
            options={'time_limit':timeout,'mip_rel_gap':0.0})


def optimize(raw):
    data=validated(raw)
    weeks,all_weeks=get_weeks(data)
    first,last=data['_start'],data['_end']
    days=[first+timedelta(days=i) for i in range((last-first).days+1)]
    months=list(dict.fromkeys(d.strftime('%Y-%m') for d in days))
    m_index={m:i for i,m in enumerate(months)}
    day_index={d:i for i,d in enumerate(days)}
    deadline_index=[day_index[date.fromisoformat(w['deadline'])] for w in weeks]
    monday_week={date.fromisoformat(w['date']):w for w in all_weeks}
    # Mission silver is earned at the END of each Hunter event day.
    # The model only lets it fund purchases from the FOLLOWING day.
    hunter_event_by_day={}
    for i,w in enumerate(weeks):
        if w['event']=='Thợ săn tiền thưởng':
            for j,d in enumerate(days):
                if w['event_start']<=d.isoformat()<=w['event_end'] and d.weekday() in (1,2,3,4,5,6):
                    hunter_event_by_day[j]=i
    missed=set(data['hunter_missed_dates'])
    hunter_awards=[5000 if (j in hunter_event_by_day and data['hunter_mission_mode']=='all' and d.isoformat() not in missed) else 0 for j,d in enumerate(days)]
    earned=[];monthly_income=defaultdict(int)
    for d in days:
        inc=1176+(9000 if d.weekday()<6 else 0)
        if d in monday_week:inc+=monday_week[d]['reward_boss']
        earned.append(inc);monthly_income[d.strftime('%Y-%m')]+=inc
    model=LPBuilder()
    core=[model.add('core_'+str(i+1),0,w['core_units']-w['core_before']) for i,w in enumerate(weeks)]
    full=[model.add('full_'+str(i+1),0,1) for i in range(len(weeks))]
    extras={i:model.add('extra_'+str(i+1),0,max(0,MARKET_BONUS_LIMIT-w['bonus_before'])) for i,w in enumerate(weeks) if w['event']=='Chợ lấp lánh'}
    # Only silver deadlines and month ends are needed: deferring an exchange
    # to the next such date in the same month cannot hurt any spending deadline.
    # Gold has no planned spending; month-end purchase is equivalent for feasibility.
    exchange_days={i for i,d in enumerate(days) if d==month_last_day(d.year,d.month) or d==last}
    silver={j:model.add('silver_'+days[j].isoformat(),0,50) for j in sorted(exchange_days|set(deadline_index))}
    gold_day={i:model.add('gold_'+days[i].isoformat(),0,24-(data['gold_used_month'] if days[i].strftime('%Y-%m')==first.strftime('%Y-%m') else 0)) for i in sorted(exchange_days)}
    hunter_fee={}  # v7.5: optional 40,000 silver Hunter upgrade is NOT purchased.
    for i,w in enumerate(weeks):
        model.rule({core[i]:1,full[i]:-(w['core_units']-w['core_before'])},0,np.inf)
        if i in extras:model.rule({extras[i]:1,full[i]:-(max(0,MARKET_BONUS_LIMIT-w['bonus_before']))},-np.inf,0)
    for m in months:
        quota=(250000-(data['silver_used_month'] if m==first.strftime('%Y-%m') else 0))//5000
        model.rule({j:1 for di,j in silver.items() if days[di].strftime('%Y-%m')==m},-np.inf,quota)
        model.rule({v:1 for di,v in gold_day.items() if days[di].strftime('%Y-%m')==m},-np.inf,24-(data['gold_used_month'] if m==first.strftime('%Y-%m') else 0))
    # V7.4: three monthly voucher families, as additional lexicographic MILP goals.
    # Store purchases occur on the last day present in each month, after that day's
    # scheduled base exchanges and event payments. Ticket inventory is assumed to
    # carry forward; no invented voucher event windows.
    ticket_names=('preparation','regular','premium')
    ticket_price={'regular':5000,'preparation':5000,'premium':20000}
    ticket_caps={'regular':4,'preparation':20,'premium':2}
    ticket_used={'regular':data['ticket_regular_used_month'],
                 'preparation':data['ticket_cp_used_month'],
                 'premium':data['ticket_premium_used_month']}
    ticket_month={};ticket_active={};ticket_at_end=defaultdict(list)
    month_last_index={m:max(i for i,d in enumerate(days) if d.strftime('%Y-%m')==m) for m in months}
    if data['tickets_enabled']:
        for m in months:
            ticket_month[m]={}
            for typ in ticket_names:
                cap=ticket_caps[typ]-(ticket_used[typ] if m==months[0] else 0)
                ticket_month[m][typ]=model.add('ticket_'+typ+'_'+m,0,max(0,cap))
            ticket_active[m]=model.add('ticket_active_'+m,0,1)
            ticket_at_end[month_last_index[m]].extend((typ,v) for typ,v in ticket_month[m].items())
        for mi,m in enumerate(months):
            prev=ticket_active[months[mi-1]] if mi else None
            v=ticket_month[m]
            remaining_cp=20-(ticket_used['preparation'] if mi==0 else 0)
            remaining_regular=4-(ticket_used['regular'] if mi==0 else 0)
            # Both Battle Pass types are locked until the current month's CP quota is complete.
            if remaining_cp:
                unlock=model.add('bp_unlock_'+m,0,1)
                model.rule({v['preparation']:1,unlock:-remaining_cp},0,np.inf)
                model.rule({v['regular']:1,v['premium']:1,unlock:-6},-np.inf,0)
            # Premium follows Advanced, including purchases already made this month.
            if remaining_regular:
                unlock_p=model.add('premium_unlock_'+m,0,1)
                model.rule({v['regular']:1,unlock_p:-remaining_regular},0,np.inf)
                model.rule({v['premium']:1,unlock_p:-2},-np.inf,0)
            total={v:1 for v in v.values()}
            total[ticket_active[m]]=-26
            model.rule(total,-np.inf,0)  # positive tickets require activation
            if prev is not None:
                model.rule({ticket_active[m]:1,prev:-1},0,np.inf)
            started={ticket_active[m]:1}
            if prev is not None:started[prev]=-1
            for v in ticket_month[m].values():started[v]=-1
            model.rule(started,-np.inf,0)  # cannot activate without tickets

    # Bound cumulative balances by each day's end, after earning today's fixed income,
    # completing event purchases whose deadline is today, and buying gold on month-end.
    income=0;hunter_available_before_today=0
    q_terms={};s_terms={};g_terms={}
    weekly_at_deadline=defaultdict(list)
    for i,idx in enumerate(deadline_index):weekly_at_deadline[idx].append(i)
    for di,d in enumerate(days):
        income+=earned[di]
        if di in silver:
            var=silver[di]
            q_terms[var]=-5000;s_terms[var]=5000
        for i in weekly_at_deadline[di]:
            s_terms[core[i]]=-5000
            if i in extras:s_terms[extras[i]]=-10000
            if i in hunter_fee:
                s_terms[full[i]]=s_terms.get(full[i],0)-hunter_fee[i]
        if di in gold_day:
            q_terms[gold_day[di]]=-5000
            g_terms[gold_day[di]]=500
        for typ,v in ticket_at_end[di]:
            q_terms[v]=-ticket_price[typ]
        # Buffer starts only AFTER the first voucher purchase. It cannot
        # sacrifice any higher-priority objective, since all ticket vars may be 0.
        qrow=q_terms.copy()
        if data['tickets_enabled'] and data['ticket_reserve']:
            mi=m_index[d.strftime('%Y-%m')]
            if di==month_last_index[months[mi]]:activation=ticket_active[months[mi]]
            else:activation=ticket_active[months[mi-1]] if mi else None
            if activation is not None:qrow[activation]=-data['ticket_reserve']
        model.rule({v:c//5000 for v,c in qrow.items()},math.ceil((-data['initial_quartz']-income)/5000),np.inf)
        model.rule({v:c//5000 for v,c in s_terms.items()},math.ceil((-data['initial_silver']-hunter_available_before_today)/5000),np.inf)
        hunter_available_before_today+=hunter_awards[di]
    objectives=({j:-1 for j in full},{j:-1 for j in core},
                {j:-1 for j in extras.values()},{j:-1 for j in gold_day.values()})
    extra=[];stages=[];sol=None
    for stage,objective in enumerate(objectives):
        if objective:
            res=model.solve(objective,extra)
            if res.x is None or res.status!=0:
                raise RuntimeError(f'Giai đoạn tối ưu {stage+1} chưa chứng minh được nghiệm: {res.message}')
            sol=np.rint(res.x).astype(int)
        score=int(round(-sum(sol[j]*v for j,v in objective.items())))
        stages.append(score)
        if objective:extra.append(({j:-v for j,v in objective.items()},score,score))
    # v6.1: strict chronological Market tie-break AFTER all four protected
    # levels. A certified solution with the full MARKET_BONUS_LIMIT on the current Market already
    # proves its optimum; otherwise solve a new MILP and freeze its result.
    early_market_priority=[]
    for i,var in extras.items():
        if int(sol[var])!=max(0,MARKET_BONUS_LIMIT-weeks[i]['bonus_before']):
            res=model.solve({var:-1},extra)
            if res.x is None or res.status!=0:
                raise RuntimeError(f'Không chứng minh được ưu tiên Chợ thứ {i+1}: {res.message}')
            sol=np.rint(res.x).astype(int)
        bought=int(sol[var])
        extra.append(({var:1},bought,bought))
        early_market_priority.append(dict(event_index=i+1,date=weeks[i]['event_start'],bought=bought+weeks[i]['bonus_before'],missed=max(0,MARKET_BONUS_LIMIT-bought-weeks[i]['bonus_before'])))
    # Protect all earlier objectives and earliest-Market purchases before
    # maximizing tickets: Preparation 5K > Advanced 5K > Premium 20K.
    ticket_scores={k:0 for k in ticket_names}
    for typ in ticket_names:
        objective={by_type[typ]:-1 for by_type in ticket_month.values()}
        if objective:
            res=model.solve(objective,extra,timeout=90)
            if res.x is None or res.status!=0:
                raise RuntimeError('Không chứng minh được số vé tối ưu '+typ+': '+res.message)
            sol=np.rint(res.x).astype(int)
            value=sum(int(sol[v]) for v in objective)
            ticket_scores[typ]=value
            extra.append(({v:1 for v in objective},value,value))

    # Avoid converting surplus quartz to silver after all priority counts are fixed.
    if silver:
        res=model.solve({v:1 for v in silver.values()},extra,timeout=30)
        if res.x is not None and res.status==0:
            sol=np.rint(res.x).astype(int)
            count=sum(int(sol[v]) for v in silver.values())
            extra.append(({v:1 for v in silver.values()},count,count))
    # Optional gold-in-earlier-month tie-break is AFTER all Market positions.
    earlier={var:-(len(days)-di) for di,var in gold_day.items()}
    res=model.solve(earlier,extra,timeout=20)
    if res.x is not None and res.status==0:sol=np.rint(res.x).astype(int)
    if [sum(int(sol[j]) for j in full),sum(int(sol[j]) for j in core),
        sum(int(sol[j]) for j in extras.values()),sum(int(sol[j]) for j in gold_day.values())]!=stages:
        raise AssertionError('Thay đổi điểm ưu tiên của các cấp trên.')
    if any(int(sol[extras[row['event_index']-1]])+weeks[row['event_index']-1]['bonus_before']!=row['bought'] for row in early_market_priority):
        raise AssertionError('Thay đổi ưu tiên Chợ sớm.')
    # Recover exact daily balances of the deferred-to-deadline plan.
    daily=[];q=data['initial_quartz'];s=data['initial_silver'];g=data['initial_gold'];gold_total=0
    for di,d in enumerate(days):
        m=d.strftime('%Y-%m')
        b=monday_week.get(d)
        boss=b['reward_boss'] if b else 0
        mission=9000 if d.weekday()<6 else 0
        workshop=1176
        q+=earned[di]
        sx=int(sol[silver[di]])*5000 if di in silver else 0
        q-=sx;s+=sx
        due=weekly_at_deadline.get(di,[])
        sc=0;qc=0
        for i in due:
            core_cost=int(sol[core[i]])*5000
            bonus_cost=int(sol[extras[i]])*10000 if i in extras else 0
            sc+=core_cost+bonus_cost
            if i in hunter_fee:sc+=hunter_fee[i]*int(sol[full[i]])
        gold_times=int(sol[gold_day[di]]) if di in gold_day else 0
        q-=gold_times*5000;g+=gold_times*500;gold_total+=gold_times*500
        gc=0
        q-=qc;s-=sc;g-=gc
        ticket_day={typ:int(sol[v]) for typ,v in ticket_at_end[di]}
        voucher_cost=sum(ticket_day.get(typ,0)*ticket_price[typ] for typ in ticket_names)
        q-=voucher_cost
        if min(q,s,g)<0:raise AssertionError('Âm tài nguyên TRƯỚC thưởng nhiệm vụ Thợ săn tại '+d.isoformat())
        hunter_silver= hunter_awards[di]
        s+=hunter_silver  # Only added to the END-OF-DAY balance.
        daily.append(dict(date=d.isoformat(),month=m,weekday=d.weekday(),boss=boss,mission=mission,workshop=workshop,
            quartz_income=earned[di],hunter_silver_income=hunter_silver,
            hunter_extra_spent=sum(hunter_fee[i]*int(sol[full[i]]) for i in due if i in hunter_fee),
            silver_exchanged=sx,gold_times=gold_times,gold_gained=gold_times*500,
            event_silver=sc,event_quartz=qc,event_gold=gc,ticket_spent=voucher_cost,
            tickets_regular=ticket_day.get('regular',0),tickets_preparation=ticket_day.get('preparation',0),
            tickets_premium=ticket_day.get('premium',0),quartz_balance=q,silver_balance=s,gold_balance=g))
    # For core and bonus purchases we can shift installments earlier within
    # their own week, as long as every intermediate balance remains nonnegative.
    # This works with crossing-month weeks and preserves monthly gold quotas.
    baseline={resource:[r[resource+'_balance'] for r in daily] for resource in ('quartz','silver','gold')}
    purchases=[]
    for i,w in enumerate(weeks):
        begin=day_index[date.fromisoformat(w['first_buy_day'])];deadline=deadline_index[i]
        core_n=int(sol[core[i]]);bonus_n=int(sol[extras[i]]) if i in extras else 0
        kinds=[('Cốt lõi',5000,core_n,'silver'),
               ('Chợ bổ sung',10000,bonus_n,'silver'),
               ]
        for cat,cost,count,resource in kinds:
            for _ in range(count):
                # All possible purchase days belong to the actual opening window.
                # Auto favors Saturday when available, then earlier days.
                # The 'sunday' legacy mode means the actual final allowed day
                # (Saturday for Shooting Range, Friday for the last event).
                if data['completion_mode']=='sunday':order=[deadline]
                elif data['completion_mode']=='auto':
                    saturday=max(begin,min(deadline,(date.fromisoformat(w['date'])+timedelta(days=5)-first).days))
                    order=[saturday]+list(range(begin,saturday))+list(range(saturday+1,deadline+1))
                else:order=list(range(begin,deadline+1))
                chosen=deadline
                for di in order:
                    # Silver awarded at day-end is NOT spendable on that day.
                    if di==deadline or all((baseline[resource][k]-(hunter_awards[k] if resource=='silver' else 0))>=cost+(data['ticket_reserve'] if resource=='quartz' and data['tickets_enabled'] and int(sol[ticket_active[days[k].strftime('%Y-%m')]]) else 0) for k in range(di,deadline)):
                        chosen=di;break
                purchases.append({'date':days[chosen].isoformat(),'event_index':w['index'],
                    'event':w['event'],'category':cat,'resource':resource,'cost':cost})
                for di in range(chosen,deadline):baseline[resource][di]-=cost
    # Correct real balances from advance purchases; baseline final daily ledger.
    bought_by_day=defaultdict(list)
    for p in purchases:bought_by_day[p['date']].append(p)
    for i,r in enumerate(daily):
        r['event_silver']=sum(p['cost'] for p in bought_by_day[r['date']] if p['resource']=='silver')
        r['event_quartz']=sum(p['cost'] for p in bought_by_day[r['date']] if p['resource']=='quartz')
        r['event_gold']=sum(p['cost'] for p in bought_by_day[r['date']] if p['resource']=='gold')
        r['quartz_balance']=baseline['quartz'][i]
        r['silver_balance']=baseline['silver'][i]
        r['gold_balance']=baseline['gold'][i]
        r['hunter_extra_spent']=sum(p['cost'] for p in bought_by_day[r['date']] if p['category']=='Phí Thợ săn')
        if r['silver_balance']-r['hunter_silver_income']<0:
            raise AssertionError('Chi tiêu sử dụng trước bạc nhiệm vụ Thợ săn '+r['date'])
        if min(r['quartz_balance'],r['silver_balance'],r['gold_balance'])<0:raise AssertionError('Giao dịch sớm gây âm số dư')
    # Do not allow even a single event purchase on a forbidden weekday.
    for p in purchases:
        ev=weeks[p['event_index']-1]
        if not ev['event_start']<=p['date']<=ev['deadline']:
            raise AssertionError('Mua ngoài thời gian sự kiện: '+str(p))
        wd=date.fromisoformat(p['date']).weekday()
        if wd==0 or (ev['event']=='Trường bắn đoạt bảo' and wd==6):
            raise AssertionError('Mua vào thứ không hợp lệ: '+str(p))
    # Transactions are replayed in real order with accurate post-transaction
    # balances, rather than repeating the final balance for every same-day tx.
    transactions=[]
    q_replay=data['initial_quartz'];s_replay=data['initial_silver'];g_replay=data['initial_gold']
    for r in daily:
        d=r['date'];q_replay+=r['quartz_income']
        if r['silver_exchanged']:
            x=r['silver_exchanged'];q_replay-=x;s_replay+=x
            transactions.append(dict(date=d,moment='Sau thu nhập trong ngày',type='Đổi bạc',
                quartz_used=x,silver_used=0,silver_gained=x,gold_gained=0,gold_spent=0,
                quartz_left=q_replay,silver_left=s_replay,gold_left=g_replay))
        if r['gold_times']:
            x=r['gold_times']*5000;q_replay-=x;g_replay+=r['gold_gained']
            transactions.append(dict(date=d,moment='Trước thanh toán sự kiện',type='Mua vàng',
                quartz_used=x,silver_used=0,silver_gained=0,gold_gained=r['gold_gained'],gold_spent=0,
                gold_times=r['gold_times'],quartz_left=q_replay,silver_left=s_replay,gold_left=g_replay))
        for purchase in bought_by_day[d]:
            cost=purchase['cost'];res=purchase['resource']
            if res=='silver':s_replay-=cost
            elif res=='gold':g_replay-=cost
            else:q_replay-=cost
            transactions.append(dict(date=d,moment='Trong thời gian sự kiện',
                type=('Chi phí bổ sung Thợ săn' if purchase['category']=='Phí Thợ săn' else 'Mua '+purchase['category']),event=purchase['event'],
                quartz_used=cost if res=='quartz' else 0,
                silver_used=cost if res=='silver' else 0,
                silver_gained=0,gold_gained=0,gold_spent=cost if res=='gold' else 0,
                payment_resource=res,quartz_left=q_replay,silver_left=s_replay,gold_left=g_replay))
        for typ in ticket_names:
            count=r['tickets_'+typ]
            if count:
                cost=count*ticket_price[typ]
                q_replay-=cost
                transactions.append(dict(date=d,moment='Cuối giao dịch trong ngày',
                    type='Mua vé '+typ,event='Tiệm đá tím',ticket_type=typ,ticket_count=count,
                    quartz_used=cost,silver_used=0,silver_gained=0,gold_gained=0,gold_spent=0,
                    quartz_left=q_replay,silver_left=s_replay,gold_left=g_replay))
        if min(q_replay,s_replay,g_replay)<0:raise AssertionError('Dùng bạc nhiệm vụ chưa đến hạn '+d)
        if r['hunter_silver_income']:
            s_replay+=r['hunter_silver_income']
            transactions.append(dict(date=d,moment='Cuối ngày, sau khi hoàn thành nhiệm vụ',type='Thưởng nhiệm vụ Thợ săn',
                event='Thợ săn tiền thưởng',quartz_used=0,silver_used=0,silver_gained=r['hunter_silver_income'],
                gold_gained=0,gold_spent=0,quartz_left=q_replay,silver_left=s_replay,gold_left=g_replay))
        if q_replay!=r['quartz_balance'] or s_replay!=r['silver_balance'] or g_replay!=r['gold_balance']:
            raise AssertionError('Lệch sổ giao dịch ngày '+d)
    event_results=[]
    for i,w in enumerate(weeks):
        idxs=range(max(0,(date.fromisoformat(w['date'])-first).days),deadline_index[i]+1)
        week_rows=[daily[d] for d in idxs]
        event_purchases=[p for p in purchases if p['event_index']==w['index']]
        spent_s=sum(p['cost'] for p in event_purchases if p['resource']=='silver')
        spent_q=sum(p['cost'] for p in event_purchases if p['resource']=='quartz')
        spent_g=sum(p['cost'] for p in event_purchases if p['resource']=='gold')
        last=week_rows[-1]
        event_results.append({**w,'core_bought':int(sol[core[i]])+w['core_before'],'core_planned':int(sol[core[i]]),'core_complete':int(sol[core[i]])+w['core_before']==w['core_units'],
            'bonus_bought':int(sol[extras[i]])+w['bonus_before'] if i in extras else 0,'bonus_planned':int(sol[extras[i]]) if i in extras else 0,
            'bonus_limit':MARKET_BONUS_LIMIT if i in extras else 0,
            'market_coins':60*(date.fromisoformat(w['deadline'])-date.fromisoformat(w['event_start'])).days+60+80*(int(sol[core[i]])+w['core_before'])+100*(int(sol[extras[i]])+w['bonus_before']) if i in extras else 0,
            'bonus_missed':max(0,MARKET_BONUS_LIMIT-int(sol[extras[i]])-w['bonus_before']) if i in extras else 0,
            'bonus_reason':('Giới hạn tài nguyên/hạn mức sau khi ưu tiên sự kiện cốt lõi, tổng lượt Chợ và tổng vàng. Các Chợ sớm đã được ưu tiên trước.' if i in extras and int(sol[extras[i]])+w['bonus_before']<MARKET_BONUS_LIMIT else ''),
            'silver_spent':spent_s,'quartz_spent':spent_q,'gold_spent':spent_g,
            'hunter_silver_income':sum(r['hunter_silver_income'] for r in week_rows),
            'hunter_extra_spent':sum(p['cost'] for p in event_purchases if p['category']=='Phí Thợ săn'),
            'payment_method':'silver',
            'quartz_after_event':last['quartz_balance'],'silver_after_event':last['silver_balance'],'gold_after_event':last['gold_balance'],
            'completion_date':max((p['date'] for p in event_purchases),default=None),
            'purchase_days':len(set(p['date'] for p in event_purchases)),
            'mission_income':sum(r['mission'] for r in week_rows),
            'workshop_income':sum(r['workshop'] for r in week_rows),
            'income_total':sum(r['quartz_income'] for r in week_rows)})
    monthly=[]
    for m in months:
        rows=[r for r in daily if r['month']==m]
        evs=[e for e in event_results if e['date'][:7]==m]
        end=rows[-1]
        sx=sum(r['silver_exchanged'] for r in rows);gt=sum(r['gold_times'] for r in rows)
        monthly.append(dict(month=m,quartz_income=sum(r['quartz_income'] for r in rows),
            silver_exchanged=sx,gold_times=gt,gold_gained=gt*500,
            core_complete=sum(e['core_complete'] for e in evs),core_total=len(evs),
            market_bonus=sum(e['bonus_bought'] for e in evs),
            hunter_silver_income=sum(r['hunter_silver_income'] for r in rows),
            hunter_extra_spent=sum(r['hunter_extra_spent'] for r in rows),
            silver_spent=sum(r['event_silver'] for r in rows),quartz_spent=sum(r['event_quartz'] for r in rows),gold_spent=sum(r['event_gold'] for r in rows),
            silver_quota_left=250000-(data['silver_used_month'] if m==first.strftime('%Y-%m') else 0)-sx,
            gold_quota_left=24-(data['gold_used_month'] if m==first.strftime('%Y-%m') else 0)-gt,
            ticket_regular=sum(r['tickets_regular'] for r in rows),
            ticket_preparation=sum(r['tickets_preparation'] for r in rows),
            ticket_premium=sum(r['tickets_premium'] for r in rows),
            ticket_spent=sum(r['ticket_spent'] for r in rows),
            quartz_end=end['quartz_balance'],silver_end=end['silver_balance'],gold_end=end['gold_balance']))
    q_end=daily[-1]['quartz_balance'];s_end=daily[-1]['silver_balance']
    total_silver=sum(m['silver_exchanged'] for m in monthly)
    total_quartz_event=sum(m['quartz_spent'] for m in monthly)
    total_silver_event=sum(m['silver_spent'] for m in monthly)
    gt=sum(m['gold_times'] for m in monthly)
    gold_spent=sum(m['gold_spent'] for m in monthly)
    income_total=sum(earned)
    total_ticket_cost=sum(r['ticket_spent'] for r in daily)
    assert q_end==data['initial_quartz']+income_total-total_silver-total_quartz_event-gt*5000-total_ticket_cost
    assert s_end==data['initial_silver']+total_silver+sum(hunter_awards)-total_silver_event
    assert daily[-1]['gold_balance']==data['initial_gold']+gt*500-gold_spent
    assert all(m['silver_quota_left']>=0 and m['gold_quota_left']>=0 for m in monthly)
    active_reserve=False
    for r in daily:
        active_reserve=active_reserve or r['ticket_spent']>0
        assert not active_reserve or r['quartz_balance']>=data['ticket_reserve']
    for mi,m in enumerate(monthly):
        cp=m['ticket_preparation']+(ticket_used['preparation'] if mi==0 else 0)
        adv=m['ticket_regular']+(ticket_used['regular'] if mi==0 else 0)
        prem=m['ticket_premium']+(ticket_used['premium'] if mi==0 else 0)
        assert cp<=20 and adv<=4 and prem<=2
        assert not (m['ticket_regular'] or m['ticket_premium']) or cp==20
        assert not m['ticket_premium'] or adv==4
    assert not total_quartz_event and not gold_spent
    # Preparation is not a managed event; calendar still contains all boss weeks.
    totals=dict(initial_quartz=data['initial_quartz'],initial_silver=data['initial_silver'],
        income_quartz=income_total,quartz_total=data['initial_quartz']+income_total,
        core_complete=sum(e['core_complete'] for e in event_results),core_total=len(event_results),
        core_units_bought=sum(e['core_bought'] for e in event_results),
        core_units_max=sum(e['core_units'] for e in event_results),
        bonus_bought=sum(e['bonus_bought'] for e in event_results),bonus_max=sum(max(MARKET_BONUS_LIMIT,weeks[i]['bonus_before']) for i in extras),bonus_per_market_max=MARKET_BONUS_LIMIT,
        silver_exchanged=total_silver,hunter_silver_income=sum(hunter_awards),
        hunter_extra_spent=sum(r['hunter_extra_spent'] for r in daily),
        hunter_silver_net=sum(hunter_awards)-sum(r['hunter_extra_spent'] for r in daily),
        gold_times=gt,gold_gained=gt*500,gold_spent=gold_spent,initial_gold=data['initial_gold'],gold_end=daily[-1]['gold_balance'],
        tickets_regular=sum(r['tickets_regular'] for r in daily),tickets_preparation=sum(r['tickets_preparation'] for r in daily),
        tickets_premium=sum(r['tickets_premium'] for r in daily),ticket_spent=total_ticket_cost,ticket_reserve=data['ticket_reserve'],
        quartz_event_spent=total_quartz_event,silver_event_spent=total_silver_event,
        quartz_end=q_end,silver_end=s_end,
        note='Bạc thưởng nhiệm vụ Thợ săn ghi nhận cuối ngày, chỉ dùng từ ngày kế tiếp; không tính vào hạn mức đổi bạc.')
    return {'early_market_priority':early_market_priority, 'priority_rule':'core > market (7) > gold > early markets > Preparation 20/month > Advanced > Premium > scheduling','calendar':all_weeks,'input':{k:v for k,v in data.items() if k not in ('boss_entries','_start','_end','_start_week','_start_event_index')},'period':{'start':data['start_date'],'end':data['end_date'],'days':len(days),'snapshot':'start_of_day'},'boss_entries':data['boss_entries'],
        'totals':totals,'events':event_results,'months':monthly,'transactions':transactions,
        'transaction_days':group_transactions(transactions,daily),
        'purchases':purchases,'checkpoints':daily,'daily':daily,'stages':stages,'ticket_stages':ticket_scores,'months_count':len(months)}


if __name__=='__main__':
    import sys,time
    start=__import__('time').time()
    raw=json.loads(open(sys.argv[1],encoding='utf8').read()) if len(sys.argv)>1 else {}
    out=optimize(raw)
    print(json.dumps({'totals':out['totals'],'months':out['months'],'stages':out['stages'],'seconds':round(__import__('time').time()-start,2)},ensure_ascii=False,indent=2))
