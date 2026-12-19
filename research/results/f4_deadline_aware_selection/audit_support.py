from pathlib import Path
T = Path('D:/LA/experiments/training')
CAMPAIGNS = {'r04':T/'F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04',
             'adaptive':T/'f4_adaptive_multi_scenario'}
def run_path(method, case):
    return CAMPAIGNS[method]/(case+'_adaptive' if method=='adaptive' else case)
