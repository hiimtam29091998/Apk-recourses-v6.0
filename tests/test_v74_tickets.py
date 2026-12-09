"""Version 7.4: quota protected ticket optimization and Hunter optional-charge removal."""
import unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'reference'),str(ROOT/'app/src/main/python')]
from optimizer_dynamic import optimize,boss_reward,validated
from csv_export_mobile import make_export
from excel_export import make_excel

class TicketTests(unittest.TestCase):
 def cfg(self,**kwargs):
  d=dict(start_date='2027-01-01',end_date='2027-01-31',start_event='Chợ lấp lánh',
         initial_quartz=200000,initial_silver=100000,damage_g=6.12,
         silver_used_month=0,gold_used_month=0,ticket_reserve=25000)
  d.update(kwargs);return d
 def test_max_ticket_counts_and_reserve(self):
  r=optimize(self.cfg());t=r['totals']
  self.assertEqual((t['tickets_regular'],t['tickets_preparation'],t['tickets_premium']),(4,18,2))
  self.assertEqual(t['ticket_spent'],150000)
  self.assertGreaterEqual(min(d['quartz_balance'] for d in r['daily'] if d['date']>='2027-01-31'),25000)
  self.assertEqual(t['hunter_extra_spent'],0)
  self.assertTrue(all(d['quartz_balance']>=0 for d in r['daily']))
  self.assertTrue(any(tx['type'].startswith('Mua vé ') for tx in r['transactions']))
  self.assertGreater(len(make_excel(r)),3000)
  self.assertGreater(len(make_export(r)),1000)
 def test_disable_ticket_does_not_change_core_gold_market(self):
  a=optimize(self.cfg());b=optimize(self.cfg(tickets_enabled=False))
  self.assertEqual(a['stages'],b['stages'])
  self.assertEqual((b['totals']['tickets_regular'],b['totals']['tickets_preparation'],b['totals']['tickets_premium']),(0,0,0))
 def test_used_quota_respected(self):
  r=optimize(self.cfg(ticket_regular_used_month=3,ticket_cp_used_month=19,ticket_premium_used_month=2))
  self.assertEqual((r['totals']['tickets_regular'],r['totals']['tickets_preparation'],r['totals']['tickets_premium']),(1,1,0))
 def test_reserve_50k(self):
  r=optimize(self.cfg(ticket_reserve=50000))
  self.assertGreaterEqual(r['totals']['quartz_end'],50000)
  self.assertEqual(r['totals']['tickets_regular'],4)
 def test_hunter_4_5_still_core_complete(self):
  for pos in (4,5):
   cfg=dict(start_date='2026-11-16',end_date='2026-11-22',start_event='Thợ săn tiền thưởng',hunter_cycle_start=pos,
       initial_quartz=100000,initial_silver=150000,gold_used_month=24,damage_g=6.12)
   r=optimize(cfg)
   self.assertEqual(r['totals']['hunter_extra_spent'],0)
   self.assertEqual(r['totals']['hunter_silver_income'],30000)
   self.assertTrue(r['events'][0]['core_complete'])
   self.assertEqual(r['totals']['silver_end'],150000)
 def test_legacy_paid_hunter_fee_ignored(self):
  c=self.cfg(start_date='2026-11-19',end_date='2026-11-22',start_event='Thợ săn tiền thưởng',hunter_cycle_start=4,
        ongoing_hunter_extra_paid=True,ongoing_core_bought=2,initial_silver=150000)
  r=optimize(c)
  self.assertEqual(r['totals']['hunter_extra_spent'],0)
 def test_month_limit_rejection(self):
  for key,val in [('ticket_regular_used_month',5),('ticket_cp_used_month',21),('ticket_premium_used_month',3),('ticket_reserve',10000)]:
   with self.assertRaises(ValueError):validated(self.cfg(**{key:val}))
 def test_boss_reward_unchanged(self):
  self.assertEqual(boss_reward(6.12),15000)
  self.assertEqual(boss_reward(2),6000)

if __name__=='__main__':unittest.main()
