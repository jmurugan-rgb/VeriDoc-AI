"""Offline routing tests. No API key or network needed."""
import unittest
from unittest.mock import Mock
from hybrid import run_hybrid

BANK_TEXT = """Account Holder: Alex Johnson
Statement Period: December 2026
Opening Balance: $2000
Salary Deposit: $3800
Rent Payment: $1200
Groceries: $350
Utilities: $150
Closing Balance: $4100"""
SALARY = """Employee Name: Alex Johnson
Pay Period: December 2026
Monthly Net Salary: $5000"""


class HybridTests(unittest.TestCase):
    def run_pair(self, bank=BANK_TEXT, salary=SALARY, consent=True, cloud=None):
        self.cloud = cloud or Mock(side_effect=lambda file, labels: [BANK_TEXT, SALARY][file])
        return run_hybrid([0,1], consent, lambda i: [bank,salary][i], self.cloud)

    def test_clean_gap_stays_local(self):
        r = self.run_pair()
        self.cloud.assert_not_called()
        self.assertEqual(r["gap"],1200)

    def test_no_consent(self):
        r = self.run_pair("", "", False)
        self.cloud.assert_not_called()
        self.assertEqual(len(r["missing"]),11)

    def test_only_bank(self):
        r = self.run_pair("")
        self.assertEqual([c.args[0] for c in self.cloud.call_args_list],[0])
        self.assertEqual(r["gap"],1200)

    def test_only_certificate(self):
        r = self.run_pair(salary="")
        self.assertEqual([c.args[0] for c in self.cloud.call_args_list],[1])
        self.assertEqual(r["gap"],1200)

    def test_both(self):
        r = self.run_pair("", "")
        self.assertEqual(self.cloud.call_count,2)
        self.assertFalse(r["missing"])

    def test_mismatch_kept(self):
        r = self.run_pair(salary=SALARY.replace("Alex","Ali"))
        self.assertEqual(self.cloud.call_count,2)
        self.assertTrue(r["conflicts"])
        self.assertFalse(r["checks"]["Name"])
        self.assertIsNone(r["gap"])

    def test_balance(self):
        r = self.run_pair(BANK_TEXT.replace("4100","4000"))
        self.assertEqual(self.cloud.call_count,1)
        self.assertEqual(r["balance_gap"],100)

    def test_api_error(self):
        r = self.run_pair("",cloud=Mock(side_effect=TimeoutError()))
        self.assertIn("TimeoutError",r["routes"][0]["status"])
        self.assertEqual(r["fields"]["Monthly Net Salary"],5000)

    def test_worse_candidate(self):
        r = self.run_pair(BANK_TEXT.replace("Utilities","???"),cloud=Mock(return_value="Utilities: $150"))
        self.assertEqual(r["routes"][0]["engine"],"Local")
        self.assertEqual(r["gap"],1200)


if __name__ == "__main__":
    unittest.main()
