"""Prepare blocked final evaluation artifacts; no simulator imports or data scans."""
import csv,hashlib,json
from pathlib import Path
B=Path(__file__).resolve().parent
ROOT=Path(r'D:\LA')
def table(name,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    # Read all research Markdown, register exact versions used for synthesis.
    registry=[]
    for folder in ['ablation_instance9_e1','ablation_instance9_matrix','gp_vs_random_search_instance9']:
        for path in sorted((ROOT/folder).glob('*.md')):
            content=path.read_bytes();text=content.decode('utf-8-sig')
            registry.append(dict(path=str(path),sha256=hashlib.sha256(content).hexdigest(),characters_read=len(text)))
    (B/'RESEARCH_INPUTS.json').write_text(json.dumps(registry,indent=2),encoding='utf-8')
    matrix=[];results=[];independent=[]
    for stage,seeds in [('PRELIMINARY',range(42,45)),('FORMAL_CONDITIONAL',range(42,52))]:
        for task in ['RETRAIN_WITHIN_INSTANCE','FROZEN_RULE_TRANSFER']:
            for role in ['GP_REFERENCE','GP_PROPOSED_PENDING_ABLATION','RS_MATCHED_PENDING','CURRENT_BASELINE']:
                for seed in seeds:
                    matrix.append(dict(stage=stage,experiment=task,dataset_id='UNASSIGNED_ELIGIBILITY_AUDIT_REQUIRED',method=role,gp_or_rs_seed=seed if role!='CURRENT_BASELINE' else '',paired_seed_label=seed,simulator_seed=0,evaluation_requests=1000 if task=='RETRAIN_WITHIN_INSTANCE' and role!='CURRENT_BASELINE' else 0,source_tree_hash='',protocol_status='DRAFT_BLOCKED',status='NOT_RUN',note='Baseline rows share one deterministic instance result; formal seeds42-44 reuse preliminary if identical locked protocol; no duplicate execution'))
    table('FINAL_EXPERIMENT_MATRIX.csv',matrix)
    for role in ['GP_REFERENCE','GP_PROPOSED_PENDING_ABLATION','RS_MATCHED_PENDING','CURRENT_BASELINE']:
        for seed in range(42,45):
            row=dict(stage='PRELIMINARY',dataset_id='UNASSIGNED',method=role,seed=seed,simulator_seed=0,status='NOT_RUN',train_J='',validation_J='',test_J='',distance_km='',tardiness_seconds='',training_seconds='',validation_seconds='',test_routing_seconds='',offline_total_seconds='',online_decision_p50_seconds='',online_decision_p95_seconds='',online_decision_max_seconds='',unique_trees='',actual_rollouts='',cache_hits='',timeouts='',invalid='',protocol_sha256='',evidence_path='')
            results.append(row)
            for task in ['RETRAIN_WITHIN_INSTANCE','FROZEN_RULE_TRANSFER']:
                independent.append(dict(experiment=task,dataset_id='UNASSIGNED',source_instance='',source_tree_hash='',method=role,seed=seed,simulator_seed=0,status='NOT_RUN',test_J='',distance_km='',tardiness_seconds='',runtime_seconds='',partition_manifest_sha256='',eligibility_evidence='',result_evidence=''))
    table('MULTI_SEED_RESULTS.csv',results);table('INDEPENDENT_TEST_RESULTS.csv',independent)
    print('Read reports',len(registry),'matrix rows',len(matrix),'measured final results=0')
if __name__=='__main__':main()
