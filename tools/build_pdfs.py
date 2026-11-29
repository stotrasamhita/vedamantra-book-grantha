#!/usr/bin/env python3
"""Build the Grantha PDFs: one per prasna / text in each format, and the books.

    python3 tools/build_pdfs.py [--jobs 4] [--only kandas-kindle,ashtakas] [--books]

Each per-text PDF is the format's template (<dir>-pdf/*-template.tex) with
FPATH set to the source file, compiled with XeLaTeX in that directory. Output:
build/<format>/<name>.pdf, and build/<book>.pdf. Needs XeLaTeX and the Noto
fonts (Noto Serif Grantha, Noto Serif, Noto Sans, Noto Sans Symbols2)."""
import argparse, concurrent.futures as cf, glob, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# format -> (template dir, template, source glob)
FORMATS = {
    'kandas-kindle': ('kandas-kindle-pdf', 'kanda-kindle-template.tex', 'kandas/TaittiriyaSamhita-[1-7]-[1-9].tex'),
    'ashtakas': ('ashtakas-pdf', 'ashtaka-template.tex', 'ashtakas/TaittiriyaBrahmanam-[1-3]-[1-9].tex'),
    'ashtakas-kindle': ('ashtakas-kindle-pdf', 'ashtaka-kindle-template.tex', 'ashtakas/TaittiriyaBrahmanam-[1-3]-[1-9].tex'),
    'aranyakas': ('aranyakas-pdf', 'aranyaka-template.tex', 'aranyakas/*.tex'),
    'aranyakas-kindle': ('aranyakas-kindle-pdf', 'aranyaka-kindle-template.tex', 'aranyakas/*.tex'),
    'mantras': ('mantras-pdf', 'mantra-template.tex', 'mantras/*.tex'),
    'mantras-kindle': ('mantras-kindle-pdf', 'mantra-kindle-template.tex', 'mantras/*.tex'),
}
BOOKS = ['SamhitaBook-print', 'SamhitaBook-kindle', 'BrahmanamBook-print', 'BrahmanamBook-kindle', 'AraNyakabook-print', 'AraNyakabook-kindle', 'vedamantrabook', 'vedamantrabook-kindle']


def xelatex(cwd, tex, job, out, runs=2):
    os.makedirs(out, exist_ok=True)
    for _ in range(runs):
        env = dict(os.environ, TEXINPUTS=ROOT + '//:')
        r = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', '-jobname=' + job,
                            '-output-directory=' + out, tex], cwd=cwd, env=env, capture_output=True, text=True, timeout=1800)
    log = open(os.path.join(out, job + '.log'), encoding='utf-8', errors='replace').read()
    errs = [l for l in log.splitlines() if l.startswith('!')]
    missing = len(re.findall('Missing character', log))
    ok = os.path.exists(os.path.join(out, job + '.pdf')) and not errs
    return job, ok, errs[:3], missing


def one(fmt, src):
    tdir, template, _ = FORMATS[fmt]
    name = os.path.basename(src)[:-4]
    out = os.path.join(ROOT, 'build', fmt)
    body = open(os.path.join(ROOT, tdir, template), encoding='utf-8').read().replace('FPATH', '../' + src)
    tex = os.path.join(out, name + '.src.tex')
    os.makedirs(out, exist_ok=True)
    open(tex, 'w', encoding='utf-8').write(body)
    return (fmt,) + xelatex(os.path.join(ROOT, tdir), tex, name, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    ap.add_argument('--only', default='')
    ap.add_argument('--books', action='store_true')
    a = ap.parse_args()
    fmts = [f for f in FORMATS if not a.only or f in a.only.split(',')]
    tasks = [(f, os.path.relpath(p, ROOT)) for f in fmts for p in sorted(glob.glob(os.path.join(ROOT, FORMATS[f][2])))]
    bad = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(one, f, s) for f, s in tasks]
        if a.books:
            futs += [ex.submit(lambda b: ('book',) + xelatex(ROOT, b + '.tex', b, os.path.join(ROOT, 'build'), runs=3), b)
                     for b in BOOKS if os.path.exists(os.path.join(ROOT, b + '.tex'))]
        for fu in cf.as_completed(futs):
            fmt, job, ok, errs, missing = fu.result()
            if not ok or missing:
                bad += not ok
                print('%-16s %-40s %s %s' % (fmt, job, 'OK' if ok else 'FAILED', ('missing chars: %d ' % missing if missing else '') + ' | '.join(errs)), flush=True)
    print('%d built, %d failed' % (len(futs) - bad, bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
