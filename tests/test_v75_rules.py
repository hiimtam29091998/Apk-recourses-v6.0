"""v7.5 acceptance and regression tests (SciPy reference, export schema)."""
import json,sys,unittest
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'reference').exists():
    sys.path[:0]=[str(ROOT/'reference'),str(ROOT/'app/src/main/python')]
    from optimizer_dynamic import optimize,validated,boss_reward
else:
    sys.path.insert(0,str(ROOT))
    from optimizer import optimize,validated,boss_reward
from excel_export import make_excel
from csv_export_mobile import make_export

class V75(unittest.TestCase):
    def cfg(self,**overrides):
        data=dict(start_date='2027-01-04',end_date='2027-01-31',start_event='Chợ lấp lánh',
                  initial_quartz=300000,initial_silver=100000,initial_gold=1000,damage_g=6.12,
                  gold_used_month=24,silver_used_month=0,ticket_reserve=25000)
        data.update(overrides);return data
    def verify(self,r):
        i=r['input']
        self.assertTrue(all(d['quartz_balance']>=0 and d['gold_balance']>=0 and d['silver_balance']>=d['hunter_silver_income'] for d in r['daily']))
        self.assertEqual(r['totals']['gold_spent'],0);self.assertEqual(r['totals']['quartz_event_spent'],0)
        self.assertFalse(any(e['event']=='Chuẩn bị toàn diện' for e in r['events']))
        self.assertFalse(any(p['event']=='Chuẩn bị toàn diện' for p in r['purchases']))
        self.assertTrue(all(m['silver_quota_left']>=0 and m['gold_quota_left']>=0 for m in r['months']))
        for j,m in enumerate(r['months']):
            cp=m['ticket_preparation']+(i['ticket_cp_used_month'] if not j else 0)
            adv=m['ticket_regular']+(i['ticket_regular_used_month'] if not j else 0)
            prem=m['ticket_premium']+(i['ticket_premium_used_month'] if not j else 0)
            self.assertLessEqual(cp,20);self.assertLessEqual(adv,4);self.assertLessEqual(prem,2)
            if m['ticket_regular'] or m['ticket_premium']:self.assertEqual(cp,20)
            if m['ticket_premium']:self.assertEqual(adv,4)
        return r
    def test_rich_full_quota(self):
        r=self.verify(optimize(self.cfg()))
        t=r['totals'];self.assertEqual((t['tickets_preparation'],t['tickets_regular'],t['tickets_premium']),(20,4,2))
        self.assertEqual(t['ticket_spent'],160000)
        self.assertEqual((t['core_complete'],t['core_total']),(3,3))
        self.assertEqual(t['bonus_bought'],7)
        self.assertEqual(len(r['calendar']),4)
        m=next(e for e in r['events'] if e['event']=='Chợ lấp lánh')
        self.assertEqual((m['market_coins'],m['silver_spent']),(1540,100000))
        for lang in ['vi','en','zh-Hant','ja']:
            r['report_language']=lang
            with ZipFile(BytesIO(make_excel(r))) as z:self.assertIn('xl/workbook.xml',z.namelist())
            with ZipFile(BytesIO(make_export(r))) as z:
                self.assertEqual(len(z.read('03_Boss.csv').decode('utf-8-sig').splitlines()),5)
    def test_cp_blocks_bp(self):
        r=self.verify(optimize(self.cfg(start_date='2027-01-04',end_date='2027-01-04',start_event='Chuẩn bị toàn diện',
                                      initial_quartz=50000,damage_g=0,ticket_reserve=0)))
        self.assertEqual(r['totals']['tickets_preparation'],12) # 50k + 10,176 = 12 vouchers
        self.assertEqual((r['totals']['tickets_regular'],r['totals']['tickets_premium']),(0,0))
    def test_already_used_and_reset(self):
        r=self.verify(optimize(self.cfg(start_date='2027-01-29',end_date='2027-02-01',start_event='Chuẩn bị toàn diện',
                       initial_quartz=500000,ticket_cp_used_month=19,ticket_regular_used_month=3,ticket_premium_used_month=1)))
        self.assertEqual([r['months'][0][k] for k in ('ticket_preparation','ticket_regular','ticket_premium')],[1,1,1])
        self.assertEqual([r['months'][1][k] for k in ('ticket_preparation','ticket_regular','ticket_premium')],[20,4,2])
    def test_legacy_cp_and_market(self):
        r=self.verify(optimize(self.cfg(start_date='2027-01-07',end_date='2027-01-10',ongoing_core_bought=6,ongoing_bonus_bought=10)))
        self.assertEqual(r['events'][0]['bonus_planned'],0)
        self.assertEqual(r['events'][0]['bonus_bought'],10)
        self.assertEqual(r['events'][0]['bonus_missed'],0)
        r=self.verify(optimize(self.cfg(start_date='2027-01-07',end_date='2027-01-10',start_event='Chuẩn bị toàn diện',ongoing_core_bought=1,ongoing_core_payment='gold')))
        self.assertEqual(r['totals']['core_total'],0)
    def test_hunter_award_and_boss(self):
        r=self.verify(optimize(self.cfg(start_date='2027-01-04',end_date='2027-01-10',start_event='Thợ săn tiền thưởng',hunter_cycle_start=5,initial_silver=150000)))
        self.assertEqual(r['totals']['hunter_silver_income'],30000)
        self.assertEqual(r['totals']['hunter_extra_spent'],0)
        self.assertEqual(boss_reward(1.2),0);self.assertEqual(boss_reward(2),6000);self.assertEqual(boss_reward(6.12),15000)
    def test_reserve_disabled_and_gold_priority(self):
        c=self.cfg(gold_used_month=0)
        a=self.verify(optimize(c));b=self.verify(optimize({**c,'tickets_enabled':False}))
        self.assertEqual(a['stages'],b['stages'])
        self.assertEqual(b['totals']['ticket_spent'],0)
        self.assertEqual(a['totals']['gold_times'],24)
        first=False
        for x in a['daily']:
            first=first or bool(x['ticket_spent'])
            if first:self.assertGreaterEqual(x['quartz_balance'],25000)
    def test_invalid_inputs(self):
        for key,val in [('ticket_cp_used_month',21),('ticket_regular_used_month',5),('ticket_premium_used_month',3)]:
            with self.assertRaises(ValueError):validated(self.cfg(**{key:val}))

if __name__=='__main__':unittest.main()
