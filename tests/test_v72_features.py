"""v7.2 final feature checks: event synchronization, exclusive payment, stock integrity."""
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'reference'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'app/src/main/python'))
from optimizer_dynamic import validated, get_weeks, optimize, boss_reward
from excel_export import make_excel
from csv_export_mobile import make_export

class V72Features(unittest.TestCase):
    def base(self, **kwargs):
        d={'start_date':'2026-11-22','end_date':'2026-11-22',
           'start_event':'Chuẩn bị toàn diện','initial_quartz':0,
           'initial_silver':0,'initial_gold':0,'gold_used_month':24,
           'silver_used_month':250000,'damage_g':6.12}
        d.update(kwargs)
        return d
    def test_all_four_start_events(self):
        names=['Chợ lấp lánh','Trường bắn đoạt bảo','Chuẩn bị toàn diện','Thợ săn tiền thưởng']
        for name in names:
            d=validated({'start_date':'2026-11-16','end_date':'2026-12-13','start_event':name})
            events=[w['event'] for w in get_weeks(d)[0]]
            order=['Trường bắn đoạt bảo','Chuẩn bị toàn diện','Thợ săn tiền thưởng','Chợ lấp lánh']
            ix=order.index(name)
            self.assertEqual(events,[order[(ix+i)%4] for i in range(4)])
    def test_gold_bundle(self):
        r=optimize(self.base(initial_gold=1000))
        self.assertEqual(r['stages'][:2],[1,2])
        self.assertEqual(r['totals']['gold_spent'],1000)
        self.assertEqual(r['totals']['gold_end'],0)
        self.assertEqual(r['events'][0]['payment_method'],'gold')
        self.assertEqual([p['resource'] for p in r['purchases']],['gold','gold'])
        self.assertEqual(r['transactions'][-1]['gold_left'],0)
    def test_existing_one_gold(self):
        r=optimize(self.base(initial_gold=500,ongoing_core_bought=1,ongoing_core_payment='gold'))
        self.assertTrue(r['events'][0]['core_complete'])
        self.assertEqual(r['totals']['gold_spent'],500)
        self.assertEqual(len(r['purchases']),1)
        self.assertEqual(r['purchases'][0]['resource'],'gold')
        self.assertEqual(r['events'][0]['core_bought'],2)
    def test_existing_one_quartz(self):
        r=optimize(self.base(initial_quartz=7000,ongoing_core_bought=1,ongoing_core_payment='quartz'))
        self.assertTrue(r['events'][0]['core_complete'])
        self.assertEqual(r['totals']['gold_spent'],0)
        self.assertEqual(r['totals']['quartz_event_spent'],5000)
        self.assertEqual(r['purchases'][0]['resource'],'quartz')
    def test_refuse_undocumented_payment(self):
        with self.assertRaises(ValueError):validated(self.base(ongoing_core_bought=1))
        with self.assertRaises(ValueError):validated(self.base(ongoing_core_payment='gold'))
        with self.assertRaises(ValueError):validated(self.base(ongoing_core_bought=1,ongoing_core_payment='mixed'))
    def test_no_mix_and_balances(self):
        d={'start_date':'2026-11-16','end_date':'2026-12-13','start_event':'Chuẩn bị toàn diện',
            'initial_quartz':500000,'initial_gold':5000,'initial_silver':100000,'damage_g':6.12}
        r=optimize(d)
        for e in r['events']:
            if e['kind']=='quartz':self.assertFalse(e['gold_spent'] and e['quartz_spent'])
        self.assertEqual(r['totals']['initial_gold']+r['totals']['gold_gained']-r['totals']['gold_spent'],r['totals']['gold_end'])
        self.assertTrue(all(min(x['gold_balance'],x['silver_balance'],x['quartz_balance'])>=0 for x in r['daily']))
        self.assertTrue(all(m['gold_quota_left']>=0 and m['silver_quota_left']>=0 for m in r['months']))
        self.assertEqual(r['totals']['bonus_per_market_max'],12)
        self.assertEqual(r['totals']['core_complete'],r['totals']['core_total'])
        self.assertGreater(len(make_excel(r)),2000)
        self.assertGreater(len(make_export(r)),500)
    def test_boss_real_data(self):
        self.assertEqual(boss_reward(6.12),15000)
        self.assertEqual(boss_reward(2),6000)
        self.assertEqual(boss_reward(5),12000)
        self.assertEqual(boss_reward(24.5),30000)
    def test_gold_exchange_before_paying(self):
        d=self.base(initial_quartz=6000,initial_gold=0,gold_used_month=23)
        r=optimize(d)
        # If the solver uses gold for the event, it must be purchased first.
        for day in r['daily']:
            self.assertGreaterEqual(day['gold_balance'],0)
        for idx,tx in enumerate(r['transactions']):
            self.assertGreaterEqual(tx['gold_left'],0)
        self.assertEqual(r['totals']['gold_end'],r['totals']['initial_gold']+r['totals']['gold_gained']-r['totals']['gold_spent'])

if __name__=='__main__': unittest.main()
