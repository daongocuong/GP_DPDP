# Code excerpts ? Pop100 runtime audit

Selected current-source lines documenting the execution path; not a complete source snapshot. The run config pins 20 source files, all checked against current hashes.

## `gp_dpdp_100_pop100_runner.py`

### Lines 1746-1822

```python
1746: def run_main(run_dir, resume=False):
1747:     run_dir=Path(run_dir).resolve()
1748:     checkpoint=run_dir/'official_training'/'resume_checkpoint.json'
1749:     with active_lock(run_dir):
1750:         checked=verify_new_run(run_dir)
1751:         state=exp.read_json(checkpoint)
1752:         if state.get('schema')!=CHECKPOINT_SCHEMA:
1753:             raise ValueError('checkpoint schema mismatch')
1754:         if state.get('protocol_sha256')!=checked['protocol']['protocol_sha256']:
1755:             raise ValueError('checkpoint protocol mismatch')
1756:         if state.get('orchestration_source_sha256')!=sha(__file__):
1757:             raise ValueError('checkpoint source mismatch')
1758:         if state.get('phase')=='COMPLETE':
1759:             return exp.read_json(run_dir/'official_training'/'training_result.json')
1760:         maybe_reconcile_cache(run_dir,state)
1761:         session_start=time.monotonic()
1762:         base_elapsed=float(state.get('elapsed_wall_seconds',0.0))
1763:         while state['phase']=='TRAIN':
1764:             generation=int(state['generation'])
1765:             population_records=list(state['population'])
1766:             population=[exp.load_tree(run_dir/r['tree_path'])[0] for r in population_records]
1767:             rows=list(state['generation_member_rows'])
1768:             member_start=int(state['next_member'])
1769:             gen_start=time.monotonic()
1770:             gen_base=float(state.get('generation_elapsed_seconds',0.0))
1771:             for member in range(member_start,POPULATION_SIZE):
1772:                 tree=population[member]
1773:                 saved=save_tree_artifact(run_dir,generation,member,tree)
1774:                 digest=tree_hash(tree)
1775:                 cache=exp._load_cache(run_dir,'train',state['protocol_sha256'])['entries']
1776:                 entry=cache.get(digest)
1777:                 local_summary=(run_dir/'rollouts'/'train'/digest/'rollout_summary.json')
1778:                 origin=cache_origin_for(state,digest,entry,local_summary.is_file())
1779:                 started=time.monotonic()
1780:                 summary=exp.evaluate_cached(run_dir,'train',tree,
1781:                     f'official_g{generation}_m{member:02d}_train')
1782:                 call_wall=time.monotonic()-started
1783:                 row=exp._member_record(generation,member,tree,summary)
1784:                 row.update(valid=summary.get('valid'),expression=tree.text(),tree_path=saved['tree_path'],
1785:                     cache_origin=origin,evaluation_call_wall_seconds=call_wall,
1786:                     new_rollout_wall_seconds=(summary.get('actual_wall_seconds') or 0)
1787:                         if origin in ('new_rollout','within_run_recovered') else 0.0,
1788:                     historical_rollout_wall_seconds=(summary.get('actual_wall_seconds') or 0)
1789:                         if origin=='cross_run_verified' else 0.0,
1790:                     decision_count=summary.get('decision_count'),
1791:                     feasibility_status=summary.get('feasibility_status'),
1792:                     independent_score_matches_runner=summary.get('independent_score_matches_runner'),
1793:                     completed_orders=summary.get('completed_orders'),completed_items=summary.get('completed_items'),
1794:                     timeout_status=summary.get('timeout_status'),peak_memory_bytes=summary.get('peak_memory_bytes'))
1795:                 rows.append(row)
1796:                 state['fitness_by_tree_hash'][digest]=dict(status=row['status'],valid=row['valid'],
1797:                     J=row['train_J'],summary_path=str((run_dir/'rollouts'/'train'/digest/'rollout_summary.json').resolve()),
1798:                     cache_origin=origin)
1799:                 if origin=='cross_run_verified':
1800:                     used=set(state.get('used_imported_tree_hashes',[]))
1801:                     if digest not in used:
1802:                         used.add(digest); state['used_imported_tree_hashes']=sorted(used)
1803:                         state['cross_run_cache_hits']+=1
1804:                         state['historical_rollout_wall_reused_seconds']+=float(summary.get('actual_wall_seconds') or 0)
1805:                 elif origin in ('within_run','within_run_recovered'):
1806:                     state['within_run_cache_hits']+=1
1807:                     if origin=='within_run_recovered': state['recovered_rollout_artifacts']+=1
1808:                 else:
1809:                     state['new_rollouts']+=1
1810:                     state['actual_new_rollout_wall_seconds']+=float(summary.get('actual_wall_seconds') or 0)
1811:                 ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
1812:                     dict(event='TRAIN_MEMBER',**row))
1813:                 state['generation_member_rows']=rows
1814:                 state['next_member']=member+1
1815:                 state['elapsed_wall_seconds']=base_elapsed+(time.monotonic()-session_start)
1816:                 state['generation_elapsed_seconds']=gen_base+(time.monotonic()-gen_start)
1817:                 state['train_cache_sha256']=sha(run_dir/'cache'/'train.json')
1818:                 state['training_trace_sha256']=sha(run_dir/'official_training'/'training_trace.jsonl')
1819:                 exp.write_replace(checkpoint,state)
1820:                 gen_base=state['generation_elapsed_seconds']
1821:                 gen_start=time.monotonic()
1822:                 print(f"G{generation} M{member}: {row['status']} J={row['train_J']} source={origin} {generation*100+member+1}/1000",flush=True)
```

### Lines 1861-1885

```python
1861:             evaluated=[(Decimal(r['train_J']),exp.load_tree(run_dir/r['tree_path'])[0])
1862:                 for r in rows if r.get('status')=='COMPLETED' and r.get('valid') is True and r.get('train_J') is not None]
1863:             rng=random.Random(); rng.setstate(tupleize(state['gp_random_state']))
1864:             nextpop,lineage_next=verify_breed_trace(rng,evaluated)
1865:             gnext=generation+1
1866:             next_records=[save_tree_artifact(run_dir,gnext,i,t) for i,t in enumerate(nextpop)]
1867:             transition=dict(generation_from=generation,generation_to=gnext,population_size=100,
1868:                 elitism=1,tournament_size=3,crossover_probability=.8,mutation_probability=.3,
1869:                 rng_state_before_sha256=digest_json(state['gp_random_state']),
1870:                 rng_state_after=rng.getstate(),lineage_events=lineage_next,
1871:                 next_population=next_records)
1872:             write_if_same(run_dir/'official_training'/f'breeding_g{generation}_to_g{gnext}.json',transition)
1873:             state['lineage_by_generation'].append(lineage_next)
1874:             state['populations'].append(next_records)
1875:             state['population']=next_records
1876:             state['generation']=gnext; state['next_member']=0; state['generation_member_rows']=[]
1877:             state['gp_random_state']=rng.getstate(); state['generation_elapsed_seconds']=0.0
1878:             ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
1879:                 dict(event='BREED',generation=generation,next_generation=gnext,
1880:                      offspring_tree_hashes=[x['tree_sha256'] for x in next_records]))
1881:             state['elapsed_wall_seconds']=base_elapsed+(time.monotonic()-session_start)
1882:             state['train_cache_sha256']=sha(run_dir/'cache'/'train.json')
1883:             state['training_trace_sha256']=sha(run_dir/'official_training'/'training_trace.jsonl')
1884:             exp.write_replace(checkpoint,state)
1885:             print(f"G{generation}: valid={genrow['valid_count']}/100; bred G{gnext}",flush=True)
```

### Lines 1923-2005

```python
1923: def self_validate_and_select(run_dir,state,checkpoint,session_start,base_elapsed):
1924:     run_dir=Path(run_dir); prot=verify_new_run(run_dir)['protocol']
1925:     actual={}
1926:     for pop in state['populations']:
1927:         for rec in pop:
1928:             tree=exp.load_tree(run_dir/rec['tree_path'])[0]; digest=rec['tree_sha256']
1929:             fitness=state['fitness_by_tree_hash'].get(digest)
1930:             if fitness and fitness.get('status')=='COMPLETED' and fitness.get('valid') is True and fitness.get('J') is not None:
1931:                 item=actual.setdefault(digest,dict(tree=tree,J=fitness['J'],nodes=validate_tree(tree,LIMITS)[0],provenance=[]))
1932:                 item['provenance'].append(dict(generation=rec['generation'],member=rec['member']))
1933:     candidates=sorted(actual.values(),key=lambda x:(Decimal(x['J']),x['nodes'],exp.canonical(x['tree'])))[:5]
1934:     if not candidates: raise RuntimeError('no valid current-population tree for Validation')
1935:     manifest=[dict(rank=i+1,tree_sha256=tree_hash(x['tree']),expression=x['tree'].text(),
1936:                    train_J=x['J'],nodes=x['nodes'],population_provenance=x['provenance'])
1937:               for i,x in enumerate(candidates)]
1938:     write_if_same(run_dir/'official_training'/'validation_candidates.json',
1939:         dict(protocol_sha256=prot['protocol_sha256'],
1940:              selection_basis='only observed G0-G9 trees; distinct canonical hash; sorted by raw Train J',
1941:              candidates=manifest))
1942:     records=list(state.get('validation_records',[]))
1943:     for index in range(int(state.get('validation_index',0)),len(candidates)):
1944:         item=candidates[index]; tree=item['tree']; digest=tree_hash(tree)
1945:         tree_record(run_dir,10,index,tree,create=True)
1946:         summary=exp.run_rollout(run_dir,policy='gp',partition='validation',tree=tree,
1947:                                 run_id=f'official_validation_{index+1:02d}')
1948:         runner=exp.read_json(summary['runner_result_path']) if summary.get('runner_result_path') else {}
1949:         score=runner.get('score') or {}
1950:         record=dict(rank=index+1,tree_sha256=digest,expression=tree.text(),train_J=item['J'],
1951:             validation_J=summary.get('J'),status=summary.get('status'),valid=summary.get('valid'),
1952:             feasibility_status=summary.get('feasibility_status'),
1953:             independent_score_matches_runner=summary.get('independent_score_matches_runner'),
1954:             actual_wall_seconds=summary.get('actual_wall_seconds'),decision_count=summary.get('decision_count'),
1955:             distance_km=score.get('total_distance_km'),tardiness_seconds=score.get('total_tardiness_seconds'),
1956:             late_original_orders=score.get('late_original_orders'),population_provenance=item['provenance'],
1957:             summary_path=str((run_dir/'rollouts'/'validation'/digest/'rollout_summary.json').resolve()),
1958:             nodes=item['nodes'])
1959:         records.append(record); state['validation_records']=records; state['validation_index']=index+1
1960:         state['elapsed_wall_seconds']=base_elapsed+(time.monotonic()-session_start)
1961:         ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
1962:             dict(event='VALIDATION',member=index,status=record['status'],J=record['validation_J'],tree_sha256=digest))
1963:         state['training_trace_sha256']=sha(run_dir/'official_training'/'training_trace.jsonl')
1964:         exp.write_replace(checkpoint,state)
1965:         print(f"Validation {index+1}/5: {record['status']} J={record['validation_J']}",flush=True)
1966:         if record['status']!='COMPLETED' or record.get('valid') is not True or record['validation_J'] is None:
1967:             state['phase']='FAILED'; state['failure']=f'Validation candidate {index+1} invalid'
1968:             exp.write_replace(checkpoint,state)
1969:             raise RuntimeError(state['failure'])
1970:     selected=min(records,key=lambda x:(Decimal(x['validation_J']),Decimal(x['train_J']),
1971:         x['nodes'],exp.canonical(exp.load_tree(run_dir/next(rec['tree_path']
1972:             for pop in state['populations'] for rec in pop
1973:             if rec['tree_sha256']==x['tree_sha256']))[0])))
1974:     selected_tree=exp.load_tree(run_dir/next(rec['tree_path'] for pop in state['populations']
1975:         for rec in pop if rec['tree_sha256']==selected['tree_sha256']))[0]
1976:     decision=dict(protocol_sha256=prot['protocol_sha256'],selection_timestamp_utc=utc_now(),
1977:         selected_expression=selected_tree.text(),selected_tree_sha256=tree_hash(selected_tree),
1978:         train_J=selected['train_J'],validation_J=selected['validation_J'],
1979:         tie_break_reason='minimum Validation J; then Train J, node count, canonical representation',
1980:         candidates=[dict(rank=r['rank'],tree_sha256=r['tree_sha256'],expression=r['expression'],
1981:             train_J=r['train_J'],validation_J=r['validation_J'],nodes=r['nodes'],
1982:             population_provenance=r['population_provenance']) for r in records])
1983:     decision_path=run_dir/'official_training'/'selection_decision.json'
1984:     if decision_path.exists():
1985:         previous=exp.read_json(decision_path)
1986:         comparable_previous=dict(previous); comparable_previous.pop('selection_timestamp_utc',None)
1987:         comparable_decision=dict(decision); comparable_decision.pop('selection_timestamp_utc',None)
1988:         if comparable_previous!=comparable_decision:
1989:             raise ValueError('existing selection decision conflicts with resumed result')
1990:         decision=previous
1991:     else:
1992:         exp.write_new(decision_path,decision)
1993:     selected_path=run_dir/'trees'/'selected_official_tree.json'
1994:     if selected_path.exists():
1995:         prior_tree,_=exp.load_tree(selected_path)
1996:         if tree_hash(prior_tree)!=tree_hash(selected_tree):
1997:             raise ValueError('existing selected tree conflicts with selection decision')
1998:     else:
1999:         exp.save_tree(selected_path,selected_tree,
2000:             training=dict(protocol_sha256=prot['protocol_sha256'],train_J=selected['train_J'],
2001:                           validation_J=selected['validation_J'],selection=decision['tie_break_reason']),
2002:             limits=LIMITS)
2003:     state['selected_tree_sha256']=tree_hash(selected_tree); state['phase']='GP_TEST'
2004:     state['elapsed_wall_seconds']=base_elapsed+(time.monotonic()-session_start)
2005:     exp.write_replace(checkpoint,state)
```

## `gp_dpdp_100_feasibility.py`

### Lines 591-689

```python
591: def run_rollout(run_dir, *, policy, partition, tree=None, run_id=None):
592:     run_dir = Path(run_dir).resolve()
593:     config, split_manifest, _, protocol = verify_locked_run(run_dir)
594:     if policy not in ('gp', 'vnsme') or partition not in SPLITS:
595:         raise ValueError('unsupported policy or partition')
596:     if policy == 'gp' and tree is None:
597:         raise ValueError('GP rollout requires a saved tree')
598:     if policy == 'vnsme' and tree is not None:
599:         raise ValueError('VNSME rollout must not carry a GP tree')
600:     input_dir = run_dir/'data'/partition
601:     tree_path = _tree_artifact_path(run_dir, tree) if tree else None
602:     if policy == 'gp' and tree_path is None:
603:         raise ValueError('tree artifact is not present in the locked run')
604:     key = tree_hash(tree) if tree else 'vnsme'
605:     if run_id is None:
606:         run_id = f'{policy}_{partition}_{key[:12]}'
607:     output = run_dir/'rollouts'/partition/key
608:     if output.exists():
609:         summary_path = output/'rollout_summary.json'
610:         if summary_path.is_file():
611:             summary = read_json(summary_path)
612:             if summary.get('protocol_sha256') == protocol['protocol_sha256']:
613:                 return summary
614:         raise FileExistsError(f'preserving existing incomplete rollout artifact: {output}')
615:     output.mkdir(parents=True, exist_ok=False)
616:     runner_dir, supervisor_dir = output/'runner', output/'supervisor'
617:     stage_trace = output/'stage_trace.jsonl'
618:     stage_trace.open('x', encoding='utf-8').close()
619:     execution = config['evaluation']
620:     command = [sys.executable, '-B', str(ROOT/'run_dpdp_insertion.py'),
621:         '--policy', policy, '--contract-version', EXECUTION_CONTRACT,
622:         '--instance-directory', str(input_dir.resolve()),
623:         '--data-directory', str(BENCHMARK.resolve()),
624:         '--seed', str(config['evaluation']['simulator_seed']),
625:         '--wall-seconds', str(execution['runner_wall_guard_seconds']),
626:         '--max-simulation-seconds', str(execution['simulation_horizon_seconds']),
627:         '--output', str(runner_dir.resolve()),
628:         '--stage-trace', str(stage_trace.resolve()),
629:         '--stage-partition', partition]
630:     if policy == 'gp':
631:         command += ['--tree', str(tree_path.resolve()), '--no-feasibility-profile', '--decision-progress']
632:     else:
633:         command += ['--vnsme-epoch-seconds', '600']
634:     code_hashes = protocol['source_sha256']
635:     run_config = dict(run_id=run_id, policy=policy, partition=partition,
636:                       tree_sha256=tree_hash(tree) if tree else None,
637:                       protocol_sha256=protocol['protocol_sha256'],
638:                       orders_sha256=split_manifest['partitions'][partition]['orders_sha256'],
639:                       vehicles_sha256=split_manifest['partitions'][partition]['vehicles_sha256'],
640:                       simulator_seed=execution['simulator_seed'],
641:                       decision_timeout_seconds=execution['decision_timeout_seconds'],
642:                       rollout_timeout_seconds=execution['rollout_timeout_seconds'],
643:                       runner_wall_guard_seconds=execution['runner_wall_guard_seconds'],
644:                       source_sha256=code_hashes, command=command)
645:     write_new(output/'run_config.json', run_config)
646:     started = time.monotonic()
647:     supervision, supervisor_error = {}, None
648:     try:
649:         supervision = supervise(command, supervisor_dir,
650:             execution['rollout_timeout_seconds'], interval=.05, gap_limit=3,
651:             decision_trace=stage_trace,
652:             decision_timeout=execution['decision_timeout_seconds'],
653:             partition=partition, algorithm=policy, stage_started_monotonic=started)
654:     except BaseException as exc:
655:         supervisor_error = f'{type(exc).__name__}: {exc}'
656:         if (supervisor_dir/'supervision.json').is_file():
657:             try:
658:                 supervision = read_json(supervisor_dir/'supervision.json')
659:             except (OSError, json.JSONDecodeError):
660:                 pass
661:     runner_result = None
662:     if (runner_dir/'result.json').is_file():
663:         try:
664:             runner_result = read_json(runner_dir/'result.json')
665:         except (OSError, json.JSONDecodeError):
666:             pass
667:     events = _read_events(stage_trace)
668:     independent_score, independent_audit = None, None
669:     if (runner_result and runner_result.get('status') == 'COMPLETED'
670:             and runner_result.get('valid') is True and (runner_dir/'simulation.log').is_file()):
671:         try:
672:             from verify_dpdp_score import verify
673:             independent_score = verify(runner_dir/'simulation.log', input_dir/'orders.csv',
674:                 input_dir/'vehicle_info_5.csv', BENCHMARK/'route_info.csv')
675:             from dpdp_v3_independent_audit import audit
676:             independent_audit = audit(runner_dir,
677:                 dict(orders=str(input_dir/'orders.csv'), vehicles=str(input_dir/'vehicle_info_5.csv'),
678:                      routes=str(BENCHMARK/'route_info.csv')), policy=policy)
679:         except BaseException as exc:
680:             independent_audit = dict(status='UNVERIFIABLE',
681:                                      reason=f'{type(exc).__name__}: {exc}')
682:     summary = summarize_stage(tree, policy, partition, runner_dir, supervision,
683:         runner_result, independent_score, independent_audit, events,
684:         protocol['protocol_sha256'], run_id, time.monotonic()-started)
685:     summary['supervisor_error'] = supervisor_error
686:     summary['supervision_path'] = str(supervisor_dir/'supervision.json')
687:     summary['stage_trace_path'] = str(stage_trace)
688:     write_new(output/'rollout_summary.json', summary)
689:     return summary
```

### Lines 692-714

```python
692: def evaluate_cached(run_dir, partition, tree, run_id):
693:     _, _, _, protocol = verify_locked_run(run_dir)
694:     cache = _load_cache(run_dir, partition, protocol['protocol_sha256'])
695:     digest = tree_hash(tree)
696:     entry = cache['entries'].get(digest)
697:     if entry:
698:         path = Path(entry['summary_path'])
699:         if not path.is_file():
700:             raise ValueError('cache entry summary is missing')
701:         summary = read_json(path)
702:         if (summary.get('tree_sha256') != digest
703:                 or summary.get('protocol_sha256') != protocol['protocol_sha256']
704:                 or summary.get('J') != entry.get('J')
705:                 or summary.get('status') != entry.get('status')):
706:             raise ValueError('cache hit provenance or score mismatch')
707:         return dict(summary, cache_hit=True)
708:     summary = run_rollout(run_dir, policy='gp', partition=partition,
709:                           tree=tree, run_id=run_id)
710:     cache['entries'][digest] = dict(status=summary['status'], J=summary['J'],
711:                                     summary_path=str(Path(run_dir)/'rollouts'/partition/digest/'rollout_summary.json'),
712:                                     protocol_sha256=protocol['protocol_sha256'])
713:     write_replace(_cache_path(run_dir, partition), cache)
714:     return dict(summary, cache_hit=False)
```

## `dpdp_insertion.py`

### Lines 37-67

```python
37: def split_observed_orders(orders, capacity):
38:     """EDD/release/order ID; decreasing quantity then item ID; next-fit groups.
39: 
40:     Fit orders remain a single batch. Items are never divided. This exact
41:     function is part of the future shared candidate-generation interface.
42:     """
43:     by_order = defaultdict(list)
44:     for o in orders:
45:         by_order[o.original_id].append(o)
46:     result = []
47:     for order, entries in sorted(by_order.items(), key=lambda pair: (
48:             min(o.due_date for o in pair[1]), min(o.release_date for o in pair[1]), pair[0])):
49:         entries = sorted(entries, key=lambda o: (-o.quantity, o.id))
50:         if len({(o.pickup_location.id, o.delivery_location.id, o.due_date, o.release_date) for o in entries}) != 1:
51:             raise ValueError(f'inconsistent original order {order}')
52:         groups, current, load = [], [], Decimal(0)
53:         for o in entries:
54:             q = Decimal(str(o.quantity))
55:             if not q.is_finite() or q <= 0 or q > Decimal(str(capacity)):
56:                 raise ValueError(f'indivisible item {o.id}: quantity {q} cannot fit capacity {capacity}')
57:             if load + q > Decimal(str(capacity)):
58:                 groups.append(tuple(current))
59:                 current, load = [], Decimal(0)
60:             current.append(o.id)
61:             load += q
62:         if current:
63:             groups.append(tuple(current))
64:         first = entries[0]
65:         result.extend(Group(order, i, ids, first.pickup_location.id, first.delivery_location.id,
66:                             first.due_date, first.release_date) for i, ids in enumerate(groups))
67:     return result
```

### Lines 242-287

```python
242: def candidates(snapshot, plans, group, admitted, before, stats, profile_feasibility=True,
243:               progress_callback=None):
244:     """Enumerate every pair of separate pickup/delivery visits in mutable suffix.
245: 
246:     Every enumerated candidate is checked BEFORE forecast/scoring or enforcement.
247:     Rejection counters/examples refer to whole-fleet feasibility, not soft lateness.
248:     """
249:     new_ids = admitted | set(group.items)
250:     pickup = Visit(group.pickup, pickups=group.items)
251:     # Ghi chú: Đảo thứ tự dỡ so với nạp để nhóm hàng mới tuân thủ LIFO.
252:     delivery = Visit(group.delivery, deliveries=group.items[::-1])
253:     for vehicle in sorted(plans):
254:         old = plans[vehicle].future
255:         # Ghi chú: Giữ visit đầu đã công bố làm destination; chỉ chèn phía sau vị trí bị khóa.
256:         start = 1 if snapshot.fleet[vehicle].destination is not None else 0
257:         for p in range(start, len(old)+1):
258:             with_pickup = old[:p] + (pickup,) + old[p:]
259:             for d in range(p+1, len(old)+2):
260:                 stats['examined'] += 1
261:                 if progress_callback is not None and stats['examined'] % 5000 == 0:
262:                     progress_callback(stats)
263:                 started = perf_counter()
264:                 new = replace(plans[vehicle], future=with_pickup[:d]+(delivery,)+with_pickup[d:])
265:                 trial = {**plans, vehicle: new}
266:                 stats['route_copy_seconds'] = stats.get('route_copy_seconds', 0.0) + perf_counter()-started
267:                 try:
268:                     started = perf_counter()
269:                     snapshot.check(trial, new_ids,
270:                                    profile=stats if profile_feasibility else None)
271:                 except Infeasible as exc:
272:                     stats['rejected'] += 1
273:                     stats['reasons'][exc.rule] += 1
274:                     stats['examples'].setdefault(exc.rule, str(exc))
275:                     continue
276:                 finally:
277:                     stats['feasibility_wall_seconds'] = stats.get('feasibility_wall_seconds', 0) + perf_counter()-started
278:                 started = perf_counter()
279:                 after = snapshot.metrics(trial, new_ids, profile=stats)
280:                 stats['forecast_wall_seconds'] = stats.get('forecast_wall_seconds', 0) + perf_counter()-started
281:                 stats['forecasted'] += 1
282:                 stats['feasible'] = stats.get('feasible', 0) + 1
283:                 started = perf_counter()
284:                 features = extract_features(snapshot, before, after, group, vehicle, new)
285:                 stats['feature_extraction_seconds'] = stats.get('feature_extraction_seconds', 0.0) + perf_counter()-started
286:                 yield Candidate(vehicle, p, d, trial,
287:                                 features, after)
```

### Lines 301-396

```python
301:     def decide(self, model):
302:         start_time = perf_counter()
303:         snapshot_started = perf_counter()
304:         snap = Snapshot.observe(model)
305:         plans = snap.plans
306:         admitted = snap.admitted(plans)
307:         snap.check(plans, admitted)
308:         before = snap.metrics(plans, admitted)
309:         snapshot_wall = perf_counter()-snapshot_started
310:         stats = dict(simulation_seconds=snap.now, examined=0, rejected=0, forecasted=0,
311:                      feasible=0, scored=0, reasons=Counter(), examples={}, chosen=[], deferred=[],
312:                      snapshot_wall_seconds=snapshot_wall,
313:                      feasibility_profile_enabled=self.profile_feasibility)
314:         grouping_started = perf_counter()
315:         groups = split_observed_orders(snap.objects.values(), next(iter(snap.fleet.values())).capacity)
316:         stats['grouping_seconds'] = perf_counter()-grouping_started
317:         stats['groups_total'] = len(groups)
318:         stats['groups_processed'] = 0
319:         stats['groups_already_admitted'] = 0
320:         if self.progress_callback is not None:
321:             self.progress_callback(stats)
322:         for group in groups:
323:             intersection = admitted & set(group.items)
324:             if intersection == set(group.items):
325:                 stats['groups_already_admitted'] += 1
326:                 continue
327:             if intersection:
328:                 raise ValueError(f'partially assigned canonical group: {group}')
329:             stats['groups_processed'] += 1
330:             if self.progress_callback is not None and stats['groups_processed'] % 10 == 0:
331:                 self.progress_callback(stats)
332:             best = None
333:             iterator = iter(candidates(snap, plans, group, admitted, before, stats,
334:                                        profile_feasibility=self.profile_feasibility))
335:             while True:
336:                 generation_started = perf_counter()
337:                 before_nested = {key: stats.get(key, 0.0) for key in (
338:                     'feasibility_wall_seconds', 'forecast_wall_seconds', 'route_copy_seconds',
339:                     'feature_extraction_seconds')}
340:                 try:
341:                     candidate = next(iterator)
342:                 except StopIteration:
343:                     elapsed = perf_counter()-generation_started
344:                     nested = sum(stats.get(key, 0.0)-value for key, value in before_nested.items())
345:                     stats['candidate_enumeration_seconds'] = stats.get('candidate_enumeration_seconds', 0.0) + max(0.0, elapsed-nested)
346:                     break
347:                 elapsed = perf_counter()-generation_started
348:                 nested = sum(stats.get(key, 0.0)-value for key, value in before_nested.items())
349:                 stats['candidate_enumeration_seconds'] = stats.get('candidate_enumeration_seconds', 0.0) + max(0.0, elapsed-nested)
350:                 # Ghi chú: Cây GP chỉ nhìn feature của candidate; điểm này dùng xếp hạng, chưa phải J cuối rollout.
351:                 score_started = perf_counter()
352:                 ranking = self.score_function(candidate.features, len(snap.fleet))
353:                 stats['gp_scoring_seconds'] = stats.get('gp_scoring_seconds', 0.0) + perf_counter()-score_started
354:                 stats['scored'] += 1
355:                 if not math.isfinite(ranking):
356:                     raise ValueError('nonfinite candidate ranking; run invalid')
357:                 key = (ranking, *candidate.tie_key)
358:                 if best is None or key < best[0]:
359:                     best = key, candidate
360:             # Ghi chú: Không có phương án khả thi thì trì hoãn nhóm, giữ yêu cầu để xử lý ở kỳ định tuyến sau.
361:             if best is None:
362:                 reason = dict(order=group.order, group=group.index, items=group.items,
363:                               message='no feasible insertion; retain request open for next periodic routing',
364:                               rejection_reasons=dict(stats['reasons']))
365:                 stats['deferred'].append(reason)
366:                 model.log.info(f'GP_DEFER {reason}')
367:                 continue
368:             key, selected = best
369:             # Ghi chú: Cập nhật tuyến và mốc metrics sau mỗi nhóm; nhóm kế tiếp được thử trên kế hoạch đã cập nhật.
370:             plans, before = selected.plans, selected.metrics
371:             admitted |= set(group.items)
372:             stats['chosen'].append(dict(order=group.order, group=group.index,
373:                                         items=group.items, vehicle=selected.vehicle,
374:                                         pickup_index=selected.pickup_index, delivery_index=selected.delivery_index,
375:                                         ranking_score=key[0], features=selected.features))
376:         if self.progress_callback is not None:
377:             self.progress_callback(stats)
378:         # Final gate before handing any route to Model._enforce_decision.
379:         snap.check(plans, admitted, profile=stats if self.profile_feasibility else None)
380:         decision = {'vehicles': {}, 'orders': {}}
381:         for vehicle, plan in plans.items():
382:             decision['vehicles'][vehicle] = dict(current_visit=None, next_visits=[
383:                 dict(location=node.factory, pickup_list=list(node.pickups), delivery_list=list(node.deliveries))
384:                 for node in plan.future])
385:         for i in sorted(admitted-snap.delivered):
386:             if not snap.objects[i].is_accepted:
387:                 decision['orders'][i] = {'status': 'accepted'}
388:         stats.update(wall_seconds=perf_counter()-start_time, admitted_items=len(admitted),
389:                      observed_items=len(snap.objects), pending_items=sorted(set(snap.items)-admitted))
390:         stats['route_update_seconds'] = max(0.0, stats['wall_seconds']-stats['snapshot_wall_seconds']
391:             -stats['grouping_seconds']-stats.get('candidate_enumeration_seconds', 0.0)
392:             -stats.get('feasibility_wall_seconds', 0.0)-stats.get('forecast_wall_seconds', 0.0)
393:             -stats.get('route_copy_seconds', 0.0)-stats.get('feature_extraction_seconds', 0.0)
394:             -stats.get('gp_scoring_seconds', 0.0))
395:         self.decisions.append(stats)
396:         return decision
```

## `dpdp_feasibility.py`

### Lines 56-94

```python
56: def validate(items, fleet, plans, delivered=frozenset(), order_demands=None, profile=None):
57:     """Validate a plan and optionally accumulate inclusive timing diagnostics."""
58:     if profile is None:
59:         return _validate(items, fleet, plans, delivered, order_demands, None)
60:     started = perf_counter()
61:     initial_before = profile.get('feasibility_initial_vehicle_scan_seconds', 0.0)
62:     route_before = profile.get('feasibility_vehicle_route_scan_seconds', 0.0)
63:     try:
64:         return _validate(items, fleet, plans, delivered, order_demands, profile)
65:     finally:
66:         elapsed = perf_counter()-started
67:         initial = profile.get('feasibility_initial_vehicle_scan_seconds', 0.0)-initial_before
68:         route = profile.get('feasibility_vehicle_route_scan_seconds', 0.0)-route_before
69:         profile['feasibility_validator_total_seconds'] = profile.get('feasibility_validator_total_seconds', 0.0) + elapsed
70:         profile['feasibility_global_checks_seconds'] = profile.get('feasibility_global_checks_seconds', 0.0) + max(0.0, elapsed-initial-route)
71: 
72: 
73: def _validate(items, fleet, plans, delivered=frozenset(), order_demands=None, profile=None):
74:     """Return True or raise Infeasible with rule/vehicle/item/route step.
75: 
76:     Destination identity and arrival are locked, not its operation lists.
77:     Current operations become locked when service has started. No suffix lock.
78:     By default, supply the full item universe of every included original order.
79:     For incremental oversized groups, order_demands supplies full observed
80:     original-order demands while items contains the admitted subset. Missing
81:     service is still checked for every supplied item; no partial route is hidden.
82:     """
83:     # Ghi chú: Dừng kiểm tra ngay khi vi phạm và gắn thông tin vị trí lỗi.
84:     active = {'initial': None, 'route': None, 'operation': None}
85: 
86:     def finish_phase(name, key):
87:         started = active[name]
88:         if profile is not None and started is not None:
89:             profile[key] = profile.get(key, 0.0) + perf_counter()-started
90:         active[name] = None
91: 
92:     def fail(rule, vehicle='-', item='-', step='-', detail=''):
93:         if profile is not None:
94:             finish_phase('operation', 'feasibility_pickup_delivery_seconds')
```

### Lines 132-243

```python
132:     # Ghi chú: Theo dõi các lô pickup; đơn gốc vừa một xe không được chia thành nhiều lô.
133:     def batch(order, token, vehicle, item, step):
134:         tokens = batches.setdefault(order, set())
135:         tokens.add(token)
136:         if totals[order] <= capacity and len(tokens) > 1:
137:             fail('ORDER_SPLIT', vehicle, item, step, f'order {order} fits one vehicle; multiple pickup batches')
138: 
139:     active['initial'] = perf_counter() if profile is not None else None
140:     for vehicle, state in fleet.items():
141:         for item in state.carrying:
142:             known(item, vehicle, 'initial')
143:             if item in owner or item in done:
144:                 fail('INITIAL_OWNERSHIP', vehicle, item, 'initial')
145:             owner[item] = vehicle
146:             picked.add(item)
147:             token = 'current' if state.service_started and state.current and item in state.current.pickups else 'initial'
148:             batch(items[item].order, (vehicle, token), vehicle, item, 'initial')
149:         capacity_started = perf_counter() if profile is not None else None
150:         try:
151:             if sum((quantities[i] for i in state.carrying), Decimal(0)) > capacity:
152:                 fail('CAPACITY', vehicle, step='initial', detail='initial load exceeds capacity')
153:         finally:
154:             if profile is not None:
155:                 profile['feasibility_capacity_check_seconds'] = profile.get('feasibility_capacity_check_seconds', 0.0) + perf_counter()-capacity_started
156:     if profile is not None:
157:         finish_phase('initial', 'feasibility_initial_vehicle_scan_seconds')
158: 
159:     active['route'] = perf_counter() if profile is not None else None
160:     for vehicle, state in fleet.items():
161:         plan = plans[vehicle]
162:         if state.service_started and plan.current != state.current:
163:             fail('CURRENT_LOCK', vehicle, step='current', detail='service-started lists/factory cannot change')
164:         if state.current is not None and plan.current is None:
165:             fail('CURRENT_MISSING', vehicle, step='current')
166:         if state.current is None and plan.current is not None:
167:             fail('CURRENT_INVALID', vehicle, step='current')
168:         if state.current is not None and plan.current.factory != state.current.factory:
169:             fail('CURRENT_LOCATION', vehicle, step='current', detail='already at this factory')
170:         if state.destination is not None:
171:             if not plan.future or (plan.future[0].factory, plan.future[0].arrival) != (
172:                     state.destination.factory, state.destination.arrival):
173:                 fail('DESTINATION_LOCK', vehicle, step='future[0]', detail='factory and committed arrival fixed')
174:         # Ghi chú: Mô phỏng tải trên bản sao stack: phần tử cuối là hàng được dỡ trước theo LIFO.
175:         stack = list(state.carrying)
176:         visits = ([('current', plan.current)] if plan.current is not None else [])
177:         visits += [(f'future[{i}]', v) for i, v in enumerate(plan.future)]
178:         for step, visit in visits:
179:             # Simulator unloads every item first, in list order, then loads.
180:             for operation, sequence in [('delivery', visit.deliveries), ('pickup', visit.pickups)]:
181:                 local_seen = set()
182:                 for index, item in enumerate(sequence):
183:                     active['operation'] = perf_counter() if profile is not None else None
184:                     pos = f'{step}/{operation}[{index}]'
185:                     known(item, vehicle, pos)
186:                     if item in local_seen:
187:                         fail('DUPLICATE_OPERATION', vehicle, item, pos)
188:                     local_seen.add(item)
189:                     spec = items[item]
190:                     if step == 'current' and state.service_started:
191:                         if operation == 'delivery' and item in delivered:
192:                             if profile is not None:
193:                                 finish_phase('operation', 'feasibility_pickup_delivery_seconds')
194:                             continue
195:                         if operation == 'pickup' and (item in state.carrying or item in delivered):
196:                             # Already loaded during this exact committed visit.
197:                             if profile is not None:
198:                                 finish_phase('operation', 'feasibility_pickup_delivery_seconds')
199:                             continue
200:                     if visit.factory != (spec.delivery if operation == 'delivery' else spec.pickup):
201:                         fail('FACTORY', vehicle, item, pos)
202:                     if operation == 'delivery':
203:                         if item in done:
204:                             fail('DUPLICATE_DELIVERY', vehicle, item, pos)
205:                         if owner.get(item) != vehicle:
206:                             fail('PICKUP_BEFORE_DELIVERY_OR_WRONG_VEHICLE', vehicle, item, pos)
207:                         lifo_started = perf_counter() if profile is not None else None
208:                         try:
209:                             if not stack or stack[-1] != item:
210:                                 fail('LIFO', vehicle, item, pos, f'top={stack[-1] if stack else None}')
211:                         finally:
212:                             if profile is not None:
213:                                 profile['feasibility_lifo_check_seconds'] = profile.get('feasibility_lifo_check_seconds', 0.0) + perf_counter()-lifo_started
214:                         stack.pop()
215:                         done.add(item)
216:                     else:
217:                         if item in picked or item in done:
218:                             fail('DUPLICATE_PICKUP', vehicle, item, pos)
219:                         batch(spec.order, (vehicle, step), vehicle, item, pos)
220:                         stack.append(item)
221:                         picked.add(item)
222:                         owner[item] = vehicle
223:                     # The initial load and every pickup are capacity-checked.
224:                     # A delivery only pops a positive-quantity item, so it
225:                     # cannot increase a load that was already within capacity.
226:                     # Re-summing the full stack after deliveries was redundant.
227:                     if operation == 'pickup':
228:                         capacity_started = perf_counter() if profile is not None else None
229:                         try:
230:                             load = sum((quantities[i] for i in stack), Decimal(0))
231:                             if load > capacity:
232:                                 fail('CAPACITY', vehicle, item, pos, f'load={load}, capacity={capacity}')
233:                         finally:
234:                             if profile is not None:
235:                                 profile['feasibility_capacity_check_seconds'] = profile.get('feasibility_capacity_check_seconds', 0.0) + perf_counter()-capacity_started
236:                     if profile is not None:
237:                         finish_phase('operation', 'feasibility_pickup_delivery_seconds')
238:         if stack:
239:             fail('UNDELIVERED_LOAD', vehicle, stack[-1], 'end')
240:     if profile is not None:
241:         finish_phase('route', 'feasibility_vehicle_route_scan_seconds')
242:     # Ghi chú: Kế hoạch chỉ hợp lệ khi mọi item trong phạm vi kiểm đều được giao; không được giấu hàng chưa phục vụ.
243:     if done != set(items):
```

## `dpdp_schedule.py`

### Lines 12-92

```python
12: def predict_fixed_routes(model):
13:     now = model.env.now
14:     vehicles = list(model.vehicles)
15:     rows = {v.id: [] for v in vehicles}
16:     ports = {loc.id: [now] * loc.resource.capacity for loc in model.locations}
17:     queue = []
18:     serial = 0
19: 
20:     # Ghi chú: Tổng thời gian chiếm dock của một visit = docking + dỡ hàng + nạp hàng.
21:     def duration(visit):
22:         return (model.private_data['docking_time'] +
23:                 sum(o.quantity * model.private_data['unloading_time'] for o in visit.delivery_list) +
24:                 sum(o.quantity * model.private_data['loading_time'] for o in visit.pickup_list))
25: 
26:     # Ghi chú: Lưu giờ đến, bắt đầu phục vụ và rời đi; completion của item giao lấy giờ đến nhà máy.
27:     def record(vehicle, visit, arrival, start):
28:         leave = start + duration(visit)
29:         rows[vehicle.id].append(dict(factory=visit.location.id, arrival=arrival, start=start,
30:                                     waiting=start-arrival, docking=model.private_data['docking_time'],
31:                                     unloading=sum(o.quantity * model.private_data['unloading_time'] for o in visit.delivery_list),
32:                                     loading=sum(o.quantity * model.private_data['loading_time'] for o in visit.pickup_list),
33:                                     leave=leave, completion={o.id: arrival for o in visit.delivery_list}))
34:         return leave
35: 
36:     # Ghi chú: Đưa lần đến tiếp theo vào heap; serial giúp phá hòa sự kiện cùng thời điểm.
37:     def enqueue(vehicle, index, arrival):
38:         nonlocal serial
39:         serial += 1
40:         heapq.heappush(queue, (max(now, arrival), arrival, serial, vehicle, index))
41: 
42:     # Ghi chú: Cộng thời gian di chuyển từ điểm vừa phục vụ và lên lịch visit kế tiếp.
43:     def next_visit(vehicle, index, factory, departure):
44:         route = vehicle.next_visits
45:         if index < len(route):
46:             dest = route[index].location.id
47:             travel = 0 if factory == dest else model.private_data['travel_times'][(factory, dest)]
48:             enqueue(vehicle, index, departure + travel)
49: 
50:     # Reserve ports for actual ongoing services before scheduling waiters.
51:     for v in vehicles:
52:         if not v.is_at_location:
53:             continue
54:         cur = v.current_visit
55:         if cur.service_start_time is not None and cur.service_finish_time is None:
56:             leave = record(v, cur, cur.arrival_time, cur.service_start_time)
57:             if leave < now:
58:                 raise ValueError(f'{v.id}: inconsistent service snapshot')
59:             port = ports[cur.location.id]
60:             if not port:
61:                 raise ValueError('No ports')
62:             # Initialized slots are all now; consume one per occupied port.
63:             try:
64:                 port[port.index(now)] = leave
65:             except ValueError as exc:
66:                 raise ValueError('Too many ongoing services for dock capacity') from exc
67:             next_visit(v, 0, cur.location.id, leave)
68:     for p in ports.values():
69:         heapq.heapify(p)
70:     for v in vehicles:
71:         if v.is_at_location:
72:             cur = v.current_visit
73:             if cur.service_start_time is None:
74:                 enqueue(v, -1, cur.arrival_time)
75:             elif cur.service_finish_time is not None:
76:                 next_visit(v, 0, cur.location.id, now)
77:         elif v.has_next_visit:
78:             previous = v.previous_visit
79:             dest = v.next_visits[0].location.id
80:             origin = previous.location.id
81:             travel = 0 if origin == dest else model.private_data['travel_times'][(origin, dest)]
82:             enqueue(v, 0, previous.departure_time + travel)
83:     # Ghi chú: Xử lý lần đến sớm nhất và chọn dock rảnh sớm nhất; xe có thể phải chờ dock trước khi phục vụ.
84:     while queue:
85:         _, arrival, _, v, index = heapq.heappop(queue)
86:         visit = v.current_visit if index == -1 else v.next_visits[index]
87:         port = ports[visit.location.id]
88:         start = max(arrival, heapq.heappop(port))
89:         leave = record(v, visit, arrival, start)
90:         heapq.heappush(port, leave)
91:         next_visit(v, index + 1, visit.location.id, leave)
92:     return rows
```

## `dpdp_gp.py`

### Lines 136-179

```python
136:     # Ghi chú: Kiểm cây và khởi tạo bộ đếm cho các lần chấm điểm candidate.
137:     def __init__(self, tree):
138:         validate_tree(tree, Limits(6, 63))
139:         self.tree = tree
140:         self.stats = dict(evaluations=0, protected_divisions=0, saturations=0, numeric_errors=0)
141: 
142:     # Ghi chú: Tính điểm xếp hạng từ đúng năm feature; điểm nhỏ hơn được ưu tiên, đây chưa phải điểm J của rollout.
143:     def __call__(self, features, vehicle_num=None):
144:         # vehicle_num is the baseline call signature, NOT a GP terminal.
145:         # Only the whitelisted scalars below are visible to evaluation.
146:         self.stats['evaluations'] += 1
147:         # Ghi chú: Từ chối NaN/vô cực và chặn độ lớn tại 1e12 để kiểm soát phép tính của cây.
148:         def safe(value):
149:             if not math.isfinite(value):
150:                 raise NumericTreeError('nonfinite arithmetic/feature')
151:             if abs(value) > 1e12:
152:                 self.stats['saturations'] += 1
153:                 return math.copysign(1e12, value)
154:             return value
155:         # Ghi chú: Tính cây đệ quy; phép chia có mẫu gần 0 trả về tử số theo numeric policy.
156:         def evaluate(node, values):
157:             if node.op == 'feature':
158:                 return values[node.value]
159:             if node.op == 'const':
160:                 return safe(float(node.value))
161:             a, b = (evaluate(child, values) for child in node.args)
162:             if node.op == '+':
163:                 return safe(a+b)
164:             if node.op == '-':
165:                 return safe(a-b)
166:             if node.op == '*':
167:                 return safe(a*b)
168:             if abs(b) <= NUMERIC_POLICY['epsilon']:
169:                 self.stats['protected_divisions'] += 1
170:                 return a
171:             return safe(a/b)
172:         try:
173:             if set(features) != set(FEATURES):
174:                 raise NumericTreeError('feature schema mismatch')
175:             values = {f: safe(float(features[f])) for f in FEATURES}
176:             return evaluate(self.tree, values)
177:         except (ArithmeticError, ValueError, TypeError) as exc:
178:             self.stats['numeric_errors'] += 1
179:             raise NumericTreeError(str(exc)) from exc
```

## `dpdp_contract.py`

### Lines 90-183

```python
90:     def check(self, snapshot, raw, plans=None):
91:         if self.completed:
92:             raise CommitmentError('contract already finalized')
93:         if self.history and snapshot.now < self.history[-1]['simulation_seconds']:
94:             raise CommitmentError('TIME_REVERSED')
95:         objects = snapshot.objects
96:         universe = set(objects)
97:         if not set(self.requests) <= universe:
98:             raise CommitmentError('REQUEST_LOSS: previously observed item disappeared')
99:         for i, order in objects.items():
100:             if i in self.requests and self.spec(order) != self.requests[i]:
101:                 raise CommitmentError(f'REQUEST_CHANGED: {i}')
102:             if order.release_date > snapshot.now:
103:                 raise CommitmentError(f'UNRELEASED_ITEM: {i}')
104:             if order.is_rejected or order.is_canceled:
105:                 raise CommitmentError(f'SERVICE_PROMISE_CANCELLED: {i}')
106:             if i in self.promised and not order.is_accepted:
107:                 raise CommitmentError(f'ACCEPTANCE_REVERSED: {i}')
108:             if i in self.delivered and not order.is_delivered:
109:                 raise CommitmentError(f'DELIVERY_REVERSED: {i}')
110:             if i in self.picked:
111:                 actual = (order.pickup_vehicle.id if order.pickup_vehicle else None, order.pickup_time)
112:                 if not order.is_picked_up or actual != self.picked[i]:
113:                     raise CommitmentError(f'PHYSICAL_OWNERSHIP_CHANGED: {i}')
114:         physical_owners = {i: v for v, state in snapshot.fleet.items() for i in state.carrying}
115:         for i, order in objects.items():
116:             if order.is_under_delivery and physical_owners.get(i) != (
117:                     order.pickup_vehicle.id if order.pickup_vehicle else None):
118:                 raise CommitmentError(f'PHYSICAL_STACK_MISSING_OR_WRONG_OWNER: {i}')
119:         if set(raw['vehicles']) - set(snapshot.fleet):
120:             raise CommitmentError('UNKNOWN_VEHICLE')
121:         if any(d is not None and d.get('current_visit') is not None for d in raw['vehicles'].values()):
122:             raise CommitmentError('runner policies must preserve current work')
123:         newly_accepted = set()
124:         for i, decision in raw['orders'].items():
125:             if i not in universe:
126:                 raise CommitmentError(f'UNKNOWN_REQUEST: {i}')
127:             if decision['status'] != 'accepted':
128:                 raise CommitmentError(f'SERVICE_PROMISE_CANCELLED: {i}')
129:             if objects[i].is_delivered:
130:                 raise CommitmentError(f'ACCEPT_DELIVERED: {i}')
131:             newly_accepted.add(i)
132:         plans = plans_from_raw(snapshot, raw) if plans is None else plans
133:         admitted = snapshot.admitted(plans)
134:         # This complete-plan validator is unchanged: no published item or
135:         # physically committed load can lack its remaining service.
136:         snapshot.check(plans, admitted)
137:         if not newly_accepted <= admitted:
138:             raise CommitmentError('accepted item missing from returned plan')
139:         delivered = set(snapshot.delivered)
140:         required = set()
141:         for state in snapshot.fleet.values():
142:             required.update(state.carrying)
143:             if state.current:
144:                 required.update(state.current.pickups)
145:                 required.update(state.current.deliveries)
146:         committed = required - delivered
147:         if not committed <= admitted:
148:             raise CommitmentError('COMMITTED_SERVICE_MISSING')
149:         # Ghi chú: Phân biệt tuyến dự kiến với hàng đã cam kết thực hiện; item chưa pickup có thể còn tentative.
150:         tentative = admitted - delivered - committed
151:         # Ghi chú: Yêu cầu chưa đưa lên tuyến vẫn nằm trong ledger dưới trạng thái pending, không bị bỏ khỏi nghĩa vụ phục vụ.
152:         pending = universe - delivered - committed - tentative
153:         if any(objects[i].is_picked_up for i in pending):
154:             raise CommitmentError('PICKED_ITEM_PENDING')
155:         states = dict(delivered=delivered, committed=committed, tentative=tentative, pending=pending)
156:         # A fitting original order cannot be divided between publication and
157:         # pending work, then picked in separate batches across later epochs.
158:         capacity = Decimal(str(next(iter(snapshot.fleet.values())).capacity))
159:         groups = {}
160:         for i, item in snapshot.items.items():
161:             groups.setdefault(item.order, set()).add(i)
162:         for order, ids in groups.items():
163:             if Decimal(str(snapshot.demands[order])) <= capacity and ids & pending and ids - pending:
164:                 raise CommitmentError(f'ORDER_SPLIT: fitting order partly omitted: {order}')
165:         members = [i for ids in states.values() for i in ids]
166:         if len(members) != len(set(members)) or set(members) != universe:
167:             raise CommitmentError('REQUEST_ACCOUNTING: each request must occur exactly once')
168:         return dict(simulation_seconds=snapshot.now, observed_items=len(universe),
169:                     states={k: sorted(v) for k, v in states.items()},
170:                     promised_items=sorted(self.promised | newly_accepted |
171:                                           {i for i, o in objects.items() if o.is_accepted}))
172: 
173:     # Ghi chú: Sau khi check thành công, cập nhật sổ yêu cầu và lịch sử cam kết một lần cho decision.
174:     def record(self, snapshot, raw, plans=None):
175:         event = self.check(snapshot, raw, plans)
176:         for i, order in snapshot.objects.items():
177:             self.requests.setdefault(i, self.spec(order))
178:             if order.is_picked_up:
179:                 self.picked[i] = (order.pickup_vehicle.id, order.pickup_time)
180:         self.promised.update(event['promised_items'])
181:         self.delivered.update(snapshot.delivered)
182:         self.history.append(event)
183:         return event
```

## `run_dpdp_insertion.py`

### Lines 79-93

```python
79: def guard_raw_decision(model, raw):
80:     snapshot = Snapshot.observe(model)
81:     plans = plans_from_raw(snapshot, raw)
82:     admitted = snapshot.admitted(plans)
83:     newly_accepted = {i for i, value in raw['orders'].items() if value['status'] == 'accepted'}
84:     if not newly_accepted <= admitted:
85:         raise ValueError('accepted item missing from route')
86:     snapshot.check(plans, admitted)
87:     contract = getattr(model, 'commitment_contract', None)
88:     if contract is not None:
89:         contract.record(snapshot, raw, plans)
90:     writer = getattr(model, 'audit_trace_writer', None)
91:     if writer is not None:
92:         writer.decision(snapshot, raw, plans)
93:     return plans
```

### Lines 151-205

```python
151:     # Ghi chú: Tại mỗi kỳ định tuyến: gọi policy, kiểm decision qua guard và đo thời gian tính toán thực.
152:     def routing_callback(self):
153:         start = perf_counter()
154:         decision_index = len(self.decision_times) + 1
155:         self.active_decision_started = start
156:         decision_started_utc = datetime.now(timezone.utc).isoformat()
157:         if getattr(self, 'stage_trace_path', None):
158:             append_stage_trace(self.stage_trace_path, dict(schema='dpdp-smoke-decision-v1',event='START', algorithm=self.mode,
159:                 partition=self.stage_partition, decision_index=decision_index,
160:                 simulation_seconds=self.env.now, wall_started_utc=decision_started_utc,
161:                 elapsed_wall_seconds=perf_counter()-self.stage_started))
162:         try:
163:             if self.mode == 'vnsme':
164:                 raw = self.policy.decide(self, remaining=self.wall_deadline-perf_counter())
165:             elif self.mode == 'gp':
166:                 raw = self.policy.decide(self)
167:             else:
168:                 directory = self.run_dir / 'interaction'
169:                 vehicle, ongoing, unallocated, destination, route = [str(directory / name) for name in (
170:                     'vehicle_info.json', 'ongoing_order_items.json', 'unallocated_order_items.json',
171:                     'output_destination.json', 'output_route.json')]
172:                 raw = dpdp_module_routing(self, get_dpdp_state(self), vehicle, unallocated, ongoing,
173:                                          destination, route, 'routing.demo_algorithm', 'routing',
174:                                          vehicle, ongoing, unallocated, destination, route)
175:             guard_raw_decision(self, raw)
176:         except BaseException as exc:
177:             if getattr(self, 'stage_trace_path', None):
178:                 append_stage_trace(self.stage_trace_path, dict(schema='dpdp-smoke-decision-v1',event='ERROR',
179:                     algorithm=self.mode,partition=self.stage_partition,decision_index=decision_index,
180:                     simulation_seconds=self.env.now,wall_started_utc=decision_started_utc,
181:                     elapsed_wall_seconds=perf_counter()-self.stage_started,status='error',
182:                     completed_decisions=len(self.decision_times),stop_reason=f'{type(exc).__name__}: {exc}'))
183:             self.active_decision_started = None
184:             raise
185:         wall_seconds=perf_counter()-start
186:         self.decision_times.append(dict(simulation_seconds=self.env.now,
187:                                         wall_seconds=wall_seconds, guard_passed=True))
188:         if getattr(self, 'stage_trace_path', None):
189:             profile = None
190:             policy_decisions = getattr(self.policy, 'decisions', None)
191:             if self.mode == 'gp' and policy_decisions:
192:                 profile = insertion_profile_payload(policy_decisions[-1])
193:             append_stage_trace(self.stage_trace_path, dict(schema='dpdp-smoke-decision-v1',event='END', algorithm=self.mode,
194:                 partition=self.stage_partition, decision_index=decision_index,
195:                 simulation_seconds=self.env.now, wall_started_utc=decision_started_utc,
196:                 wall_ended_utc=datetime.now(timezone.utc).isoformat(), decision_elapsed_seconds=wall_seconds,
197:                 elapsed_wall_seconds=perf_counter()-self.stage_started, status='completed',
198:                 completed_decisions=len(self.decision_times), stop_reason=None, profile=profile))
199:         self.active_decision_started = None
200:         if getattr(self, 'max_decision_points', None) == len(self.decision_times):
201:             # Do not raise inside routing_callback: dvrpsim wraps callback
202:             # exceptions as RoutingError. Let the simulator accept this
203:             # guarded decision, then stop from the outer event loop.
204:             self.smoke_stop_requested = True
205:         return raw
```

### Lines 243-247

```python
243: def append_stage_trace(path, event):
244:     with Path(path).open('a', encoding='utf-8') as out:
245:         out.write(json.dumps(event, sort_keys=True)+'\n'); out.flush()
246:         import os
247:         os.fsync(out.fileno())
```

### Lines 397-448

```python
397:         while model.env.peek() != float('inf'):
398:             step_simulation_event(model, start, args.wall_seconds, args.max_simulation_seconds)
399:         if perf_counter()-start > args.wall_seconds:
400:             raise TimeoutError('run wall-time limit reached; run invalid')
401:         model.on_simulation_finish()
402:         if len(list(model.delivered_orders)) != len(probdata['orders']):
403:             raise ValueError('not all requested items delivered')
404:         if model.commitment_contract is not None:
405:             model.commitment_contract.finish(Snapshot.observe(model), set(probdata['orders']))
406:         simulation_wall_seconds = perf_counter()-start
407:         for handler in model.log.logger.handlers:
408:             handler.flush()
409:         # Ghi chú: Chỉ chấm điểm sau khi đã giao đủ item và qua cổng hoàn tất contract.
410:         score = verify(directory/'simulation.log', orders, vehicles, routes)
411:         if perf_counter()-start > args.wall_seconds:
412:             raise TimeoutError('run wall-time limit reached during final scoring; run invalid')
413:         valid = True
414:     except SmokeLimitReached:
415:         partial_stop = True
416:         error = None
417:     except Exception as exc:
418:         score = None
419:         error = f'{type(exc).__name__}: {exc}'
420:         dump(directory/'failure.json', dict(error=error, traceback=traceback.format_exc()))
421:     elapsed = perf_counter()-start
422:     policy_decisions = model.policy.decisions if model.policy else []
423:     dump(directory/'decisions.json', dict(timings=model.decision_times, insertion=policy_decisions))
424:     if model.commitment_contract is not None:
425:         dump(directory/'commitments.json', model.commitment_contract.export())
426:     summary = dict(valid=valid, error=error, total_wall_seconds=elapsed,
427:                    status='SMOKE_COMPLETED' if partial_stop else 'COMPLETED' if valid else 'INVALID',
428:                    partial=partial_stop, stop_reason='decision_limit' if partial_stop else error,
429:                    simulation_wall_seconds=locals().get('simulation_wall_seconds'),
430:                    simulation_finish_seconds=model.env.now, vehicles=len(list(model.vehicles)),
431:                    original_orders=len({o.original_id for o in model.orders}),
432:                    observed_items=len(list(model.orders)), completed_items=len(list(model.delivered_orders)),
433:                    completed_original_orders=sum(all(o.is_delivered for o in model.orders if o.original_id == original)
434:                        for original in {o.original_id for o in model.orders}),
435:                    decision_count=len(model.decision_times),
436:                    candidates_examined=sum(d['examined'] for d in policy_decisions),
437:                    candidates_rejected=sum(d['rejected'] for d in policy_decisions),
438:                    deferred_groups=sum(len(d['deferred']) for d in policy_decisions),
439:                    decision_wall_seconds_total=sum(d['wall_seconds'] for d in model.decision_times),
440:                    decision_wall_seconds_max=max((d['wall_seconds'] for d in model.decision_times), default=0),
441:                    gp_evaluation=model.ranker.stats if model.ranker else None,
442:                    score=score, contract_version=args.contract_version,
443:                    contract_complete=model.commitment_contract.completed if model.commitment_contract is not None else None)
444:     dump(directory/'result.json', summary)
445:     for handler in model.log.logger.handlers:
446:         handler.close()
447:     print(json.dumps(summary, indent=2, default=str))
448:     return 0 if partial_stop else 0 if valid else 1
```

## `dpdp_v3_trace.py`

### Lines 14-28

```python
14:     def decision(self,snapshot,raw,plans):
15:         items={}
16:         for item,order in snapshot.objects.items():
17:             items[item]=dict(original_id=order.original_id,quantity=order.quantity,
18:                 pickup=order.pickup_location.id,delivery=order.delivery_location.id,
19:                 release=order.release_date,due=order.due_date,accepted=order.is_accepted,
20:                 picked=order.is_picked_up,delivered=order.is_delivered,
21:                 pickup_vehicle=order.pickup_vehicle.id if order.pickup_vehicle else None,
22:                 pickup_time=order.pickup_time,delivery_time=order.delivery_time)
23:         event=dict(kind='decision',time=snapshot.now,items=items,
24:             fleet={key:asdict(value) for key,value in snapshot.fleet.items()},
25:             previous_plans={key:asdict(value) for key,value in snapshot.plans.items()},
26:             published_plans={key:asdict(value) for key,value in plans.items()},raw=raw)
27:         with self.path.open('a',encoding='utf-8') as out:
28:             out.write(json.dumps(event,sort_keys=True,allow_nan=False)+'\n')
```

## `verify_dpdp_score.py`

### Lines 83-199

```python
83: def aggregate_score(item_to_order, deadlines, completions, distances):
84:     """Completions are (item_id, arrival_seconds); reject duplicates, never hide them."""
85:     require(bool(distances), 'No vehicles')
86:     counts = Counter(item for item, _ in completions)
87:     expected = Counter(item_to_order.keys())
88:     require(counts == expected,
89:             f'Missing, duplicate or unknown delivery items: {dict(counts - expected)}; '
90:             f'missing: {list((expected - counts).elements())}')
91:     require(set(item_to_order.values()) == set(deadlines), 'Original-order mapping mismatch')
92:     latest = {}
93:     for item, time in completions:
94:         order = item_to_order[item]
95:         # Ghi chú: Một đơn gốc hoàn tất khi item cuối cùng đến nơi giao; không cộng trễ riêng cho từng item.
96:         latest[order] = max(latest.get(order, Decimal(0)), number(time))
97:     tardiness = {order: max(Decimal(0), latest[order] - number(due))
98:                  for order, due in deadlines.items()}
99:     total_distance = sum((number(d) for d in distances.values()), Decimal(0))
100:     average = total_distance / len(distances)
101:     total_tardiness = sum(tardiness.values(), Decimal(0))
102:     # Ghi chú: Đổi tổng trễ từ giây sang giờ rồi nhân hệ số phạt 10000.
103:     penalty = total_tardiness * 10000 / 3600
104:     return dict(vehicle_num=len(distances), original_orders=len(deadlines), items=len(item_to_order),
105:                 total_distance_km=total_distance, average_distance_km=average,
106:                 total_tardiness_seconds=total_tardiness,
107:                 late_original_orders=sum(t > 0 for t in tardiness.values()),
108:                 tardiness_penalty=penalty, total_score=average + penalty,
109:                 distance_by_vehicle_km=distances, tardiness_by_original_order_seconds=tardiness)
110: 
111: 
112: # Ghi chú: Đọc log độc lập, đối chiếu sự kiện và hành trình với dữ liệu gốc rồi tính điểm khi tất cả item đã giao đủ.
113: def verify(log_path, orders_path, vehicles_path, matrix_path):
114:     items, deadlines = read_orders(orders_path)
115:     vehicle_rows = csv_rows(vehicles_path)
116:     vehicle_ids = [row['car_num'] for row in vehicle_rows]
117:     require(len(set(vehicle_ids)) == len(vehicle_ids) and bool(vehicle_ids), 'Invalid vehicle IDs')
118:     matrix = {}
119:     for row in csv_rows(matrix_path):
120:         key = (row['start_factory_id'], row['end_factory_id'])
121:         value = (number(row['distance']), number(row['time']))
122:         require(key not in matrix or matrix[key] == value, f'Conflicting OD pair: {key}')
123:         matrix[key] = value
124:     raw = Path(log_path).read_bytes()
125:     log = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
126:     require(not re.search(r'ERROR|WARNING|Traceback|could not finish simulation', log), 'Log reports failure/warning')
127:     events = {kind: {} for kind in ('requested', 'picked up', 'delivered', 'adjusted')}
128:     distances = {vehicle: Decimal(0) for vehicle in vehicle_ids}
129:     at, pending = {}, {}
130:     completions, starts, finishes = [], [], []
131:     last_time = Decimal(0)
132:     depart_count = arrival_count = 0
133:     pattern = re.compile(r'^INFO\s*:\s*([\d.]+)\s*\|\s*[\d:]+\s*\|\s*(?:(V_\d+)\s*\|\s*)?(.*)$')
134:     for line_num, line in enumerate(log.splitlines(), 1):
135:         match = pattern.fullmatch(line)
136:         if not match:
137:             require(not re.match(r'^INFO\s*:\s*[\d.]+\s*\|', line), f'Malformed event at line {line_num}')
138:             continue
139:         time, vehicle, message = number(match[1]), match[2], match[3]
140:         require(time >= last_time, f'Nonmonotonic time at line {line_num}')
141:         last_time = time
142:         if vehicle:
143:             require(vehicle in distances, f'Unknown vehicle at line {line_num}: {vehicle}')
144:         if message == 'START':
145:             starts.append(time)
146:         elif message == 'FINISH':
147:             finishes.append(time)
148:         elif m := re.fullmatch(r'departed from (\S+) to (\S+)', message):
149:             require(vehicle is not None and vehicle not in pending, f'Invalid departure at line {line_num}')
150:             origin, dest = m.groups()
151:             if vehicle in at:
152:                 require(at[vehicle][0] == origin, f'Discontinuous route at line {line_num}')
153:             require(origin == dest or (origin, dest) in matrix, f'Missing OD pair: {origin}, {dest}')
154:             distance, travel = (Decimal(0), Decimal(0)) if origin == dest else matrix[(origin, dest)]
155:             distances[vehicle] += distance
156:             pending[vehicle] = (dest, time + travel)
157:             at.pop(vehicle, None)
158:             depart_count += 1
159:         elif m := re.fullmatch(r'arrived at (\S+)', message):
160:             require(vehicle in pending, f'Arrival without departure at line {line_num}')
161:             require(pending.pop(vehicle) == (m[1], time), f'Arrival/OD travel-time mismatch at line {line_num}')
162:             at[vehicle] = (m[1], time)
163:             arrival_count += 1
164:         elif m := re.fullmatch(r'order (\S+) is (requested|picked up|delivered)(?: \((\S+) -> (\S+)\))?', message):
165:             item, kind, pickup, delivery = m.groups()
166:             require(item in items, f'Unknown item: {item}')
167:             require(item not in events[kind], f'Duplicate {kind}: {item}')
168:             spec = items[item]
169:             events[kind][item] = (time, vehicle)
170:             if kind == 'requested':
171:                 require(vehicle is None and time == spec['release'], f'Request time mismatch: {item}')
172:                 require((pickup, delivery) == (spec['pickup'], spec['delivery']), f'Request OD mismatch: {item}')
173:             else:
174:                 require(vehicle in at and vehicle not in pending, f'Item event without arrival: {item}')
175:                 location = spec['pickup'] if kind == 'picked up' else spec['delivery']
176:                 require(at[vehicle][0] == location, f'Wrong service factory: {item}')
177:                 if kind == 'picked up':
178:                     require(item in events['requested'] and events['requested'][item][0] <= time,
179:                             f'Pickup before request: {item}')
180:                 else:
181:                     require(item in events['picked up'] and events['picked up'][item][0] <= at[vehicle][1],
182:                             f'Delivery arrival before pickup: {item}')
183:                     require(events['picked up'][item][1] == vehicle, f'Pickup/delivery vehicle mismatch: {item}')
184:                     completions.append((item, at[vehicle][1]))
185:         elif m := re.fullmatch(r'delivery time of order (\S+) has been set to ([\d.]+)', message):
186:             item, adjusted = m.groups()
187:             require(item in events['delivered'] and item not in events['adjusted'], f'Invalid adjustment: {item}')
188:             require(vehicle in at and events['delivered'][item][1] == vehicle, f'Adjustment vehicle mismatch: {item}')
189:             require(number(adjusted) == at[vehicle][1], f'Adjustment not equal to actual arrival: {item}')
190:             events['adjusted'][item] = (time, vehicle)
191:     require(starts == [Decimal(0)] and len(finishes) == 1 and finishes[0] == last_time, 'Invalid START/FINISH')
192:     require(not pending and depart_count == arrival_count, 'Unfinished vehicle legs')
193:     for kind, values in events.items():
194:         require(set(values) == set(items), f'Missing {kind} events: {sorted(set(items) - set(values))}')
195:     result = aggregate_score({item: spec['order'] for item, spec in items.items()}, deadlines, completions, distances)
196:     result.update(valid=True, finish_seconds=finishes[0], verified_legs=depart_count,
197:                   completion_definition='arrival at delivery factory, before queue/docking/unloading',
198:                   assumptions_and_limits=LIMITATIONS)
199:     return result
```

## `src/dvrpsim/utils/updaters.py`

### Lines 7-32

```python
7: def periodic_updater( model:Model, step:SimTime, stop_after_last_order_request:bool= True ) -> Generator[Event, Any, None]:
8:     """
9:     A simple method to impose decision points (i.e., to call routing algorithm) at given time steps.
10: 
11:     Usage:
12:         model.env.process( periodic_updater( model, step, ... ) )
13:     
14:     :param Model   model: associated model
15:     :param SimTime step:  time step
16:     :param bool stop_after_last_order_request: should the method stop after all orders are requested?
17: 
18:     :rtype: Iterator[Event]
19:     """
20:     while True:
21:         # check termination criteria
22:         if model.all_orders_are_requested.processed and stop_after_last_order_request:
23:             break
24:             
25:         if model.all_orders_are_requested.processed and not any(model.open_orders):
26:             break
27: 
28:         # impose decision point
29:         model.request_for_routing()
30: 
31:         # go to the next fixed decision point
32:         yield model.env.medium_timeout( step )
```

## `src/dvrpsim/model.py`

### Lines 265-329

```python
265:     def _routing( self ) -> Generator[Event,Any,None]:
266:         """
267:         Main process for routing.
268:         """
269:         yield self.env.high_timeout(0) # dummy event to wait for other events happening at the same time
270: 
271:         # init
272:         finish_event = self._requested_routing_finished
273:         self._requested_routing_finished = None
274:         
275:         if self._routing_in_progress:
276:             raise SimulationError( 'routing is already in progress' ) # TODO policy
277: 
278:         self.epoch += 1
279:         
280:         # log
281:         self.log.on_routing_start()
282: 
283:         # callback
284:         self.on_routing_start()
285: 
286:         # routing
287:         yield self.env.high_timeout(0) # dummy event to avoid conflicts with possible interruptions in the previous callback
288: 
289:         self._routing_in_progress = True
290:         
291:         elapsed_seconds = 0
292:         
293:         # callback: routing
294:         decision = None
295:         
296:         try:
297:             start_time = time.time()            
298:             decision = self.routing_callback()
299:             elapsed_seconds = time.time() - start_time
300: 
301:         except Exception as exc:
302:             raise RoutingError( f'problem with routing: {exc}' )
303:         
304:         # create event
305:         yield self.env.process( self._simulate_elapsed_routing_time(elapsed_seconds) )
306: 
307:         self._routing_in_progress = False
308: 
309:         # log
310:         self.log.on_routing_finish()
311: 
312:         # callback
313:         self.on_routing_finish( decision )
314: 
315:         # decision enforcement
316:         self._enforce_decision( decision )
317: 
318:         # set routing finished
319:         finish_event.succeed()
320: 
321:     def _simulate_elapsed_routing_time( self, elapsed_seconds:float ) -> Generator[Event,Any,None]:
322:         """
323:         This method can be used to convert the real execution time of decision making to simulation time.
324: 
325:         By default, decision making is instantaneous.
326: 
327:         :param float elapsed_seconds: elapsed seconds in real time
328:         """
329:         yield self.env.low_timeout( delay= 0 )
```
