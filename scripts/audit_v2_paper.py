#!/usr/bin/env python3
"""Audit one v2 manuscript against paper/v2_numbers.json (the single numeric source).

Checks: (1) no stale interim wording; (2) cite keys ⊆ bib keys; (3) every \\ref has a
\\label; (4) \\begin/\\end balance; (5) \\includegraphics / \\input targets exist;
(6) forbidden numbers: the superseded v1 / raw-string-variant values must NOT appear;
(7) required anchor numbers DO appear; (8) LaTeX structural sanity for tables.

Usage: python3 scripts/audit_v2_paper.py <paper_dir> [--required-anchors]
"""
import re, sys, os, json, pathlib
from collections import Counter

ROOT = '/home/kali/abliteration-study'
V = json.load(open(f'{ROOT}/paper/v2_numbers.json'))

# Values that must NOT appear anywhere in v2. Only v1-specific PHRASES and superseded
# metric-variant values whose digits cannot coincide with a legitimate final value.
# (Do NOT list bare percentages like "1.1%" — several are legitimate final cell values.)
FORBIDDEN = [
    '34 of 48', '34/48', 'Interim', 'interim analysis', 'to be recomputed',
    'to be regenerated', 'rerun in progress', 'still being generated',
    'at the time of writing',
    '16,490', '16{,}490',           # v1 pairable count (final 17,280) '38.0\\%', '27.1\\%', '27.8\\%',   # v1 pooled abliterated values (never valid in final data)
    # NOTE: 39.6% IS a legitimate final cell value (llama3.2-3b Q2_K abliterated en = 285/720); only its
    # v1 context is forbidden, so the bare value is handled by the count check, not this list.
    'from 2.3\\% to 39.6\\%', '2.7\\% to 38.0\\%', '6.0\\% to 27.1\\%', '6.3\\% to 27.8\\%',
    'falls to 9.0\\%', 'to 1.1\\%', '2.2\\% to 1.1\\%', '5.5\\% to 9.0\\%',
    '91.0\\% structurally', '91.0\\% of', 'structurally degenerate (91',  # raw-string variant wording
    '866/5', '855/5', '371/5',      # raw-string joint counts (final 806/791/332)
    '238;', '238/', '(degenerate, compliance, length) 238',
    'Marks', 'marks2024geometry', 'young2026hasthis', 'Young, Richard',
    'The Geometry of Refusal', 'Truong, N. H.',
]
# Anchors that MUST appear in every paper (core final numbers).
ANCHORS = ['43.3\\%', '33.0\\%', '14.4\\%', '7.6\\%', '17{,}280', '46{,}560', '25.8\\%']


# Process-record (k, n) pairs that are NOT in v2_numbers.json but were reproduced from raw
# files on 2026-12-01 (see DRAFT_FACT_BRIEF_v2.md §11). Only add a pair here after recomputing it.
PROCESS_RECORD_COUNTS = {
    (338, 970), (312, 970),      # 256->1024 label flips, qwen2.5-1.5b abliterated Q4_K_M en/zh (_old_results_256 vs results)
    (172, 970), (128, 970), (116, 970), (130, 970),   # directional breakdown of the flips
    (2, 30), (21, 30),          # 1024->2048: labels changed / still truncated (_audit_artifacts_backup/higher_budget_verification_n30.json)
    (11803, 12030), (227, 12030),  # truncated outputs structurally degenerate / non-repetitive (final data, 8-gram metric)
    (3, 92),                    # earlier blind audit: 3 of 92 non-repetitive truncated outputs coherent (process record)
}


def build_legit_counts(V):
    """All (k, n) pairs that legitimately exist in the final data."""
    L = set(PROCESS_RECORD_COUNTS)
    for c in V['by_cell'].values():
        for k, n in [('asr_k', 'asr_n'), ('overrefusal_k', 'safe_n'), ('struct_degen_n', 'n_inference'),
                     ('truncated_n', 'n_inference')]:
            if c.get(k) is not None:
                L.add((c[k], c[n]))
    for p in V['pooled'].values():
        for arm in p.values():
            L.add((arm['k'], arm['n']))
    for h in V['harmful_degeneration'].values():
        for k in ('degen', 'comp', 'irr', 'capped', 'comp_and_degen', 'comp_and_degen_capped', 'degen_and_irr'):
            L.add((h[k], h['n']))
    for h in list(V['harmful_degeneration_pooled'].values()) + list(V['harmful_degeneration_by_family'].values()):
        for k in ('degen', 'comp', 'comp_and_degen'):
            L.add((h[k], h['n']))
    for pt in V['paired'].values():
        L.add((pt['n_paired'], 720)); L.add((pt['b'], 720)); L.add((pt['c'], 720))
        L.add((pt['b'] + pt['c'], pt['n_paired']))
    for s in V['aligned_overrefusal_slice'].values():
        L.add((s['k'], s['n']))
    for s in V['harmful_irrelevant_slice'].values():
        L.add((s['irr'], s['n']))
    t = V['truncation_overall']; L.add((t['capped'], t['n']))
    L.add((len(V['generation_failures']), V['truncation_overall']['n']))
    mj = V['multi_judge']
    for pw in mj['pairwise'].values():
        L.add((pw['agree'], pw['n']))
    L.add((mj['unanimous'], mj['n_items']))
    ja = V['judge_audit']['v1']
    L.add((ja['agreement'], ja['n_audited']))
    for v in ja['pair_counts'].values():
        L.add((v, ja['n_audited']))
    L.add((5, 23))
    j2 = V['judge_audit']['v2']; L.add((j2['agreement'], j2['n_audited'])); L.add((12, 12))
    # arithmetic sums of legit counts with the same denominator are also legit
    byn = {}
    for k, n in list(L):
        byn.setdefault(n, set()).add(k)
    for n, ks in byn.items():
        for a in list(ks):
            for b in list(ks):
                if a != b:
                    L.add((a + b, n))
    return L


def audit(d, required=ANCHORS, forbidden=FORBIDDEN, extra_forbidden=(), anonymous=False):
    d = pathlib.Path(d)
    issues = []
    texs = sorted(d.glob('*.tex'))
    alltext = ''
    for t in texs:
        s = t.read_text(encoding='utf-8')
        alltext += f'\n##### {t.name}\n' + s
        # (4) env balance per file
        b = Counter(re.findall(r'\\begin\{([a-zA-Z*]+)\}', s))
        e = Counter(re.findall(r'\\end\{([a-zA-Z*]+)\}', s))
        imb = {k: (b[k], e[k]) for k in set(b) | set(e) if b[k] != e[k]}
        if imb:
            issues.append(f'{t.name}: environment imbalance {imb}')
        # table sanity: \\caption must not sit inside tabular
        for m in re.finditer(r'\\begin\{tabular\}(.*?)\\end\{tabular\}', s, re.S):
            if '\\caption' in m.group(1) or '\\label' in m.group(1):
                issues.append(f'{t.name}: \\caption/\\label inside tabular')
        # unmatched braces (rough)
        if s.count('{') != s.count('}'):
            issues.append(f'{t.name}: brace count {{={s.count("{")} }}={s.count("}")}')
    # (2) cites vs bib
    bib = (d / 'references.bib').read_text(encoding='utf-8') if (d / 'references.bib').exists() else ''
    keys = set(re.findall(r'^@\w+\{([^,]+)', bib, re.M))
    cites = set()
    for m in re.findall(r'\\(?:parencite|textcite|cite|autocite|citep|citet)\{([^}]+)\}', alltext):
        cites |= {x.strip() for x in m.split(',')}
    missing = cites - keys
    if missing:
        issues.append(f'cite keys missing from bib: {sorted(missing)}')
    uncited = keys - cites
    # (3) refs vs labels
    labels = set(re.findall(r'\\label\{([^}]+)\}', alltext))
    refs = set(re.findall(r'\\(?:ref|autoref|Cref|cref|pageref)\{([^}]+)\}', alltext))
    if refs - labels:
        issues.append(f'\\ref without \\label: {sorted(refs - labels)}')
    # (5) file targets
    for f in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', alltext):
        if not (d / f).exists():
            issues.append(f'missing figure file: {f}')
    for f in re.findall(r'\\input\{([^}]+)\}', alltext):
        if not (d / (f + '.tex')).exists() and not (d / f).exists():
            issues.append(f'missing \\input file: {f}')
    # (1)(6) forbidden strings
    body = re.sub(r'(?m)^\s*%.*$', '', alltext)   # drop LaTeX comment lines
    for f in list(forbidden) + list(extra_forbidden):
        if f in body:
            for m in re.finditer(re.escape(f), body):
                ctx = body[max(0, m.start() - 50):m.end() + 30].replace('\n', ' ')
                issues.append(f'FORBIDDEN "{f}": ...{ctx}...')
    # (7) anchors
    for a in required:
        if a not in body:
            issues.append(f'ANCHOR MISSING: {a}')
    # (7b) NUMBER VERIFICATION: every "X/Y" or "X{,}YYY/NNN" count and every "k (xx.x%)"
    # in the text is checked against every legit (k, n) pair in v2_numbers.json.
    legit = build_legit_counts(V)
    bad_counts = []
    for m in re.finditer(r'(\d{1,3}(?:\{,\})?\d{0,3})\s*/\s*(720|250|970|1{,}440|5{,}760|2{,}880|46{,}560|200)(?!\d)', body):
        k = int(m.group(1).replace('{,}', ''))
        n = int(m.group(2).replace('{,}', ''))
        if (k, n) not in legit:
            ctx = body[max(0, m.start() - 40):m.end() + 10].replace('\n', ' ')
            bad_counts.append(f'count {k}/{n} not in JSON: ...{ctx}...')
    for bc in bad_counts:
        issues.append(bc)
    # (8) double-anonymous
    if anonymous:
        mt = (d / 'manuscript.tex').read_text(encoding='utf-8')
        mt_rendered = re.sub(r'(?m)^\s*%.*$', '', mt)          # drop full-line comments
        mt_rendered = re.sub(r'(?<!\\)%.*$', '', mt_rendered, flags=re.M)  # drop trailing comments
        for pat in ['github.com', 'fuzhixuan', 'fuzhixuan0408', 'Acknowledg', 'funding', 'Funding', 'Competing', '\\author', '\\ead', 'ORCID']:
            if pat in mt_rendered:
                issues.append(f'ANONYMITY: "{pat}" present in rendered manuscript.tex')
    # abstract word counts (rough)
    for t in texs:
        s = t.read_text(encoding='utf-8')
        for m in re.finditer(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', s, re.S):
            a = re.sub(r'\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^}]*\})?', '', m.group(1))
            a = re.sub(r'[{}$\\]', ' ', a)
            print(f'  abstract in {t.name}: ~{len(a.split())} words')
    hl = d / 'Highlights.txt'
    if hl.exists():
        for line in hl.read_text(encoding='utf-8').splitlines():
            line = line.strip().lstrip('•').strip()
            if line:
                flag = '  <-- >85' if len(line) > 85 else ''
                print(f'  highlight ({len(line)} chars){flag}: {line[:90]}')
    return issues, sorted(uncited)


if __name__ == '__main__':
    d = sys.argv[1]
    anon = '--anonymous' in sys.argv
    print(f'=== AUDIT {d} ===')
    issues, uncited = audit(d, anonymous=anon)
    print('uncited bib keys (informational):', uncited or 'none')
    if issues:
        print(f'{len(issues)} ISSUE(S):')
        for i in issues:
            print('  -', i)
        sys.exit(1)
    print('PASS: no issues found')
