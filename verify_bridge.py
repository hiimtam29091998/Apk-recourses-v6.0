"""Standalone v7.1.1 Android export / JS boss contract, no Android SDK needed.

HiGHS MILP now runs in JavaScript/WASM. Chaquopy exports reports only.
"""
from __future__ import annotations
import base64
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'reference'))
sys.path.insert(0, str(ROOT / 'app/src/main/python'))
from optimizer_dynamic import optimize, boss_reward
from android_bridge import excel_base64_result, csv_base64_result

class BridgeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = optimize({'start_date':'2026-11-16','end_date':'2026-11-22','damage_g':6.12})
        cls.sample_json = json.dumps(cls.sample,ensure_ascii=False)

    def test_verified_boss(self):
        self.assertEqual(boss_reward(6.12),15000)
        self.assertEqual(self.sample['events'][0]['reward_boss'],15000)

    def test_excel_export(self):
        data=base64.b64decode(excel_base64_result(self.sample_json,'Sample'))
        self.assertTrue(data.startswith(b'PK'))

    def test_csv_export(self):
        data=base64.b64decode(csv_base64_result(self.sample_json,'Sample'))
        self.assertTrue(data.startswith(b'PK'))

    def test_js_python_boss_parity(self):
        proc=subprocess.run(['node',str(ROOT/'tests/test_boss_milestones.js')],
             capture_output=True,text=True,timeout=20,check=True)
        self.assertIn('PASS 20 boss milestones',proc.stdout)

if __name__ == '__main__':
    unittest.main(verbosity=2)
