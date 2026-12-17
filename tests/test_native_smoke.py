from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dvrpsim"
sys.path.insert(0, str(SOURCE))

import f4batch
import fast_forecast
import native_manifest


class NativeBackendSmokeTests(unittest.TestCase):
    def test_manifest_import_and_small_candidate_batch(self):
        manifest = native_manifest.verify()
        self.assertEqual(Path(f4batch.__file__).resolve().parent, SOURCE.resolve())
        self.assertEqual(Path(fast_forecast.__file__).resolve().parent, SOURCE.resolve())

        rows, ids = fast_forecast.compact([], [], [], 0.0, [], {})
        self.assertEqual((rows, ids), ([], []))

        graph = f4batch.Graph([1], [0.0], [0.0])
        nodes = [(0, 0.0, 0.0, []), (0, 0.0, 1.0, []), (0, 1.0, 0.0, [0])]
        starts = [(4, -1, 0.0, 0.0, 0.0, 0, 0.0, 0.0, 0.0, 0)]
        orders = [(100000.0, -1.0, -1.0, 0.0)]
        result = graph.batch(0.0, 1.0, nodes, starts, [[]], orders, [(-1, 0.0)], 0.0, 0.0, 1, 2)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 9)
        self.assertGreaterEqual(result[1], 1)
        self.assertEqual(set(manifest["binary_hashes"]), {
            "f4batch.cp313-win_amd64.pyd", "fast_forecast.cp313-win_amd64.pyd"
        })


if __name__ == "__main__":
    unittest.main()
