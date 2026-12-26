"""Checks on synthetic, anonymous outcomes. Run python tests/test_pilot.py from the repository."""
import sys,math,unittest,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'research'
if not src.is_dir():src=ROOT.parent/'scripts'
sys.path.insert(0,str(src))
from pilot_analysis import analyse,example
from pilot import month,break_even

class Pilot(unittest.TestCase):
    def test_return(self):
        r=analyse(example(),draws=1499)
        self.assertAlmostEqual(r['effect_myr_per_assigned'],.032)
        self.assertEqual(r['pawstamp']['net_after_fixed_sen'],40000)
        self.assertAlmostEqual(r['pawstamp']['variance_sen2'],statistics.variance([1840]*24+[0]*975+[-160]))
        self.assertTrue(r['approx_95pct_interval_myr'][0]<0<r['approx_95pct_interval_myr'][1])
        self.assertIn('Sparse',r['notes'][-1])
    def test_zero(self):
        d={k:dict(assigned=50,fixed_sen=i*4000,histogram=[[0,50]]) for i,k in enumerate(['ordinary','pawstamp'])}
        r=analyse(d,draws=999)
        self.assertEqual(r['permutation_p_two_sided_before_fixed'],1)
        self.assertIsNone(r['approx_95pct_interval_myr'])
        self.assertEqual(r['effect_myr_per_assigned'],-.8)
    def test_reject(self):
        for bad in [dict(assigned=999),dict(histogram=[[0,980],[1840,10],[1840,10]]),
                    dict(email='unknown'),dict(fixed_sen=1.5),dict(fixed_sen=True),
                    dict(histogram=[[0,1],[1840,2]])]:
            d=example()
            d['ordinary'].update(bad)
            with self.assertRaises(ValueError):analyse(d,draws=999)
    def test_exact_small(self):
        # 2 of 20 equal-sized partitions put the three nonzero gifts together.
        d={k:dict(assigned=3,fixed_sen=0,histogram=[[i*1840,3]]) for i,k in enumerate(['ordinary','pawstamp'])}
        r=analyse(d)
        self.assertAlmostEqual(r['permutation_p_two_sided_before_fixed'],.1,delta=.012)
        for k in d:d[k]['fixed_sen']=8000
        self.assertEqual(r['permutation_p_two_sided_before_fixed'],analyse(d)['permutation_p_two_sided_before_fixed'])
    def test_incremental(self):
        usual=month(ops=0)['after_costs']
        self.assertEqual(usual,368)
        self.assertEqual(break_even(),3)
        self.assertLess(month(payments=22)['after_costs'],usual)
        self.assertGreater(month(payments=23)['after_costs'],usual)
        self.assertEqual(month(payments=25,refunds=1)['after_costs'],400)

if __name__=='__main__':unittest.main()
