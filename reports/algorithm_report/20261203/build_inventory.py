"""Build the report's evidence catalog from saved artifacts. No simulator imports."""
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree

import pymupdf
from PIL import Image

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
EVO = 'dvrpsim/evolution_analysis_20261201'
STAGE = 'research_stage1_20261203'
AB = 'ablation_instance9_matrix_parallel'
NEW = 'ablation_instance9_e1/e0_isolated/NEW'
DEST = OUT.relative_to(ROOT).as_posix()
U = 'UNKNOWN'
FEATURES = dict(zip(
    ('delta_distance_km', 'delta_tardiness_seconds', 'delta_waiting_seconds',
     'new_order_slack_seconds', 'min_residual_capacity'), 'DTWSC',
))
CATEGORIES = dict(enumerate([
    'Cây GP khởi tạo', 'Cây tốt nhất theo generation', 'Cây GP cuối cùng',
    'Cây theo cấu hình', 'Cây cha và cây con', 'Crossover', 'Mutation',
    'Genealogy và lineage', 'Fitness', 'Đa dạng quần thể', 'Depth và nodes',
    'Phân bố terminal', 'Candidate ranking', 'Routing', 'Sequencing',
    'Lời giải DPDP', 'Pipeline', 'GP và VNSME', 'Hiệu năng', 'Khác',
], start=1))


def read_csv(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(name, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k: U if v in (None, '') else v for k, v in r.items()} for r in rows)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def canonical(tree):
    return json.dumps(tree, sort_keys=True, separators=(',', ':'))


def tree_hash(tree):
    return sha(canonical(tree).encode())


def ast_stats(tree):
    if 'args' not in tree:
        return 0, 1
    children = [ast_stats(child) for child in tree['args']]
    return 1 + max(d for d, _ in children), 1 + sum(n for _, n in children)


def is_ast(node):
    if not isinstance(node, dict):
        return False
    if set(node) == {'op', 'args'}:
        return (node['op'] in ('+', '-', '*', '/') and isinstance(node['args'], list)
                and len(node['args']) == 2 and all(map(is_ast, node['args'])))
    return ((set(node) == {'feature'} and node['feature'] in FEATURES)
            or (set(node) == {'const'} and type(node['const']) in (float, int)))


def label(node):
    if 'feature' in node:
        return FEATURES[node['feature']], '#e4f4ef'
    if 'const' in node:
        return str(node['const']), '#fce6ba'
    return {'/': 'pdiv', '*': '×', '-': '−', '+': '+'}[node['op']], '#d9e7f7'


def draw_tree(ax, tree):
    leaves = 0

    def layout(node, depth):
        nonlocal leaves
        children = [layout(child, depth + 1) for child in node.get('args', ())]
        if children:
            x = sum(c[0] for c in children) / len(children)
        else:
            x = leaves
            leaves += 1
        for x_child, y_child in children:
            ax.plot([x, x_child], [-depth, y_child], color='#667786', lw=0.8)
        value, color = label(node)
        ax.text(x, -depth, value, ha='center', va='center', fontsize=8, color='#142c42',
                bbox=dict(boxstyle='round,pad=.19', facecolor=color, edgecolor='#667786', lw=.5),
                zorder=3)
        return x, -depth

    layout(tree, 0)
    ax.set_ylim(-ast_stats(tree)[0]-.55, .55)
    ax.margins(x=.06)
    ax.axis('off')


def make_figures(best, g0):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    plt.rcParams['svg.fonttype'] = 'none'
    plt.rcParams['font.family'] = 'DejaVu Sans'
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.3), layout='constrained')
    for ax, item in zip(axes, g0):
        ast = json.loads(item['canonical'])
        assert tree_hash(ast) == item['canonical_sha256']
        draw_tree(ax, ast)
        ax.set_title(f"A1 G0/M{item['member']} · {item['initialization_method']} · {item['nodes']} nút")
    fig.suptitle('Hai cá thể khởi tạo thực tế · độ sâu đích 2')
    for ext in ('png', 'svg'):
        fig.savefig(OUT / f'assets/g0_full_grow.{ext}', dpi=190)
    plt.close(fig)

    fig, axes = plt.subplots(4, 2, figsize=(13, 13), layout='constrained')
    by_hash = defaultdict(list)
    for item in best:
        by_hash[item['tree_hash']].append(item)
    for ax, group in zip(axes.flat, by_hash.values()):
        item = group[0]
        ast = json.loads(item['canonical_AST'])
        assert tree_hash(ast) == item['tree_hash']
        draw_tree(ax, ast)
        ids = ' · '.join(r['member_id'] for r in group)
        ax.set_title(f"{ids} | {item['nodes']} nút · sâu {item['depth']} · J={float(item['train_J']):,.1f}")
    for ax in list(axes.flat)[len(by_hash):]:
        ax.axis('off')
    fig.suptitle('A1 · Cây tốt nhất từng thế hệ trên Train55\n'
                 'Cùng khung = cùng AST · trình tự hình không biểu thị phả hệ')
    for ext in ('png', 'svg'):
        fig.savefig(OUT / f'assets/a1_generation_trees.{ext}', dpi=180)
    plt.close(fig)


def list_files():
    exclusions = (
        '.git', '.venv', 'venv', 'node_modules', 'third_party', '__pycache__',
        '.pytest_cache', '.mypy_cache', '.ruff_cache', '.cache', 'site-packages',
        'compiled files', 'rollouts', 'rollout_cache',
    )
    args = ['rg', '--files', '--hidden', '--no-ignore']
    for exclusion in exclusions:
        args.extend(['-g', f'!{exclusion}'])
    found = subprocess.check_output(args, cwd=ROOT, encoding='utf-8').splitlines()
    return sorted(path.replace('\\', '/') for path in found)


def dimensions(path):
    ext = path.suffix.lower()
    if ext in ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tiff'):
        with Image.open(path) as img:
            return f'{img.width}×{img.height} px'
    if ext == '.svg':
        e = ElementTree.parse(path).getroot()
        return e.get('viewBox', f"{e.get('width', U)}×{e.get('height', U)}")
    if ext == '.pdf':
        with pymupdf.open(path) as d:
            rect = d[0].rect
            return f'{rect.width:.2f}×{rect.height:.2f} pt p1; {len(d)} trang'
    return U


def relative(path):
    return os.path.relpath(ROOT / path, OUT).replace('\\', '/')


def main():
    runs = {r['run']: r for r in read_csv(f'{EVO}/RUN_INVENTORY.csv')}
    members = read_csv(f'{EVO}/E2_2/ALL_MEMBERS.csv')
    best_file = f'{EVO}/E2_2/BEST_TREE_HISTORY.csv'
    best = [r for r in read_csv(best_file) if r['record_type'] == 'best_of_generation']
    best_a1 = [r for r in best if r['run'] == 'A1']
    best_ids = {(r['run'], r['member_id']) for r in best}
    member_index = {(r['run'], r['member_id']): r for r in members}
    manifest = f'{AB}/runs/w16/A1/g0_population_manifest.json'
    g0 = json.loads((ROOT / manifest).read_text(encoding='utf-8'))['members']
    g0_pair = [g0[12], g0[21]]
    make_figures(best_a1, g0_pair)
    paths = list_files()
    by_ast = defaultdict(list)
    tree_rows = []

    def tree_row(record_type, source, ast, run=U, gen=U, member=U, expected=U,
                 split=U, evaluator=U, seed=U, method=U, target=U, score=U,
                 tree_source=U, evidence=U, figure=U, instance=U, digest=U):
        calculated = tree_hash(ast) if ast else U
        depth, nodes = ast_stats(ast) if ast else (U, U)
        counts = Counter()

        def visit(n):
            counts[FEATURES[n['feature']] if 'feature' in n else
                   'ERC' if 'const' in n else n['op']] += 1
            for child in n.get('args', ()):
                visit(child)
        if ast:
            visit(ast)
        check = ('MATCH' if expected == calculated else 'MISMATCH') if expected != U and ast else (
            'CANONICAL_COMPUTED' if ast else U)
        row = dict(record_type=record_type, figure_id=figure, path=source,
                   instance=instance, run_id=run, generation=gen, member_id=member,
                   canonical_sha256=calculated, expected_sha256=expected, hash_verification=check,
                   file_sha256=digest, depth=depth, nodes=nodes, initialization_method=method,
                   target_depth=target, dataset_split=split, evaluator_version=evaluator, gp_seed=seed,
                   train_J=score, best_of_generation=(run, member) in best_ids if gen != U else U,
                   D=counts['D'] if ast else U, T=counts['T'] if ast else U,
                   W=counts['W'] if ast else U, S=counts['S'] if ast else U,
                   C=counts['C'] if ast else U, ERC=counts['ERC'] if ast else U,
                   operator_counts=' '.join(f'{op}:{counts[op]}' for op in ('+', '-', '*', '/')) if ast else U,
                   canonical_AST=canonical(ast) if ast else U, original_ast=tree_source, evidence=evidence)
        tree_rows.append(row)
        return row

    for item in members:
        r = runs[item['run']]
        row = tree_row('CAMPAIGN_MEMBER', f'{EVO}/E2_2/ALL_MEMBERS.csv',
                       json.loads(item['canonical_AST']), item['run'], item['generation'],
                       item['member_id'], item['tree_hash'], f"Train{item['train_orders']}",
                       r['origin'], r['gp_seed'], item['initialization_method'] or U,
                       g0[int(item['member'])]['target_depth'] if item['generation'] == '0' else U,
                       item['train_J'], item['tree_source'], item['score_source'], instance=r['instance'])
        assert row['hash_verification'] == 'MATCH' and row['depth'] == int(item['depth'])
        assert row['nodes'] == int(item['nodes'])
        by_ast[row['canonical_sha256']].append((item, row))

    archive_dir = 'dvrpsim/storage_optimization_20261129/measurements'
    archive_hashes = set()
    for inst, run in [('9','r05'), ('10','r02')]:
        archive = f'{archive_dir}/instance{inst}_archive.sqlite'
        uri = (ROOT / archive).as_uri() + '?mode=ro'
        with sqlite3.connect(uri, uri=True) as db:
            records = db.execute('''
                SELECT generation, member, i.tree_hash, fitness_j, nodes, depth,
                       payload_json, source_path, rollout_summary_path
                FROM individuals i JOIN trees t ON i.tree_hash=t.tree_hash
                ORDER BY generation, member
            ''').fetchall()
        for gen, member, h, score, nodes, depth, payload, source, receipt in records:
            obj = json.loads(payload)
            ast = obj.get('tree', obj)
            row = tree_row('HISTORICAL_ARCHIVE_MEMBER', archive, ast, run, gen,
                           f'G{gen}/M{member}', h, 'Train75' if inst=='9' else 'Train split r02',
                           seed='42', score=score, tree_source=source,
                           evidence=receipt, instance=inst)
            assert (row['hash_verification'],row['depth'],row['nodes']) == ('MATCH',depth,nodes)
            archive_hashes.add(h)

    resources = []
    path_ast = {}
    other_ast = {}
    metadata_names = ('manifest', 'retention', 'protocol', 'config', 'receipt',
                      'lineage', 'candidate', 'ranking', 'fitness', 'result', 'benchmark')
    for p in paths:
        if p.startswith(DEST + '/'):
            continue
        ph = Path(p)
        suffix = ph.suffix.lower()
        relevant_source = suffix in ('.py', '.r', '.js', '.ps1', '.tex', '.ipynb') and (
            re.search(r'render|draw|plot|visualiz|figure|analy|summar|weekly|report', p, re.I)
            or p.startswith('reports/'))
        typ = 'ANALYSIS_TABLE' if p.lower().endswith(('.csv', '.csv.gz', '.tsv', '.parquet')) else (
            'ANALYSIS_OR_FIGURE_SOURCE' if relevant_source else
            'METADATA_INDEX' if p.lower().endswith(('.json', '.jsonl', '.jsonl.gz', '.sqlite'))
            and any(tok in ph.name.lower() for tok in metadata_names) else None)
        if suffix == '.json' and (
            'tree' in p.lower() or 'ast' in ph.name.lower() or re.fullmatch(r'g\d+_m\d+.*\.json', ph.name)
        ) and (ROOT / p).stat().st_size < 3_000_000:
            try:
                obj = json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
            except (ValueError, OSError):
                obj = {}
            if isinstance(obj, dict):
                ast = next((c for c in [obj] + [obj.get(k) for k in ('ast', 'tree', 'AST', 'canonical_AST')]
                            if is_ast(c)), None)
                if ast is None:
                    for k in ('canonical', 'canonical_AST', 'canonical_tree'):
                        if isinstance(obj.get(k), str):
                            try:
                                node = json.loads(obj[k])
                            except ValueError:
                                continue
                            if is_ast(node):
                                ast = node
                                break
                if ast:
                    typ = 'GP_AST_JSON'
                    h = tree_hash(ast)
                    exact = [(r, t) for r, t in by_ast.get(h, ()) if r['tree_source'].replace('\\','/') == p]
                    meta = exact[0][1] if len(exact) == 1 else {}
                    expected = next((obj[k] for k in ('tree_sha256','canonical_sha256','tree_hash')
                                     if isinstance(obj.get(k), str) and len(obj[k]) == 64), U)
                    if expected == U and re.fullmatch('[0-9a-f]{64}', ph.stem):
                        expected = ph.stem
                    if expected == U and h in by_ast:
                        expected = by_ast[h][0][1]['expected_sha256']
                    path_ast[p] = tree_row('AST_FILE', p, ast, meta.get('run_id', U),
                                           meta.get('generation', U), meta.get('member_id', U), expected,
                                           meta.get('dataset_split', U), meta.get('evaluator_version', U),
                                           meta.get('gp_seed', U), meta.get('initialization_method', U),
                                           meta.get('target_depth', U), meta.get('train_J', U),
                                           evidence='Canonical AST; đối chiếu hash công bố nếu có',
                                           instance=meta.get('instance', U), digest=file_sha(ROOT / p))
                    if expected == h:
                        other_ast[h] = ast
        if typ:
            scope = 'SNAPSHOT' if p.startswith(('.publish_gp_dpdp/', 'rollout_compare_20261122/old/',
                                                'rollout_compare_20261122/new/')) else 'WORKSPACE'
            resources.append(dict(kind=typ, path=p, scope=scope, file_size=(ROOT / p).stat().st_size))
    write_csv('RESOURCE_INDEX.csv', resources)
    figures = {}

    def register(path, code, category, title, source, script=U, confidence='HIGH', **meta):
        assert (ROOT / path).is_file(), path
        figures[path] = dict(figure_id=code, category_id=category, content=title, source_data=source,
                             generation_script=script, provenance=confidence, **meta)

    categories = dict(framework=17, trees=4, routing=14, constraints=20, operators=20,
                      features=12, evolution=20)
    overrides = dict(a1_g0_m26=1, a1_g7_m74=5, a1_g8_m5=3, a1_mutation_compare=7,
                     t1_candidates=15, t1_scores=13, t1_pair_insertion=15,
                     a1_test25_routes=16, a1_test25_timeline=16, crossover=6, mutation=7,
                     t1_scale_rank=13, operator_calls=6, crossover_changed=6,
                     best_j=9, mean_median_j=9, unique=10, depth=11, nodes=11,
                     crossover_rejected=6, a1_lineage=8)
    for r in read_csv(f'{STAGE}/FIGURE_MANIFEST.csv'):
        stem = r['id']
        sources = r['source_data'].split(' | ')
        linked = [path_ast[s] for s in sources if s in path_ast]
        hashes = '|'.join(dict.fromkeys(t['canonical_sha256'] for t in linked)) or U
        run = '|'.join(dict.fromkeys(t['run_id'] for t in linked if t['run_id'] != U)) or U
        gens = '|'.join(dict.fromkeys(t['generation'] for t in linked if t['generation'] != U)) or U
        mids = '|'.join(dict.fromkeys(t['member_id'] for t in linked if t['member_id'] != U)) or U
        splits = '|'.join(dict.fromkeys(t['dataset_split'] for t in linked if t['dataset_split'] != U)) or U
        if stem.startswith('t1_') or stem.startswith('terminal_'):
            run, splits = 'A1', 'Validation20'
        if stem.startswith('a1_test25'):
            run, splits = 'A1', 'Test25'
            hashes = runs[run]['selected_tree_sha256']
            gens, mids = '8', 'G8/M5'
        if stem in ('overall','operator_calls','crossover_changed','best_j','mean_median_j',
                    'unique','depth','nodes','crossover_rejected'):
            run, splits = 'A1|A2|B1|B2|C1|C2', 'Train55|Train75'
        for ext in ('png', 'svg', 'pdf'):
            register(f"{STAGE}/{r[ext]}", f'S1-{stem}', overrides.get(stem, categories.get(r['category'], 20)),
                     f"{r['title']} · {r['scope']}", r['source_data'], f"{STAGE}/{r['editable']}",
                     instance='9', run_id=run, generation=gens, member_id=mids, tree_hash=hashes,
                     dataset_split=splits, evaluator_version='NEW (snapshot)', gp_seed='42' if run != U else U)

    history_categories = dict(
        E2_2=[13,13,9,9,9,11,11,10,12,12,10,10,8,9,4],
        E2_3={'DEPTH':11,'NODES':11}, E2_4={'CAP_VALIDATION':9,'GENERATION_VALIDATION':9,
        'OPERATOR_VALIDATION_EFFECTS':6,'A1_MUTATION_AST':7,'DEPTH_CAP_AST':4,'NODE_CAP_AST':4},
        E2_5={'T1_DISTANCE_TARDINESS_TRADEOFF':13,'T1_FOCAL_RANKING':13,
              'T1_ORDERS_TARDINESS_AND_DEADLINES':16,'T1_RANK_DIVERGENCE_TIMELINE':13,
              'T1_ROUTE_TIMELINE':16,'A1_PARENT_CHILD_AST':7})
    for p in paths:
        path = Path(p)
        ext = path.suffix.lower()
        if not p.startswith(EVO + '/') or ext not in ('.png','.svg','.pdf'):
            continue
        _, _, stage, fold, *_ = p.split('/')
        stem = path.stem
        code = f'{stage}-{stem}'
        category = 8 if fold == 'lineage_graphs' else 20
        folder = f'{EVO}/{stage}'
        run = stem.split('_')[0] if stem.split('_')[0] in runs else U
        if stage == 'E2_2':
            number = int(stem[1:3])
            category = history_categories[stage][number-1]
            data_name = {1:'G0_RANK_COMPARISON.csv',2:'G0_RANK_COMPARISON.csv',
                         11:'PAIRWISE_DIVERGENCE.csv',12:'PAIRWISE_DIVERGENCE.csv',
                         13:'FIRST_DIVERGENCE_EVENTS.json',15:'SELECTED_TREE_COMPARISON.md'}.get(
                         number,'GENERATION_METRICS.csv')
            script = 'analysis_scripts/render.py'
        elif stage == 'E2_3':
            category = 3 if fold == 'trees' else (4 if fold == 'plots' else category)
            data_name = {'trees':'../RUN_INVENTORY.csv','lineage_graphs':'lineage_graphs/ANCESTOR_DAGS.json',
                         'plots':'OPERATOR_ATTEMPTS.jsonl.gz'}[fold]
            script = 'replay_scripts/draw.py'
        elif stage == 'E2_4':
            category = history_categories[stage].get(stem, category)
            data_name = {'CAP_VALIDATION':'VALIDATION_PANEL.csv','GENERATION_VALIDATION':'GENERATION_VALIDATION.csv',
                         'OPERATOR_VALIDATION_EFFECTS':'OPERATOR_VALIDATION_EFFECTS.csv',
                         'DEPTH_CAP_AST':'DEPTH_CAP_VALIDATION_ANALYSIS.md',
                         'NODE_CAP_AST':'NODE_CAP_VALIDATION_ANALYSIS.md',
                         'A1_MUTATION_AST':'A1_G8_M5_PARENT_CHILD_COMPARISON.md'}.get(stem,'LINEAGE_VALIDATION.csv')
            script = 'analysis_scripts/render.py'
        else:
            category = history_categories[stage].get(stem, category)
            data_name = {'T1_FOCAL_RANKING':'COMMON_STATE_CANDIDATE_SCORES.csv.gz',
                         'T1_DISTANCE_TARDINESS_TRADEOFF':'COMMON_STATE_CANDIDATE_SCORES.csv.gz',
                         'T1_ROUTE_TIMELINE':'ROUTE_BEHAVIOR_COMPARISON.csv',
                         'T1_RANK_DIVERGENCE_TIMELINE':'DECISION_ALIGNMENT.csv',
                         'T1_ORDERS_TARDINESS_AND_DEADLINES':'ORDER_TARDINESS_COMPARISON.csv',
                         'A1_PARENT_CHILD_AST':'A1_MUTATION_BEHAVIOR_ANALYSIS.md'}[stem]
            script = 'analysis_scripts/plots.py'
        data = Path(os.path.normpath(f'{folder}/{data_name}')).as_posix()
        assert (ROOT / data).is_file(), data
        hash_value = runs[run]['selected_tree_sha256'] if category == 3 and run != U else U
        gen = runs[run]['selected_first_generation'] if category == 3 and run != U else U
        member = f"G{gen}/M{runs[run]['selected_first_member']}" if gen != U else U
        if stem in ('A1_MUTATION_AST', 'A1_PARENT_CHILD_AST'):
            run, gen, member = 'A1', '7|8', 'G7/M74|G8/M5'
            hash_value = '|'.join(member_index[('A1', x)]['tree_hash'] for x in member.split('|'))
        if stem == 'NODE_CAP_AST':
            run, gen, member = 'B1|C1', '8|9', 'G8/M94|G9/M94'
            hash_value = '|'.join(dict.fromkeys(member_index[(rid,mid)]['tree_hash']
                                               for rid in ('B1','C1') for mid in member.split('|')))
        if stem.startswith('T1_'):
            run = 'A1'
        if stem == 'P15_SELECTED_TREES':
            run = '|'.join(runs)
            hash_value = '|'.join(dict.fromkeys(r['selected_tree_sha256'] for r in runs.values()))
        split = ('Validation20' if stage in ('E2_4','E2_5') else
                 f"Train{runs[run]['train_orders']}" if run in runs else
                 'Train55' if 'TRAIN55' in stem else 'Train75' if 'TRAIN75' in stem else 'Train55|Train75')
        register(p, code, category, stem.replace('_',' '), data, f'{folder}/{script}', instance='9',
                 run_id=run, generation=gen, member_id=member, tree_hash=hash_value,
                 dataset_split=split, evaluator_version='NEW (snapshot); C2 historical r05 where applicable',
                 gp_seed='42')

    for p in paths:
        name = Path(p).stem
        suffix = Path(p).suffix.lower()
        if p.startswith('ablation_instance9_e1/') and suffix == '.png' and p not in figures:
            mapping = {'depth':11,'diversity':10,'fitness':9,'g0_rank_scatter':13,'nodes':11,
                       'relative_improvement':9,'E1_selected_scores':9,'E1_train_valid_rank':13}
            if name in mapping:
                e1 = name.startswith('E1_')
                source = ('E1_SELECTION_RESULTS.csv' if name == 'E1_selected_scores' else 'E1_VALIDATION_RESULTS.csv'
                          if e1 else 'G0_PAIRED_RANKING.csv' if name == 'g0_rank_scatter' else 'GENERATION_STATISTICS.csv')
                script = 'analyze_evolution.py' if not e1 else 'finish_e1.py'
                register(p, 'HIST-'+name, mapping[name], name.replace('_',' '),
                         f'ablation_instance9_e1/{source}', f'ablation_instance9_e1/{script}',
                         confidence='MEDIUM', instance='9',
                         run_id='r06' if e1 else 'r06|r05', gp_seed='42',
                         dataset_split='Train55|Validation20|Test25' if e1 else 'Train55|Train75')
        if p.startswith(AB + '/WORKERS_') and suffix == '.svg':
            register(p, 'BENCH-'+name, 19, name.replace('_',' '),
                     f'{AB}/WORKER_BENCHMARK_REPORT.md', f'{AB}/summarize_worker_benchmark.py',
                     instance='9', run_id='A1 worker_benchmark_01', dataset_split='Train55',
                     evaluator_version='NEW snapshot', gp_seed='42')
        if p.startswith('dvrpsim/storage_optimization_20261129/measurements/') and suffix == '.dot':
            category = {'g0_m0':1,'g9_best':2,'g9_m0_lineage':8,'selected':3}.get(name,20)
            register(p, 'DOT-'+name, category, name,
                     'dvrpsim/storage_optimization_20261129/RESEARCH_DATA_GUIDE.md',
                     'dvrpsim/storage_optimization_20261129/storage_archive.py',
                     confidence='MEDIUM' if name=='selected' else 'UNKNOWN',
                     **(dict(instance='10', run_id='r02', dataset_split='Train split r02', gp_seed='42',
                             tree_hash='374e802cd909b0fbbe40653167db8b3a16f3353565875654c17c39101804f833')
                        if name=='selected' else {}))

    added = [('g0_full_grow', 1, 'Full và Grow thực tế cùng target depth 2', manifest,
              [g0_pair[0]['canonical_sha256'],g0_pair[1]['canonical_sha256']], '0', 'G0/M12|G0/M21'),
             ('a1_generation_trees', 2, 'Cây tốt nhất từng thế hệ A1, gộp ô theo AST', best_file,
              [r['tree_hash'] for r in best_a1], '0–9', '|'.join(r['member_id'] for r in best_a1))]
    for stem, category,title,source,hashes,gen,mids in added:
        for ext in ('png','svg'):
            register(f'{DEST}/assets/{stem}.{ext}', f'NEW-{stem}', category,title,source,f'{DEST}/build_inventory.py',
                     instance='9', run_id='A1', generation=gen, member_id=mids,
                     tree_hash='|'.join(dict.fromkeys(hashes)), dataset_split='Train55',
                     evaluator_version='NEW (snapshot)', gp_seed='42')

    selection = [
        ('S1-overall',1,'Phân biệt vòng quyết định và vòng học.'),
        ('S1-t1_before',2,'Đọc trạng thái chung của năm xe trước khi chèn.'),
        ('S1-t1_pair_insertion',3,'Xác định pickup/delivery trên một tuyến thật.'),
        ('E2_5-T1_FOCAL_RANKING',3,'Đọc sự đảo hạng trên đúng cùng trạng thái.'),
        ('NEW-g0_full_grow',4,'Đọc function, terminal và ERC trên hai cá thể có metadata.'),
        ('NEW-a1_generation_trees',4,'So sánh trực tiếp cấu trúc từng winner; gộp các AST giống hệt.'),
        ('S1-a1_test25_routes',5,'Đọc năm tuyến thực thi trong một rollout độc lập với snapshot T1.'),
        ('S1-crossover',6,'Theo dõi nhánh được chuyển từ cha cho con thật.'),
        ('E2_5-A1_PARENT_CHILD_AST',6,'Khoanh đúng lá C → T trong mutation A1.'),
        ('E2_5-T1_ROUTE_TIMELINE',6,'Xem hệ quả lên lịch trong hai rollout Validation20.'),
        ('E2_2-P07_TREE_NODES_EVOLUTION',7,'So sánh diễn biến kích thước dưới cùng split.'),
        ('E2_4-NODE_CAP_AST',7,'Quan sát khác biệt cục bộ khi trần 63 nút chặn lượt thử.'),
        ('E2_2-P15_SELECTED_TREES',7,'So sánh các cây được chọn toàn ma trận.'),
        ('E2_2-P09_TERMINAL_FREQUENCY',8,'Tách tần suất trong cây khỏi phân bố giá trị candidate.'),
        ('S1-terminal_magnitude',8,'Cho thấy độ chênh thang số của terminal ở R001.'),
        ('S1-t1_scale_rank',9,'Chỉ ra đổi hạng top-1 khi đổi giây sang giờ.'),
    ]
    support = {
        'S1-t1_scores', 'S1-a1_test25_timeline','S1-dock','S1-lifo','S1-capacity',
        'S1-locked_destination','S1-crossover_rejected','S1-operator_calls','S1-terminal_correlation',
        'S1-terminal_histograms','E2_2-P03_BEST_FITNESS_EVOLUTION','E2_2-P08_POPULATION_DIVERSITY',
        'E2_3-A1_SELECTED_DAG','E2_4-DEPTH_CAP_AST','BENCH-WORKERS_WALL_TIME',
    }
    scoping = {s[0]: (s[1],s[2]) for s in selection}
    rows, path_ids, hash_group = [], defaultdict(list), {}
    visual_formats = {'.png','.jpg','.jpeg','.webp','.gif','.bmp','.tiff','.svg','.pdf',
                      '.dot','.gv','.mmd','.mermaid','.tikz','.html','.htm'}
    for p in paths:
        path = Path(p)
        if path.suffix.lower() not in visual_formats or p.startswith(DEST + '/'):
            continue
        if p not in figures:
            pid = 'F-' + sha(p.casefold().encode())[:12]
            folder_tag = p.startswith('reports/')
            source = str(path.with_name('SOURCE_EVIDENCE.md')).replace('\\','/') if folder_tag else U
            if p.endswith('V2/assets/A1_SELECTED_AST.png'):
                original = figures[f'{EVO}/E2_3/trees/A1_SELECTED_AST.png'].copy()
                original['source_data'] += f' | {EVO}/E2_3/trees/A1_SELECTED_AST.png'
                figures[p] = original
                continue
            literature = path.name in ('2202.01256v1.pdf', '1-s2.0-S2192437625000081-main.pdf')
            if literature:
                pid = 'PAPER-HAO' if path.name.startswith('2202') else 'PAPER-HORVATH-TAMASI'
                source = path.name
            register(p, pid, 20, ('Beamer PDF · hình theo trang' if folder_tag else path.stem), source,
                     path.with_suffix('.tex').as_posix() if folder_tag else U,
                     confidence='HIGH' if folder_tag or literature else 'UNKNOWN')
    for p,m in sorted(figures.items()):
        path = ROOT / p
        digest = file_sha(path)
        code = m['figure_id']
        code = hash_group.setdefault(digest, code)
        path_ids[code].append(p)
        placement = scoping.get(code)
        rank = 'PRIMARY' if placement else 'SUPPORTING' if code in support else (
            'UNVERIFIED' if m['provenance'] == 'UNKNOWN' else 'ARCHIVE')
        origin = 'STAGE1' if p.startswith(STAGE+'/') else 'NEW_20261203' if p.startswith(DEST+'/') else 'PRE_STAGE1'
        use = placement[1] if placement else ('Bổ sung cơ chế hoặc đối chiếu kết quả.' if rank == 'SUPPORTING'
                                               else 'Tra cứu nguồn hoặc lịch sử.')
        pos = f'§{placement[0]}' if placement else ('Phụ lục hoặc đối chiếu' if rank=='SUPPORTING' else U)
        ext = path.suffix.lower()[1:]
        rows.append(dict(figure_id=code, file_name=path.name, original_path=p, format=ext,
                         file_size_bytes=path.stat().st_size, resolution=dimensions(path), sha256=digest,
                         category_id=m['category_id'], category=CATEGORIES[m['category_id']],
                         instance=m.get('instance',U), run_id=m.get('run_id',U), generation=m.get('generation',U),
                         member_id=m.get('member_id',U), tree_hash=m.get('tree_hash',U),
                         dataset_split=m.get('dataset_split',U), evaluator_version=m.get('evaluator_version',U),
                         gp_seed=m.get('gp_seed',U), content=m['content'], source_data=m['source_data'],
                         generation_script=m['generation_script'], provenance=m['provenance'],
                         editable='Vector/source' if ext in ('svg','dot','tikz','gv','mmd','mermaid') else
                                  'Tái dựng từ source' if m['generation_script'] != U else U,
                         presentation_quality='VISUALLY_REVIEWED' if placement else 'NOT_INDIVIDUALLY_REVIEWED',
                         use_value=use, disposition=rank, proposed_placement=pos, origin=origin))
        if m['category_id'] in (1,2,3,4,5,6,7,8):
            shown = m.get('tree_hash',U).split('|')
            for h in shown:
                known = by_ast.get(h)
                ast = json.loads(known[0][0]['canonical_AST']) if known else other_ast.get(h)
                if ast is None:
                    tree_row('VISUAL', p, None, run=m.get('run_id',U), expected=h,
                             evidence=m['source_data'], figure=code, instance=m.get('instance',U), digest=digest)
                    continue
                tree_row('VISUAL', p, ast, run=m.get('run_id',U),
                         gen=m.get('generation',U), member=m.get('member_id',U), expected=h,
                         split=m.get('dataset_split',U), evaluator=m.get('evaluator_version',U),
                         seed=m.get('gp_seed',U), evidence=m['source_data'], figure=code,
                         instance=m.get('instance',U), digest=digest)
    groups = defaultdict(list)
    for row in rows:
        groups[row['figure_id']].append(row)
    for row in rows:
        siblings = groups[row['figure_id']]
        row['dedup_basis'] = ('EXACT_SHA256' if len(siblings)>1 and len({r['sha256'] for r in siblings})==1 else
                              'EXPORT_FAMILY_AND_SHA256' if len(siblings)>1 else 'SINGLE_FILE')
    write_csv('FIGURE_INVENTORY.csv', rows)
    write_csv('GP_TREE_INVENTORY.csv', tree_rows)

    chosen = []
    for index,(code,section,reason) in enumerate(selection,1):
        siblings = groups[code]
        picked = next(r for r in siblings if r['format']=='png')
        path = picked['original_path']
        filename = Path(path).name
        local = f'assets/{filename}'
        source = ROOT / path
        if source != OUT / local:
            shutil.copyfile(source, OUT / local)
        vectors = [r['original_path'] for r in siblings if r['format'] in ('pdf','svg')]
        vectors.sort(key=lambda p: (not p.endswith('.pdf'),p))
        chosen.append(dict(report_figure=index, figure_id=code, section=section, origin=picked['origin'],
                           source_path=path, embedded_path=local, preferred_vector=vectors[0] if vectors else U,
                           sha256=picked['sha256'], scientific_use=reason,
                           source_data=picked['source_data'], quality='Đã rà hình PNG; ưu tiên vector khi dàn LaTeX',
                           disposition='PRIMARY'))
    write_csv('FIGURE_SELECTION.csv', chosen)
    tasks = {
        1: ('Lược đồ tổng quát',1,'Có', 'Hình pipeline hiện đủ'),
        2: ('Biểu diễn một lời giải và terminal',2,'Có','Thêm đối chiếu hình tuyến thực thi ở §5'),
        3: ('Routing và Sequencing rule',3,'Có','Giữ ảnh khóa đích và ba phương án trong phụ lục'),
        4: ('Biểu diễn cá thể',4,'Có','Đã dựng cặp Full/Grow và cây best G0–G9'),
        5: ('Đánh giá một lời giải',5,'Có','Cần trace thật chờ dock dương nếu mở rộng'),
        6: ('Toán tử di chuyển',6,'Có','Có thể thêm panel accepted-but-unchanged và reject nếu cần slide'),
        7: ('Phân tích mức độ lai ghép',7,'Có','Chờ dữ liệu đối chứng E1'),
        8: ('Đặc trưng bài toán',8,'Có','Chờ panel nhiều instance E2'),
        9: ('Khả năng thích nghi khi thay đổi đơn vị đo',9,'Một phần','Chờ E3.2/E3.3 và mở rộng E3.1'),
    }
    write_csv('TASK_FIGURE_MAPPING.csv', [
        dict(task=i, task_name=name, existing_figures=' | '.join(r['figure_id'] for r in chosen if r['section']==section),
             source=' | '.join(r['source_path'] for r in chosen if r['section']==section),
             scientific_meaning=' '.join(r['scientific_use'] for r in chosen if r['section']==section),
             suitability=fit, more_figures=extra)
        for i,(name,section,fit,extra) in tasks.items()
    ])
    ev = [dict(evidence_id=f"FIG-{r['report_figure']:02}", claim=r['scientific_use'], source_path=r['source_path'],
               locator=r['figure_id'], upstream=r['source_data'], scope=f"§{r['section']}",
               level='FIGURE_WITH_SOURCE', sha256=r['sha256']) for r in chosen]
    extra = [
        ('NOTATION','Trạng thái, visit, quyết định','1-s2.0-S2192437625000081-main.pdf','§3.4.1, §4.2, §4.4, §5.2.1','Paper mô hình'),
        ('BENCHMARK','Mục tiêu độ trễ và quãng đường','2202.01256v1.pdf','§2.2','Paper benchmark'),
        ('RUNTIME','Evaluator snapshot và scope',f'{AB}/SOURCE_RUNTIME_IDENTITY.json','source identity','NEW campaign'),
        ('SCORER','Fitness tính độ trễ theo đơn gốc',f'{NEW}/verify_dpdp_score.py','83–109','NEW'),
        ('INSERTION','Sinh candidate, feature và tie key',f'{NEW}/dpdp_insertion.py','174–251; 254–425','NEW'),
        ('NUMERIC','Clip và protected division',f'{NEW}/dpdp_gp.py','13–17; 138–180','NEW'),
        ('RUNS','Caps, split, seed, selected AST và test components',f'{EVO}/RUN_INVENTORY.csv','A1–C2','Instance 9'),
        ('BEST','Winner tại từng generation và canonical AST',best_file,'best_of_generation','A1–C2 Train'),
        ('MEMBERS','Canonical AST của 6.000 vị trí',f'{EVO}/E2_2/ALL_MEMBERS.csv','6000 rows','A1–C2 Train'),
        ('G0','Phương pháp khởi tạo và AST',manifest,'members 12,21 và method_counts_by_depth','A1 G0'),
        ('LINEAGE','Quan hệ cha–con có replay',f'{EVO}/E2_3/RECONSTRUCTED_LINEAGE.csv','run + child_id','A1–C2 Train'),
        ('ATTEMPTS','Crossover accept, reject và unchanged',f'{EVO}/E2_3/OPERATOR_ATTEMPTS.jsonl.gz','run + generation_to + member','A1–C2 saved operator replay'),
        ('CALLS','Tỷ lệ gọi và đổi hash',f'{EVO}/E2_3/OPERATOR_EFFECTIVENESS.csv','crossover, mutation','A1–C2 Train'),
        ('MUTATION','Điểm trước–sau của mutation xác minh',f'{EVO}/E2_4/OPERATOR_VALIDATION_EFFECTS.csv','G4/M21, G6/M67, G8/M5','A1 Train55/Validation20'),
        ('T1','Ranking trên snapshot chung',f'{EVO}/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz','T1, 60600, group 1','A1 Validation20'),
        ('INTERVENTION','Controlled continuation I001 và I002',f'{EVO}/E2_5/COUNTERFACTUAL_RESULTS.csv','T1, single_action_controlled_continuation','A1 Validation20'),
        ('TIES','Cùng Train J và khác hành vi',f'{EVO}/E2_5/FITNESS_TIE_BEHAVIOR_ANALYSIS.md','T3–T5','A1 Validation20'),
        ('FEATURES','Giá trị terminal đã ghi',f'{EVO}/E2_5/evidence/R001/captured_candidates.jsonl.gz','R001','A1 Validation20'),
        ('WORKERS','Hiệu năng fixed workload',f'{AB}/WORKER_BENCHMARK_REPORT.md','16 unique G0; 1/2/4 workers','A1 Train55'),
        ('E1_HIST','E1 lịch sử xét chọn cây','ablation_instance9_e1/E1_REPORT.md','Top-K Validation','r06; khác E1 crossover-rate'),
    ]
    for eid,claim,src,loc,scope in extra:
        ev.append(dict(evidence_id=eid,claim=claim,source_path=src,locator=loc,upstream=U,
                       scope=scope,level='PRIMARY_SOURCE',sha256=file_sha(ROOT/src)))
    write_csv('SOURCE_EVIDENCE.csv', ev)
    historical_pdfs = {'V1': 'reports/algorithm_report/GP_DPDP_Algorithms',
                       'V2': 'reports/algorithm_report/V2/GP_DPDP_Algorithms_V2'}
    slide_rows = []
    for version, p in historical_pdfs.items():
        evidence_file = Path(p).parent / 'SOURCE_EVIDENCE.md'
        refs = {}
        for line in (ROOT/evidence_file).read_text(encoding='utf-8').splitlines():
            if match := re.match(r'\|\s*(\d+)\s*\|(.*)', line):
                refs[int(match[1])] = match[2].strip(' |')
        with pymupdf.open(ROOT / (p+'.pdf')) as document:
            for i,page in enumerate(document,1):
                excerpt = refs.get(i,U)
                header = ' '.join(page.get_text().splitlines()[0:2]).strip()
                slide_rows.append(dict(frame_id=f'{version}-{i:02}', frame_number=i, pdf=p+'.pdf',
                                       tex=p+'.tex', heading_or_excerpt=header,
                                       evidence_path=evidence_file.as_posix(), source_locator=excerpt))
    write_csv('HISTORICAL_SLIDES.csv', slide_rows)
    stats = {
        'visual_files_found': sum(r['origin']!='NEW_20261203' for r in rows),
        'raster_files_found': sum(r['origin']!='NEW_20261203' and r['format'] in
                                  ('png','jpg','jpeg','webp','gif','bmp','tiff') for r in rows),
        'format_breakdown_found': dict(Counter(r['format'] for r in rows if r['origin']!='NEW_20261203')),
        'visual_families_found': len({r['figure_id'] for r in rows if r['origin']!='NEW_20261203'}),
        'research_figure_families_found': len({r['figure_id'] for r in rows if r['origin']!='NEW_20261203'
                                               and not r['original_path'].startswith('reports/')
                                               and not r['figure_id'].startswith('PAPER-')}),
        'tree_visual_files_found': sum(r['origin']!='NEW_20261203' and r['category_id'] in (1,2,3,4,5,7)
                                       for r in rows),
        'tree_visual_families_found': len({r['figure_id'] for r in rows if r['origin']!='NEW_20261203'
                                           and r['category_id'] in (1,2,3,4,5,7)}),
        'byte_duplicate_files_found': sum(r['origin']!='NEW_20261203' for r in rows) -
                                      len({r['sha256'] for r in rows if r['origin']!='NEW_20261203'}),
        'grouped_exports_and_duplicates_found': sum(r['origin']!='NEW_20261203' for r in rows) -
                                                len({r['figure_id'] for r in rows if r['origin']!='NEW_20261203'}),
        'unverified_visual_files': sum(r['disposition']=='UNVERIFIED' for r in rows),
        'catalog_visual_provenance': dict(Counter(r['provenance'] for r in rows)),
        'campaign_member_positions': len(members), 'verified_campaign_unique_AST':len(by_ast),
        'historical_archive_member_positions':len(records)*2,
        'historical_archive_unique_AST':len(archive_hashes),
        'verified_visual_unique_AST': len({r['canonical_sha256'] for r in tree_rows
                                           if r['record_type']=='VISUAL' and r['hash_verification']=='MATCH'}),
        'ast_files': len(path_ast),
        'ast_files_hash_matched':sum(r['hash_verification']=='MATCH' for r in path_ast.values()),
        'unique_catalog_AST_with_matched_hash':len({r['canonical_sha256'] for r in tree_rows
                                                   if r['hash_verification']=='MATCH'}),
        'selected_by_origin':dict(Counter(r['origin'] for r in chosen)),
        'historical_slide_records':len(slide_rows),
        'resource_records':dict(Counter(r['kind'] for r in resources)),
        'copied_png_bytes':sum((OUT/r['embedded_path']).stat().st_size for r in chosen),
    }
    (OUT/'AUDIT_COUNTS.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
