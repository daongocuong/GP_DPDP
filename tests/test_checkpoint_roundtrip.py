from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dvrpsim"))

import round_a_runner as runner


class CheckpointRoundTripTests(unittest.TestCase):
    def test_checkpoint_roundtrip_and_sqlite_integrity(self):
        with tempfile.TemporaryDirectory(prefix="gp_dpdp_checkpoint_test_") as tmp:
            root = Path(tmp)
            old_out = runner.OUT
            runner.OUT = root
            db = runner.open_db(root / "ledger.sqlite")
            payload = {
                "run_id": "synthetic_checkpoint_test",
                "feature_set": "F4",
                "gp_seed": 42,
                "next_generation": 1,
                "population": [{"S": "x1", "R": "r1"}, {"S": "x2", "R": "r2"}],
                "rng_state": [3, [1, 2, 3], None],
            }
            try:
                runner.sqlite_set_checkpoint(db, payload)
                runner.save_run_checkpoint(db, payload)
                db.commit()
                self.assertEqual(runner.sqlite_get_checkpoint(db), payload)
                self.assertEqual(runner.checkpoint_for(db, payload["run_id"]), payload)
                self.assertTrue((root / "checkpoint.json").is_file())
                self.assertTrue((root / "checkpoint_synthetic_checkpoint_test.json").is_file())
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                db.close()
                runner.OUT = old_out


if __name__ == "__main__":
    unittest.main()
