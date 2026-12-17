import unittest
import gp_dpdp


class PackageNamespaceTests(unittest.TestCase):
    def test_project_metadata(self):
        self.assertEqual(gp_dpdp.__title__, "GP-DPDP")
        self.assertTrue(gp_dpdp.__version__)


if __name__ == "__main__":
    unittest.main()
