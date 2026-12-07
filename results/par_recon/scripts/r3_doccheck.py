#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PAR/recon stage 3, worker R3e: a check of the numbers of section 1 of docs/RECON_MOMENT.md against the committed source files.

Standard library only (hashlib, os, re, sys).  Nothing is computed that the section does not already print; the check
only looks the section's numbers up in the files they were copied from.

What it checks (the section is the part of the document from its heading "## 1. Results of stage 3 (2026-12-06)" to the end)
  A. Copied tables (a table whose last header cell is not "from").  Every row must be a row of a source table as printed
     (tables.md, tables_cat.md, layers_summary.md), or the leading cells of a source row (a cut-down copy: the layer table);
     the rows of one table must all come from one source table (same file and heading).  Every number of such a row is
     counted.  A row that is not found is reported with the nearest source row, the cells that differ and the numbers
     that the source row does not have (and whether they occur elsewhere in the sources).
  B. Composed tables (last header cell "from").  Every number of the numeric columns of a row must occur in the source
     rows named in the row's "from" cell: "<heading prefix>: <label>" (the rows of the source tables under a heading that
     starts with the prefix, first cell equal to the label or the label followed by a space, a bracket or a comma; or a
     line that starts with the label), "<file>.json: <key>" (the block of that key), "<file>.txt: <label>" (the lines that
     start with the label), "decl: <note>" (the text of that note of the declaration, above the section); items are separated by ';'.
  C. Prose.  Every distinctive number (a decimal, an exponent form, or an integer of 100 or more; dates and clock times
     removed) of the lines outside tables, headings and the planner's reading must occur in the committed sources, the
     declaration above the section, or (counted separately) a status file.  Every hash-like token (7 to 64 hexadecimal
     characters with a digit and a letter) must be the start of a hash of the commit list, or occur in a source file.
  D. The planner's reading: the bytes of its file occur once in the document; the sha256 printed in the section equals the file's.
  E. Planted changes: for each --plant=OLD=>NEW a copy of the document in which the first occurrence of OLD inside the
     section is replaced by NEW is checked again; the check must report a new problem.

Usage: r3_doccheck.py [--doc=PATH] [--out=PATH] [--scratch=DIR] [--reading=PATH] [--hashes=PATH] [--plant=OLD=>NEW ...]
Exit status 0: no problem in the document and every planted change reported; 1 otherwise.
"""
import sys
sys.path[:] = [p for p in sys.path if p and '/Thesis/' not in p and 'dist-packages' not in p and 'site-packages' not in p]
import hashlib
import os
import re

WT = '/home/nate/Thesis/.claude/worktrees/par-tracks'
RECON = '/home/nate/data/foodseg_par/recon'
CFG = dict(
    doc=WT + '/docs/RECON_MOMENT.md',
    out=WT + '/results/par_recon/r3/doccheck.txt',
    scratch=RECON + '/r3e',
    reading='/home/nate/data/foodseg_par/coord/recon_section1_reading.md',
    hashes=RECON + '/r3e/git_hashes.txt',
)
PLANTS = []
for _a in sys.argv[1:]:
    if _a.startswith('--plant='):
        PLANTS.append(_a[len('--plant='):])
    elif _a.startswith('--') and '=' in _a:
        _k, _v = _a[2:].split('=', 1)
        _k = _k.replace('-', '_')
        if _k not in CFG:
            raise SystemExit('unknown option ' + _a)
        CFG[_k] = _v
    else:
        raise SystemExit('unknown argument ' + _a)

HEADING = '## 1. Results of stage 3 (2026-12-06)'
MD_SOURCES = ['results/par_recon/r3/tables.md', 'results/par_recon/r3/cat/tables_cat.md', 'results/par_recon/r3/layers_summary.md']
OTHER_SOURCES = ['results/par_recon/r3/gates.json', 'results/par_recon/r3/inputs.json', 'results/par_recon/r3/cat/gates_cat.json',
                 'results/par_recon/r3/indep_check.txt']
STATUS_SOURCES = [RECON + '/STATUS_R3b2.md', RECON + '/STATUS_R3c.md', RECON + '/STATUS_R3d.md', RECON + '/STATUS_R3f.md',
                  RECON + '/STATUS_R3L.md']
SKIP_COLS = {'from', 'note', 'context', 'expectation', 'gate', 'group', 'what it checks', 'what is compared', 'inside / outside'}

NUM_RE = re.compile(r'(?<![A-Za-z0-9_.])-?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![A-Za-z0-9_])')
DATE_RE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')
TIME_RE = re.compile(r'\b\d{1,2}:\d{2}(?::\d{2})?\b')
HEX_RE = re.compile(r'(?<![A-Za-z0-9_])[0-9a-f]{7,64}(?![A-Za-z0-9_])')
# a cross-reference to a subsection of the section ("in 1.7", "see 1.8", "of 1.3") or to section 0.7 is not a number of a result
XREF_RE = re.compile(r'\b(?:in|see|of) 1\.[1-8]\b(?! mm)|section 0\.7')


def rd(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def nums(text):
    t = DATE_RE.sub(' ', text)
    t = TIME_RE.sub(' ', t)
    return NUM_RE.findall(t)


def cells(line):
    s = line.strip()
    parts = s.split('|')
    return [c.strip() for c in (parts[1:-1] if s.endswith('|') else parts[1:])]


def is_sep(cs):
    return bool(cs) and all(re.fullmatch(r':?-{3,}:?', c) for c in cs)


def distinctive(t):
    if '.' in t or 'e' in t:
        return True
    return abs(int(t)) >= 100


def tokset(texts):
    s = set()
    for t in texts:
        s.update(nums(t))
    return s


class Row(object):
    def __init__(self, file, heading, lineno, text):
        self.file, self.heading, self.lineno, self.text = file, heading, lineno, text
        self.cells = cells(text)
        self.toks = set(nums(text))


# ------------------------------------------------------------------------------------------------ the sources
MD_LINES, BY_TEXT, BY_FIRST = [], {}, {}
SOURCE_BYTES = {}
for rel in MD_SOURCES:
    SOURCE_BYTES[rel] = open(WT + '/' + rel, 'rb').read()
    head = ''
    for i, t in enumerate(SOURCE_BYTES[rel].decode('utf-8').split('\n'), 1):
        if t.startswith('#'):
            head = t.lstrip('#').strip()
        MD_LINES.append((rel, head, i, t))
        if t.lstrip().startswith('|'):
            r = Row(rel, head, i, t.rstrip())
            BY_TEXT.setdefault(r.text, []).append(r)
            BY_FIRST.setdefault(r.cells[0], []).append(r)
OTHER = {}
for rel in OTHER_SOURCES:
    SOURCE_BYTES[rel] = open(WT + '/' + rel, 'rb').read()
    OTHER[os.path.basename(rel)] = SOURCE_BYTES[rel].decode('utf-8')
STATUS_TEXT, STATUS_BYTES = {}, {}
for p in STATUS_SOURCES:
    if os.path.exists(p):
        STATUS_BYTES[p] = open(p, 'rb').read()
        STATUS_TEXT[p] = STATUS_BYTES[p].decode('utf-8')
COMMITTED_TEXTS = [t for (_, _, _, t) in MD_LINES] + list(OTHER.values())
TOK_COMMITTED = tokset(COMMITTED_TEXTS)
TOK_STATUS = tokset(STATUS_TEXT.values())
ALL_TEXT = '\n'.join(COMMITTED_TEXTS + list(STATUS_TEXT.values()))
HASHES = []
if os.path.exists(CFG['hashes']):
    HASHES = [h.strip() for h in rd(CFG['hashes']).split('\n') if h.strip()]
READING_BYTES = open(CFG['reading'], 'rb').read()
READING_TEXT = READING_BYTES.decode('utf-8')
READING_SHA = sha(READING_BYTES)


def label_match(first, label):
    if first == label:
        return True
    return first.startswith(label) and len(first) > len(label) and first[len(label)] in ' (,'


def json_block(text, key):
    L = text.split('\n')
    for i, t in enumerate(L):
        if t.startswith(' "%s": {' % key):
            out = [t]
            for u in L[i + 1:]:
                out.append(u)
                if u in (' }', ' },'):
                    break
            return out
    return []


def decl_note_lines(before, note):
    out, on = [], False
    for t in before.split('\n'):
        if t.startswith('## '):
            if on:
                break
            if t.startswith('## ' + note + ' '):
                on = True
        if on:
            out.append(t)
    return out


def resolve_from(text, before):
    """-> (set of number tokens, list of descriptions, list of errors) for the candidate source lines of a 'from' cell."""
    toks, desc, errs = set(), [], []
    for item in [x.strip() for x in text.split(';') if x.strip()]:
        if item.startswith('decl:'):
            note = item[5:].strip()
            ls = decl_note_lines(before, note)
            if not ls:
                errs.append('no note %r in the declaration' % note)
            for l in ls:
                toks.update(nums(l))
            desc.append('decl %s (%d lines)' % (note, len(ls)))
            continue
        m = re.match(r'^([A-Za-z0-9_]+\.(?:json|txt)):\s*(.+)$', item)
        if m:
            fname, label = m.group(1), m.group(2).strip()
            if fname not in OTHER:
                errs.append('unknown file %r' % fname)
                continue
            if fname.endswith('.json'):
                ls = json_block(OTHER[fname], label)
            else:
                ls = [t for t in OTHER[fname].split('\n')
                      if t.lstrip().startswith(label) and (len(t.lstrip()) == len(label) or t.lstrip()[len(label)].isspace())]
            if not ls:
                errs.append('no lines for %r in %s' % (label, fname))
            for l in ls:
                toks.update(nums(l))
            desc.append('%s %s (%d lines)' % (fname, label, len(ls)))
            continue
        prefix, sep, label = item.partition(': ')
        if not sep:
            errs.append('cannot read the from item %r' % item)
            continue
        n = 0
        for (rel, head, lineno, t) in MD_LINES:
            if not head.startswith(prefix):
                continue
            if t.lstrip().startswith('|'):
                if not label_match(cells(t)[0], label):
                    continue
            elif not t.startswith(label):
                continue
            toks.update(nums(t))
            n += 1
        if n == 0:
            errs.append('no source line for %r under a heading starting %r' % (label, prefix))
        desc.append('%s / %s (%d lines)' % (prefix, label, n))
    return toks, desc, errs


def split_doc(text):
    i = text.find('\n' + HEADING + '\n')
    if i < 0:
        raise SystemExit('heading not found: ' + HEADING)
    return text[:i + 1], text[i + 1:]


def hex_ok(h):
    if len(h) == 64 and h == READING_SHA:
        return 'sha256 of the reading file'
    if any(x.startswith(h) for x in HASHES):
        return 'commit list'
    if h in ALL_TEXT:
        return 'source text'
    return None


# ------------------------------------------------------------------------------------------------ the check
def check(doc_text):
    before, sect = split_doc(doc_text)
    offset = before.count('\n')
    lines = sect.split('\n')
    tok_decl = tokset([before])
    problems, rep = [], []
    st = dict(copy_tables=0, copy_rows=0, copy_verbatim=0, copy_prefix=0, copy_missing=0, copy_nums=0, copy_nums_missing=0,
              copy_nums_missing_everywhere=0, comp_tables=0, comp_rows=0, comp_nums=0, comp_nums_missing=0,
              comp_nums_missing_everywhere=0, prose_nums=0, prose_missing=0, prose_status_only=0, hex_tokens=0, hex_missing=0,
              origin_problems=0, reading_count=0, reading_sha_in_doc=0)
    ridx = sect.find(READING_TEXT)
    r_lo = r_hi = -1
    if ridx >= 0:
        r_lo = sect.count('\n', 0, ridx)
        r_hi = r_lo + READING_TEXT.count('\n')
    table_idx, blocks, cur = set(), [], []
    for i, ln in enumerate(lines):
        if r_lo <= i < r_hi:
            if cur:
                blocks.append(cur)
                cur = []
            continue
        if ln.lstrip().startswith('|'):
            cur.append((i, ln))
            table_idx.add(i)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)

    rep.append('A and B. TABLES (one line per table: document lines, kind, rows, how the rows were found)')
    for blk in blocks:
        hdr = cells(blk[0][1])
        a, b = offset + blk[0][0] + 1, offset + blk[-1][0] + 1
        if hdr[-1].strip().lower() == 'from':
            st['comp_tables'] += 1
            numcols = [ci for ci, h in enumerate(hdr) if ci != len(hdr) - 1 and h.strip().lower() not in SKIP_COLS]
            rows = n_nums = n_miss = 0
            for (i, ln) in blk[1:]:
                cs = cells(ln)
                if is_sep(cs):
                    continue
                rows += 1
                if len(cs) != len(hdr):
                    problems.append('composed row with %d cells, header has %d: doc line %d' % (len(cs), len(hdr), offset + i + 1))
                    continue
                toks, desc, errs = resolve_from(cs[-1], before)
                for e in errs:
                    problems.append('unresolved from cell, doc line %d: %s' % (offset + i + 1, e))
                for ci in numcols:
                    for t in nums(cs[ci]):
                        n_nums += 1
                        if t not in toks:
                            n_miss += 1
                            everywhere = t in TOK_COMMITTED
                            if not everywhere:
                                st['comp_nums_missing_everywhere'] += 1
                            problems.append('composed number not in the named source rows: doc line %d, column %r, %s '
                                            '(from: %s; the number occurs elsewhere in the sources: %s)' % (
                                                offset + i + 1, hdr[ci], t, cs[-1][:70], 'yes' if everywhere else 'no'))
            st['comp_rows'] += rows
            st['comp_nums'] += n_nums
            st['comp_nums_missing'] += n_miss
            rep.append('  doc lines %4d-%4d  composed  rows %3d  numbers %4d  not in the named source rows %d   [%s]' % (
                a, b, rows, n_nums, n_miss, hdr[0]))
            continue
        # a copied table
        st['copy_tables'] += 1
        heads, rows, ver, pre, mis, n_nums, n_miss = None, 0, 0, 0, 0, 0, 0
        for (i, ln) in blk:
            cs = cells(ln)
            sep = is_sep(cs)
            nn = [] if sep else nums(ln)
            rows += 1
            n_nums += len(nn)
            hs = set()
            txt = ln.rstrip()
            if txt in BY_TEXT:
                ver += 1
                hs = set((r.file, r.heading) for r in BY_TEXT[txt])
            else:
                pref = [r for r in BY_FIRST.get(cs[0], []) if len(r.cells) >= len(cs) and r.cells[:len(cs)] == cs]
                if pref:
                    pre += 1
                    hs = set((r.file, r.heading) for r in pref)
                else:
                    mis += 1
                    best, best_k = None, -1
                    for r in BY_FIRST.get(cs[0], []):
                        k = sum(1 for x, y in zip(r.cells, cs) if x == y)
                        if k > best_k:
                            best, best_k = r, k
                    if best is None:
                        miss_toks, diff, where = list(nn), [], 'no source row with the first cell %r' % cs[0]
                    else:
                        miss_toks = [t for t in nn if t not in best.toks]
                        diff = ['column %d: %r against %r' % (ci + 1, x[:40], y[:40])
                                for ci, (x, y) in enumerate(zip(cs, best.cells)) if x != y]
                        where = 'nearest source row %s line %d (%s)' % (best.file.split('/')[-1], best.lineno, best.heading[:40])
                    n_miss += len(miss_toks)
                    everywhere = [t for t in miss_toks if t in TOK_COMMITTED]
                    st['copy_nums_missing_everywhere'] += len(miss_toks) - len(everywhere)
                    problems.append('copied row not found in a source table: doc line %d "%s"; %s; differing cells: %s; numbers '
                                    'the source row does not have: %s (of these occurring elsewhere in the sources: %s)' % (
                                        offset + i + 1, ln.strip()[:80], where, '; '.join(diff) or 'none',
                                        ' '.join(miss_toks) or 'none', ' '.join(everywhere) or 'none'))
            if not sep and hs:
                heads = hs if heads is None else (heads & hs)
        st['copy_rows'] += rows
        st['copy_verbatim'] += ver
        st['copy_prefix'] += pre
        st['copy_missing'] += mis
        st['copy_nums'] += n_nums
        st['copy_nums_missing'] += n_miss
        if mis == 0:
            if not heads:
                st['origin_problems'] += 1
                problems.append('rows of the table at doc lines %d-%d do not come from one source table' % (a, b))
                origin = 'NO COMMON SOURCE TABLE'
            else:
                origin = ' | '.join(sorted('%s: %s' % (f.split('/')[-1], h[:46]) for f, h in heads))
        else:
            origin = 'rows missing'
        rep.append('  doc lines %4d-%4d  copied    rows %3d  verbatim %3d  leading cells %2d  missing %d  numbers %5d  -> %s' % (
            a, b, rows, ver, pre, mis, n_nums, origin))

    # C. prose
    prose_lines = 0
    for i, ln in enumerate(lines):
        if i in table_idx or (r_lo <= i < r_hi) or ln.startswith('#') or not ln.strip():
            continue
        prose_lines += 1
        for t in nums(XREF_RE.sub(' ', ln)):
            if not distinctive(t):
                continue
            st['prose_nums'] += 1
            if t in TOK_COMMITTED or t in tok_decl:
                continue
            if t in TOK_STATUS:
                st['prose_status_only'] += 1
                continue
            st['prose_missing'] += 1
            problems.append('prose number not found in any source: doc line %d, %s (%s)' % (offset + i + 1, t, ln.strip()[:60]))
    for i, ln in enumerate(lines):
        if (r_lo <= i < r_hi) or ln.startswith('#'):
            continue
        for h in HEX_RE.findall(ln):
            if not (re.search(r'\d', h) and re.search(r'[a-f]', h)):
                continue
            st['hex_tokens'] += 1
            if not hex_ok(h):
                st['hex_missing'] += 1
                problems.append('hash-like token not found: doc line %d, %s' % (offset + i + 1, h))
    # D. the reading
    doc_b = doc_text.encode('utf-8')
    st['reading_count'] = doc_b.count(READING_BYTES)
    st['reading_sha_in_doc'] = len(re.findall(r'(?<![0-9a-f])' + READING_SHA + r'(?![0-9a-f])', sect))
    if st['reading_count'] != 1:
        problems.append('the planner\'s reading occurs %d times in the document (expected 1)' % st['reading_count'])
    if st['reading_sha_in_doc'] < 1:
        problems.append('the sha256 of the reading file is not printed in the section')
    st['section_lines'] = len(lines) - 1
    st['section_sha256'] = sha(sect.encode('utf-8'))
    st['offset'] = offset
    st['prose_lines'] = prose_lines
    return dict(problems=problems, rep=rep, st=st, r_lo=r_lo, r_hi=r_hi, offset=offset)


def main():
    doc_text = rd(CFG['doc'])
    base = check(doc_text)
    st = base['st']
    out = []
    out.append('R3e doc check of %s, section "%s" (track PAR/recon, stage 3)' % (os.path.relpath(CFG['doc'], WT) if CFG['doc'].startswith(WT) else CFG['doc'], HEADING))
    out.append('script: results/par_recon/scripts/r3_doccheck.py (standard library only; no module of this repository is imported)')
    out.append('what it does: A copied tables against the source tables row by row, B composed tables against the source rows named in their from cell, '
               'C prose numbers and hash-like tokens against the sources, D the planner\'s reading byte for byte, E planted changes (see the docstring of the script)')
    out.append('')
    out.append('DOCUMENT')
    out.append('  file %s  sha256 %s' % (os.path.relpath(CFG['doc'], WT) if CFG['doc'].startswith(WT) else CFG['doc'], sha(doc_text.encode('utf-8'))))
    out.append('  declaration (above the section): lines 1 to %d; section: lines %d to %d (%d lines), sha256 of the section text %s' % (
        st['offset'], st['offset'] + 1, st['offset'] + st['section_lines'], st['section_lines'], st['section_sha256']))
    out.append('')
    out.append('SOURCE FILES (sha256; the committed ones are the sources of the tables, the status files only count for prose numbers)')
    for rel in MD_SOURCES + OTHER_SOURCES:
        out.append('  %s  %s' % (sha(SOURCE_BYTES[rel]), rel))
    for p in STATUS_SOURCES:
        out.append('  %s  %s (not committed)' % (sha(STATUS_BYTES[p]) if p in STATUS_BYTES else 'MISSING' + ' ' * 57, p))
    out.append('  %s  %s (the planner\'s reading, not committed)' % (READING_SHA, CFG['reading']))
    out.append('  commit list for hash-like tokens: %s, %d hashes' % (CFG['hashes'], len(HASHES)))
    out.append('')
    out += base['rep']
    out.append('')
    out.append('A. COPIED TABLES: %d tables, %d rows (%d verbatim as printed, %d leading cells of a source row, %d not found), %d numbers' % (
        st['copy_tables'], st['copy_rows'], st['copy_verbatim'], st['copy_prefix'], st['copy_missing'], st['copy_nums']))
    out.append('   numbers not in the source row: %d (of which not in any source file: %d); tables without one common source table: %d' % (
        st['copy_nums_missing'], st['copy_nums_missing_everywhere'], st['origin_problems']))
    out.append('B. COMPOSED TABLES: %d tables, %d rows, %d numbers in the numeric columns; not in the source rows named by the row: %d '
               '(of which not in any source file: %d)' % (st['comp_tables'], st['comp_rows'], st['comp_nums'], st['comp_nums_missing'],
                                                           st['comp_nums_missing_everywhere']))
    out.append('C. PROSE: %d lines outside tables, headings and the reading; %d distinctive numbers, %d only in a status file, %d not found anywhere; '
               '%d hash-like tokens, %d not found' % (st['prose_lines'], st['prose_nums'], st['prose_status_only'], st['prose_missing'],
                                                       st['hex_tokens'], st['hex_missing']))
    out.append('D. THE PLANNER\'S READING: the %d bytes of %s occur %d time(s) in the document; its sha256 %s is printed in the section %d time(s)' % (
        len(READING_BYTES), os.path.basename(CFG['reading']), st['reading_count'], READING_SHA, st['reading_sha_in_doc']))
    out.append('')
    out.append('PROBLEMS IN THE DOCUMENT (%d)' % len(base['problems']))
    for p in base['problems'][:80]:
        out.append('  ' + p)
    if not base['problems']:
        out.append('  none')
    out.append('')
    out.append('E. PLANTED CHANGES (a copy of the document with one number of the section changed; the check must report it; the copies are in %s)' % CFG['scratch'])
    detected_all = True
    before, sect = split_doc(doc_text)
    for k, spec in enumerate(PLANTS, 1):
        if '=>' not in spec:
            raise SystemExit('bad --plant ' + spec)
        old, new = spec.split('=>', 1)
        j = sect.find(old)
        if j < 0:
            out.append('  plant %d: the text %r does not occur in the section' % (k, old[:60]))
            detected_all = False
            continue
        lineno = before.count('\n') + sect.count('\n', 0, j) + 1
        planted = before + sect[:j] + new + sect[j + len(old):]
        os.makedirs(CFG['scratch'], exist_ok=True)
        with open('%s/doc_planted_%d.md' % (CFG['scratch'], k), 'w', encoding='utf-8') as f:
            f.write(planted)
        res = check(planted)
        newp = [p for p in res['problems'] if p not in base['problems']]
        det = bool(newp)
        detected_all = detected_all and det
        out.append('  plant %d at doc line %d: %r  ->  %r' % (k, lineno, old.strip()[:70], new.strip()[:70]))
        out.append('     reported: %s (%d new problem(s))' % ('YES' if det else 'NO', len(newp)))
        for p in newp[:2]:
            out.append('     ' + p[:700])
    out.append('')
    n_tab = st['copy_nums'] + st['comp_nums']
    n_miss_row = st['copy_nums_missing'] + st['comp_nums_missing']
    out.append('SUMMARY')
    out.append('  numbers of the tables checked: %d (copied tables %d, composed tables %d); not found in their source rows: %d' % (
        n_tab, st['copy_nums'], st['comp_nums'], n_miss_row))
    out.append('  prose: %d distinctive numbers, %d not found anywhere (%d only in a status file); %d hash-like tokens, %d not found' % (
        st['prose_nums'], st['prose_missing'], st['prose_status_only'], st['hex_tokens'], st['hex_missing']))
    out.append('  the planner\'s reading: equal to its file (%d occurrence, sha256 printed %d time)' % (st['reading_count'], st['reading_sha_in_doc']))
    out.append('  planted changes reported: %s of %d' % (sum(1 for l in out if l.startswith('     reported: YES')), len(PLANTS)))
    out.append('  problems in the document: %d' % len(base['problems']))
    with open(CFG['out'], 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    for l in out[-8:]:
        print(l)
    ok = (not base['problems']) and detected_all
    sys.exit(0 if ok else 1)


main()
