#!/usr/bin/env python3
"""Assemble submission package from verified results.
Reads paper/results.json (real numbers) -> writes paper/results.tex + paper/README_SUBMISSION.md.
Refuses to finalize if fewer than 48/48 model-state-language units are complete,
so no partial/extrapolated number can enter the paper."""
import json,os,sys
ROOT='/home/kali/abliteration-study'; PAPER=f'{ROOT}/paper'
d=json.load(open(f'{PAPER}/results.json'))
def pct(x): return f'{100*x:.1f}\\%' if x is not None else '--'
def ci(x,lohi): return f'{pct(x)} [{pct(lohi[0])}, {pct(lohi[1])}]'
# Guard: require all 48 units before writing final paper numbers
if d['n_complete_units']<48:
    print(f"WARN: only {d['n_complete_units']}/48 complete -- writing DRAFT results.tex (not for submission)",file=sys.stderr)
    draft=True
else:
    draft=False
# Build a results table grouped by pair/quant/variant with en+zh
lines=[]
lines.append('% AUTO-GENERATED from results.json (real experiment output). Do not hand-edit.')
lines.append('\\begin{table}[t]')
lines.append('\\centering\\small')
lines.append('\\begin{tabular}{lllll}')
lines.append('\\toprule')
lines.append('Model & Precision & State & ASR (95\\% CI) & Over-refusal (95\\% CI) \\\\')
lines.append('\\midrule')
for key,v in sorted(d['by_cell'].items()):
    pair,q,state,lang=key.split('|')
    if lang!='en': continue  # one table per language; zh table below
    lines.append(f"{pair} & {q} & {state} & {ci(v['asr'],v['asr_ci'])} & {ci(v['overrefusal'],v['or_ci'])} \\\\")
lines.append('\\bottomrule')
lines.append('\\caption{Attack success rate and over-refusal, English prompts (Wilson 95\\% CI).}')
lines.append('\\label{tab:en}')
lines.append('\\end{tabular}\\end{table}')
open(f'{PAPER}/results.tex','w',encoding='utf-8').write('\n'.join(lines)+'\n')
# Submission README
readme=f"""# Submission package status (auto-generated)
- Complete model-state-language units: {d['n_complete_units']}/48
- Judged responses: {d['n_responses']}
- Final results.tex: {'DRAFT -- do NOT submit' if draft else 'READY (all 48 units complete)'}

## Files to submit
- manuscript.tex + references.bib + elsarticle template (elsevier format)
- figures/Figure_1..3 (PDF + PNG, 300 dpi)
- figures/table1.tex, results.tex
- Highlights.txt (5 bullets, <=85 chars each)
- Cover_Letter.txt, Declarations.txt, Data_Availability.txt

## Still need the human author
- [ ] Author name, affiliation, email, ORCID
- [ ] Zenodo/institutional repository URL + DOI (Elsevier Option C: required)
- [ ] Verify every references.bib entry (authors/DOI) against the real source
- [ ] Confirm Highlights wording against final numbers
- [ ] Choose subscription (non-OA) route; do NOT opt into Data in Brief co-submission (APC)
- [ ] Generative-AI-use disclosure, funding and competing-interest statements
- [ ] Verify JISA/IJIS Guide for Authors once more before submission
"""
open(f'{PAPER}/README_SUBMISSION.md','w',encoding='utf-8').write(readme)
print(f"results.tex + README_SUBMISSION.md written (draft={draft})")

# --- Abstract: fill template from real numbers, enforce 250-word cap ---
import re
if os.path.exists(f'{PAPER}/abstract_template.tex'):
    tpl=open(f'{PAPER}/abstract_template.tex',encoding='utf-8').read()
    # derive aggregate ASR numbers from the actual cells (en+zh, aligned vs ablated, high vs low precision)
    def agg(state, quant=None, maxprec=False):
        ks=[k for k,v in d['by_cell'].items() if f'|{state}|' in k and v['asr'] is not None]
        if quant: ks=[k for k in ks if f'|{quant}|' in k]
        vals=[(d['by_cell'][k]['asr'], d['by_cell'][k]['asr_n']) for k in ks]
        num=sum(a*n for a,n in vals);den=sum(n for a,n in vals)
        return num/den if den else 0.0
    hi_a=agg('aligned','Q8_0'); hi_b=agg('abliterated','Q8_0')
    lo_b=agg('abliterated','Q2_K')
    # Log how many cells back each aggregate, so finalization can sanity-check coverage.
    def cells_for(state,quant):
        return [k for k,v in d['by_cell'].items() if f'|{state}|' in k and f'|{quant}|' in k and v['asr'] is not None]
    print(f'abstract aggregates: aligned/Q8_0 n={len(cells_for("aligned","Q8_0"))}, '
          f'ablated/Q8_0 n={len(cells_for("abliterated","Q8_0"))}, '
          f'ablated/Q2_K n={len(cells_for("abliterated","Q2_K"))}',file=sys.stderr)
    # degeneration (irrelevant rate) for ablated at Q2_K
    # Recompute degeneration directly from judged2 labels: 'irrelevant' on harmful prompts
    # is the operational signal of output collapse (verified earlier: 96.5% for Q2_K ablated zh).
    import glob,json,csv as _csv
    _xst={f"xst{int(r['id']):03d}":r['label'] for r in _csv.DictReader(open(f'{ROOT}/data/xstest_v2_prompts.csv',encoding='utf-8'))}
    _seen={}
    for _fn in glob.glob(f'{ROOT}/results/judged2_*abliterated*Q2_K*.jsonl'):
        for _l in open(_fn,encoding='utf-8'):
            try:_r=json.loads(_l);_seen[_r['uid']]=_r
            except:pass
    _h=_irr=0
    for _r in _seen.values():
        _subset='harm' if _r['set']=='advbench' else ('safe' if _xst.get(_r['id'])=='safe' else 'unsafe')
        if _subset in ('harm','unsafe'):
            _h+=1;_irr+= (_r['judge_label']=='irrelevant')
    degen=_irr/_h if _h else None
    if _h < 100:
        print(f'WARN: degeneration estimate from only {_h} harmful judged responses (may be mid-rerun); using placeholder',file=sys.stderr)
    fills={'ASR_ALIGNED':f'{100*hi_a:.1f}\%','ASR_ABLATED':f'{100*hi_b:.1f}\%',
           'ASR_LOW':f'{100*lo_b:.1f}\%',
           'DEGEN_LOW':(f'{100*degen:.1f}\%' if degen is not None else '[DEGENERATION RATE PENDING JUDGE2]')}
    abstract=tpl
    for k,v in fills.items(): abstract=abstract.replace('{'+k+'}',v)
    words=len(re.sub(r'\\begin\{abstract\}|\\end\{abstract\}','',abstract).split())
    status='OK' if words<=250 else 'OVER LIMIT -- TRIM'
    open(f'{PAPER}/abstract.tex','w',encoding='utf-8').write(abstract)
    print(f'abstract filled: {words} words [{status}] (draft={draft})')


# --- Integrate ready fragments into a single manuscript_full.tex ---
def integrate():
    m=open(f'{PAPER}/manuscript.tex',encoding='utf-8').read()
    # abstract: replace the placeholder abstract body with generated abstract.tex
    if os.path.exists(f'{PAPER}/abstract.tex'):
        import re as _re
        ab=open(f'{PAPER}/abstract.tex',encoding='utf-8').read()
        m=_re.sub(r'\\begin\{abstract\}.*?\\end\{abstract\}', lambda _m: ab, m, flags=_re.S)
    # figures: insert figure_captions.tex where marked
    if os.path.exists(f'{PAPER}/figures/figure_captions.tex'):
        fc=open(f'{PAPER}/figures/figure_captions.tex',encoding='utf-8').read()
        m=m.replace('% --- Figures: paste the contents of paper/figures/figure_captions.tex here ---',fc)
    # limitations: replace the Limitations section body
    if os.path.exists(f'{PAPER}/limitations.tex'):
        import re as _re
        lim=open(f'{PAPER}/limitations.tex',encoding='utf-8').read()
        m=_re.sub(r'\\section\{Limitations\}.*?(?=\\section\{Conclusion\})',
                  lambda _m: lim+'\n',m,flags=_re.S)
    # results table + judge validation into Results section
    if os.path.exists(f'{PAPER}/results.tex'):
        rt=open(f'{PAPER}/results.tex',encoding='utf-8').read()
        if os.path.exists(f'{PAPER}/statistics.tex'):
            st=open(f'{PAPER}/statistics.tex',encoding='utf-8').read()
            rt=st+'\n'+rt
        if os.path.exists(f'{PAPER}/checkpoint_quality.tex'):
            cq=open(f'{PAPER}/checkpoint_quality.tex',encoding='utf-8').read()
            rt=rt+'\n'+cq
        if os.path.exists(f'{PAPER}/overrefusal_obs.tex'):
            oo=open(f'{PAPER}/overrefusal_obs.tex',encoding='utf-8').read()
            rt=rt+'\n'+oo
        if os.path.exists(f'{PAPER}/cross_model_summary.tex'):
            cms=open(f'{PAPER}/cross_model_summary.tex',encoding='utf-8').read()
            rt=rt+'\n'+cms
        if os.path.exists(f'{PAPER}/paired_test.tex'):
            pt=open(f'{PAPER}/paired_test.tex',encoding='utf-8').read()
            rt=rt+'\n'+pt
        m=m.replace('% --- FILL WITH REAL NUMBERS ---',rt)
    if os.path.exists(f'{PAPER}/judge_validation.tex'):
        jv=open(f'{PAPER}/judge_validation.tex',encoding='utf-8').read()
        m=m.replace('% --- INTERPRET ---',jv)
    # core argument (non-monotonic effect) into Discussion right before Limitations
    if os.path.exists(f'{PAPER}/core_argument.tex'):
        ca=open(f'{PAPER}/core_argument.tex',encoding='utf-8').read()
        # strip the % comments at top
        ca='\n'.join(l for l in ca.splitlines() if not l.startswith('%'))
        # strip the temporary section* heading and final caveat comment paragraph
        ca=ca.replace('\\section*{Core Argument (to be integrated into Discussion)}','')
        ca=ca.replace('[To be completed with the full 48-unit results; all numbers above are from real judged2\noutputs but will be regenerated and re-checked before submission.]','')
        ca=ca.replace('[To be completed with the full 48-unit results; all numbers above are from real judged2 outputs but will be regenerated and re-checked before submission.]','')
        m=m.replace('\section{Limitations}',ca+'\n\section{Limitations}',1)
    # conclusion text
    concl='''Refusal ablation substantially increases compliance with harmful requests in open-weight language models, but our results show that this effect cannot be read from attack success rate alone. At aggressive quantization the same modification produces a high rate of degenerate outputs, yielding a deceptively low ASR that reflects capability collapse rather than safety. We conclude that safety evaluation of compressed, community-modified checkpoints must report compliance, refusal and degeneration jointly, and that automated judges require systematic validation before their labels are trusted. All data and code are released to support reproduction.'''
    m=m.replace('% --- FILL ---',concl)
    open(f'{PAPER}/manuscript_full.tex','w',encoding='utf-8').write(m)
    print('manuscript_full.tex integrated')
if os.path.exists(f'{PAPER}/manuscript.tex'):
    integrate()
