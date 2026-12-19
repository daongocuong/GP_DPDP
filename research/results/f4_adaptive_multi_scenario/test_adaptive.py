import random
import unittest
from decimal import Decimal
from adaptive import shortlist, elites, mean_rank

class AdaptiveTests(unittest.TestCase):
    def test_cutoff_dedup_cap_and_determinism(self):
        pairs=[((f"{i:02}", "R"),Decimal(1 if i < 8 else 2)) for i in range(19)]
        expected=[h for h,_ in pairs[:15]]
        pairs.extend(pairs[:8])
        random.Random(42).shuffle(pairs)
        self.assertEqual(shortlist(pairs),expected)

    def test_no_fill_above_cutoff(self):
        pairs=[((str(i),"R"),Decimal(i)) for i in range(20)]
        self.assertEqual(len(shortlist(pairs)),10)

    def test_elite_and_champion_ignore_j0_only(self):
        def record(h,j0,avg):
            result={} if avg is None else dict(scenarios=[0,1,2],fitness_mean_J=str(avg),fitness_mean_delay_seconds="0")
            return dict(hashes=(h,"R"),J=Decimal(j0),result=result,info=dict(total_nodes=3))
        a,b,c=record("A",0,None),record("B",1,9),record("C",2,5)
        self.assertEqual(elites([a,b,c,b]),[c,b])
        self.assertLess(mean_rank(c),mean_rank(b))

if __name__=="__main__":
    unittest.main(verbosity=2)

