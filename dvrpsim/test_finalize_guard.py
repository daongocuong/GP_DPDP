import sqlite3
import unittest
from finalize_guard import check

class FinalizeGuardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''CREATE TABLE runs(run_id,status,next_generation);
        CREATE TABLE positions(run_id,generation,position,eval_key);
        CREATE TABLE evaluations(eval_key,context_hash,result_z);
        CREATE TABLE rollout_calls(run_id,eval_key,status);''')
        self.db.execute("INSERT INTO runs VALUES('r','COMPLETE',1)")
        self.db.execute("INSERT INTO positions VALUES('r',0,0,'k')")
        self.db.execute("INSERT INTO evaluations VALUES('k','ctx',X'01')")

    def test_recovered_failure(self):
        self.db.execute("INSERT INTO rollout_calls VALUES('r','k','FAIL')")
        self.assertEqual(check(self.db,'r','ctx',1,1)['historical_failures'],1)

    def test_unresolved_failure(self):
        self.db.execute("INSERT INTO rollout_calls VALUES('r','bad','FAIL')")
        with self.assertRaisesRegex(RuntimeError,'unresolved'): check(self.db,'r','ctx',1,1)

    def test_missing_position(self):
        with self.assertRaisesRegex(RuntimeError,'Position'): check(self.db,'r','ctx',1,2)

    def test_wrong_context(self):
        with self.assertRaisesRegex(RuntimeError,'context'): check(self.db,'r','other',1,1)

    def test_missing_audit_payload(self):
        self.db.execute("UPDATE evaluations SET result_z=NULL")
        with self.assertRaisesRegex(RuntimeError,'Evaluation'): check(self.db,'r','ctx',1,1)

if __name__ == '__main__': unittest.main()
