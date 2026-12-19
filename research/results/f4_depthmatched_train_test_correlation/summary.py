import csv, math, statistics
from pathlib import Path
p=Path(__file__).resolve().parent
def read(n):
 with (p/n).open(newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def pearson(a,b):
 ma=statistics.mean(a);mb=statistics.mean(b)
 da=[x-ma for x in a];db=[y-mb for y in b]
 den=math.sqrt(sum(x*x for x in da)*sum(y*y for y in db))
 return sum(x*y for x,y in zip(da,db))/den if den else None
def write(n,rs):
 with (p/n).open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,list(rs[0]));w.writeheader();w.writerows(rs)
r=read("run_metrics.csv");c=read("correlations.csv");h=read("champion_selection_hits.csv");t=read("top5_run_summary.csv")
cell=[float(x["spearman"]) for x in c if x["scope"]=="instance_mutation"]
desc=[
 {"measure":"run_pairs","value":len(r),"unit":"count"},
 {"measure":"train_delay_nonzero_runs","value":sum(float(x["train_delay_seconds"])>0 for x in r),"unit":"of 160"},
 {"measure":"test_delay_nonzero_runs","value":sum(float(x["test_delay_seconds"])>0 for x in r),"unit":"of 160"},
 {"measure":"train_objective_delay_share","value":sum(float(x["train_delay_score"]) for x in r)/sum(float(x["train_J"]) for x in r),"unit":"ratio of aggregate Train J"},
 {"measure":"test_objective_delay_share","value":sum(float(x["test_delay_score"]) for x in r)/sum(float(x["test_J"]) for x in r),"unit":"ratio of aggregate Test J"},
 {"measure":"train_selected_test_best_tie_aware","value":sum(int(x["tie_aware_hit"]) for x in h),"unit":"of 32 instance-mutation groups"},
 {"measure":"train_selected_test_best_strict","value":sum(int(x["strict_unique_hit"]) for x in h),"unit":"of 32 instance-mutation groups"},
 {"measure":"instance_mutation_cell_spearman_mean","value":statistics.mean(cell),"unit":"32 cells, n=5 each"},
 {"measure":"instance_mutation_cell_spearman_median","value":statistics.median(cell),"unit":"32 cells, n=5 each"},
 {"measure":"instance_mutation_cell_spearman_positive","value":sum(x>0 for x in cell),"unit":"of 32 cells"},
 {"measure":"instance_mutation_cell_spearman_negative","value":sum(x<0 for x in cell),"unit":"of 32 cells"},
 {"measure":"top5_saved_runs","value":len(t),"unit":"of 160"},
 {"measure":"top5_saved_candidates","value":sum(int(x["top5_rows"]) for x in t),"unit":"training-scored candidate pairs"},
 {"measure":"top5_all_equal_train_j","value":sum(int(x["train_J_unique"])==1 for x in t),"unit":"of 160 runs"},
 {"measure":"top5_train_j_range_median","value":statistics.median(float(x["rank1_to_rank5_train_J_delta"]) for x in t),"unit":"Train J, rank5 minus rank1"},
 {"measure":"top5_test25_evaluated","value":0,"unit":"no saved held-out score for Top5 candidates"},
 {"measure":"pooled_train_test_log1p_pearson","value":pearson([math.log1p(float(x["train_J"])) for x in r],[math.log1p(float(x["test_J"])) for x in r]),"unit":"log1p J"},
 {"measure":"mean_absolute_train_to_test_seed_rank_shift","value":statistics.mean(abs(float(x["rank_delta"])) for x in read("seed_ranks.csv")),"unit":"rank positions, five seeds within instance-mutation"}
]
write("descriptive_summary.csv",desc)
