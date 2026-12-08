"""v7.3 regression: verified boss ladder and Hunter task/fee calendar."""
import sys, unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'reference'),str(Path(__file__).resolve().parents[1]/'app/src/main/python')]
from optimizer_dynamic import optimize, validated, get_weeks, boss_reward
from excel_export import make_excel
from csv_export_mobile import make_export

class HunterV73(unittest.TestCase):
    def cfg(self, **kw):
        d=dict(start_date='2026-11-16',end_date='2026-11-22',start_event='Thợ săn tiền thưởng',
               hunter_cycle_start=1,initial_quartz=100000,initial_silver=150000,
               initial_gold=0,silver_used_month=0,gold_used_month=24,damage_g=6.12)
        d.update(kw);return d

    def test_boss_edges(self):
        for damage, stones in [(0,0),(1.199999,0),(1.2,0),(1.207999,0),(1.208,60),(1.999999,5940),(2,6000),(5,12000),(6.12,15000),(7.2,18000),(14,24000),(24.5,30000)]:
            self.assertEqual(boss_reward(damage),stones,(damage,stones))
        with self.assertRaises(ValueError):boss_reward(24.51)
    def test_hunter_all_six_days_no_quota_consumed(self):
        r=optimize(self.cfg())
        self.assertEqual(r['totals']['hunter_silver_income'],30000)
        self.assertEqual(r['totals']['hunter_extra_spent'],0)
        self.assertEqual(r['totals']['silver_exchanged'],0)
        self.assertEqual(r['totals']['silver_end'],150000) # 150k+30k-30k
        self.assertEqual([x['hunter_silver_income'] for x in r['daily']],[0]+[5000]*6)
        self.assertEqual(r['months'][0]['silver_quota_left'],250000)
        self.assertEqual(sum(x['silver_gained'] for x in r['transactions'] if x['type']=='Thưởng nhiệm vụ Thợ săn'),30000)
        self.assertGreater(len(make_excel(r)),3000)
        self.assertGreater(len(make_export(r)),400)
    def test_fee_four_five_and_not_early(self):
        for position in (4,5):
            r=optimize(self.cfg(hunter_cycle_start=position))
            self.assertEqual(r['totals']['hunter_extra_spent'],40000)
            self.assertEqual(r['totals']['silver_end'],110000)
            fee=[p for p in r['purchases'] if p['category']=='Phí Thợ săn']
            self.assertEqual(len(fee),1)
            self.assertTrue('2026-11-17'<=fee[0]['date']<='2026-11-22')
            self.assertTrue(all(x['silver_balance']>=x['hunter_silver_income'] for x in r['daily']))
        for position in (1,2,3):
            self.assertEqual(optimize(self.cfg(hunter_cycle_start=position))['totals']['hunter_extra_spent'],0)
    def test_early_snapshot_one_hunter_day(self):
        r=optimize(self.cfg(start_date='2026-11-22',initial_silver=30000,hunter_cycle_start=4,
                            ongoing_core_bought=0,ongoing_hunter_extra_paid=False))
        self.assertEqual(r['totals']['hunter_silver_income'],5000)
        self.assertEqual(r['daily'][0]['hunter_silver_income'],5000)
        self.assertEqual(r['daily'][0]['silver_balance']-5000+r['daily'][0]['event_silver'],30000+r['daily'][0]['silver_exchanged'])
    def test_no_spending_same_day_mission(self):
        r=optimize(self.cfg(initial_quartz=0,initial_silver=0,silver_used_month=250000,hunter_cycle_start=1))
        self.assertEqual(r['totals']['silver_exchanged'],0)
        self.assertFalse(r['events'][0]['core_complete'])
        self.assertLessEqual(r['events'][0]['core_bought'],5) # Sunday award arrives after last purchase
        self.assertEqual(r['totals']['hunter_silver_income'],30000)
        self.assertEqual(r['totals']['silver_end'],30000-5000*r['events'][0]['core_bought'])
    def test_skipped_task_day_and_disabled_missions(self):
        r=optimize(self.cfg(hunter_missed_dates=['2026-11-18','2026-11-18']))
        self.assertEqual(r['totals']['hunter_silver_income'],25000)
        r=optimize(self.cfg(hunter_mission_mode='none'))
        self.assertEqual(r['totals']['hunter_silver_income'],0)
    def test_paid_fee_before_snapshot_is_not_charged_twice(self):
        r=optimize(self.cfg(start_date='2026-11-19',hunter_cycle_start=4,ongoing_core_bought=2,
                            ongoing_hunter_extra_paid=True,initial_silver=150000))
        self.assertTrue(r['events'][0]['core_complete'])
        self.assertEqual(r['totals']['hunter_extra_spent'],0)
        self.assertEqual(r['totals']['hunter_silver_income'],20000)
    def test_5_hunter_event_positions_cycle(self):
        d=validated(self.cfg(end_date='2027-04-11',hunter_cycle_start=4))
        hunters=[w for w in get_weeks(d)[0] if w['event']=='Thợ săn tiền thưởng']
        self.assertEqual([w['hunter_cycle_index'] for w in hunters[:5]],[4,5,1,2,3])
        self.assertEqual([w['hunter_extra_required'] for w in hunters[:5]],[True,True,False,False,False])
    def test_reject_invalid_cycle(self):
        for n in (0,6):
            with self.assertRaises(ValueError):validated(self.cfg(hunter_cycle_start=n))
        with self.assertRaises(ValueError):validated(self.cfg(ongoing_hunter_extra_paid=True,hunter_cycle_start=1,start_date='2026-11-19'))

if __name__=='__main__':unittest.main()
