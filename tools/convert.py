#!/usr/bin/env python3
"""Regenerate this repo's Grantha .tex from vedamantra-book (the source of truth).

    python3 tools/convert.py ../vedamantra-book

Only Devanagari runs are transliterated; TeX stays as it is. The rules are the
Taittiriya site's (stotrasamhita/taittiriya, tt/lipi.py), kept in step by hand:

* Grantha Yajurveda books mark the svarita with a cup above, the dirgha
  svarita with a stroke above and the anudatta with a bar below. The marks are
  not set from the font: each akshara that carries svaras becomes
  \\gsv{flags}{akshara} (a = anudatta, s = svarita, d = dirgha svarita), which
  shloka.sty draws centred on the akshara: a bar under 75% of it, below its
  deepest letter, and a cup or stroke above its tallest.
* The svara goes before the visarga (वः॑ -> 𑌵᳴𑌃), so it belongs to the letter.
* ꣳ ꣴ become Grantha's own Vedic anusvaras U+1135E/F.
* Devanagari digits become Tamil digits, as in Grantha books.
"""
import os, re, sys
from indic_transliteration import sanscript

DEVA_RUN = re.compile('[ऀ-ॿ᳐-᳿꣠-ꣿ‌‍]+')
SV = {'॑': '', '॒': '', '᳚': ''}
FLAG = {'': 's', '': 'a', '': 'd'}   # Devanagari svarita -> cup, anudatta -> bar, double -> stroke
CONS = '[\U00011315-\U00011339]\U0001133c?'
AKSHARA = re.compile(
    '((?:%s(?:\U0001134d‌?%s)*|[\U00011305-\U00011314\U0001135e\U0001135f])'
    '[\U0001133e-\U0001134c\U00011357\U00011362\U00011363\U00011300-\U00011302]*)'
    '([-]+)(\U00011303?)' % (CONS, CONS))
DIGITS = str.maketrans('०१२३४५६७८९', '௦௧௨௩௪௫௬௭௮௯')   # Grantha books use Tamil digits


def grantha(dev):
    s = ''.join(SV.get(c, c) for c in dev.translate(DIGITS))
    s = s.replace('ꣴ', '').replace('ꣳ', '')
    s = sanscript.transliterate(s, sanscript.DEVANAGARI, sanscript.GRANTHA)
    s = s.replace('', '\U0001135e').replace('', '\U0001135f').replace('\u093c', '\U0001133c')   # nukta
    # svara before the visarga
    s = re.sub('(\U00011303)([-]+)', r'\2\1', s)

    def wrap(m):
        flags = ''.join(sorted({FLAG[c] for c in m.group(2)}))
        return '\\gsv{%s}{%s%s}' % (flags, m.group(1), m.group(3))
    s = AKSHARA.sub(wrap, s)
    # a mark with no akshara before it in this run (after \mbox{} etc.): keep it
    # as the font's own mark
    return s.replace('', '᳴').replace('', '॒').replace('', '॑')


def convert_tex(src):
    # Devanagari fonts named in the sources -> the Grantha font, at the 0.5 scale
    # this repo has always used for Noto Serif Grantha
    src = re.sub(r'(Siddhanta|Sanskrit 2003)', 'Noto Serif Grantha', src).replace('Script=Devanagari', 'Script=Grantha')
    def scale(m):
        opts = m.group(2)[1:-1] if m.group(2) else 'Script=Grantha'
        if 'Scale=' not in opts:
            opts = 'Scale=0.50,' + opts
        return '%s[%s]{Noto Serif Grantha}' % (m.group(1), opts)
    src = re.sub(r'(\\(?:setmainfont|fontspec|newfontfamily\\\w+))(\[[^\]]*\])?\{Noto Serif Grantha\}', scale, src)
    # \\char"09XX letters (glyph tricks for Siddhanta) -> the letters themselves;
    # private-use glyphs of that font are dropped
    src = re.sub(r'\\char"(09[0-9A-Fa-f]{2})', lambda m: chr(int(m.group(1), 16)), src)
    src = re.sub(r'\\char"[EF][0-9A-Fa-f]{3}', '', src)
    src = re.sub('[\ue000-\uf8ff]', '', src)          # Siddhanta's private-use glyphs
    if '\\newcommand{\\ur}' not in src:                # \ur is undefined in vedamantra-book: र् apart
        src = src.replace('\\ur{}', 'र्\u200c')
    src = src.replace('॰', '.')
    return DEVA_RUN.sub(lambda m: grantha(m.group(0)), src)


DIRS = ['kandas', 'ashtakas', 'aranyakas', 'mantras']
ROOT_FILES = ['mantras.tex', 'aranyakas.tex', 'brahmanas.tex', 'mantra.sty']
# the book masters; preamble.tex and frontmatter.tex stay this repo's own (Grantha titles)
BOOKS = ['SamhitaBook-kindle', 'SamhitaBook-kindle-scribe', 'BrahmanamBook-print', 'BrahmanamBook-kindle',
         'BrahmanamBook-kindle-scribe', 'BrahmanamBook-kindle-lscape', 'BrahmanamBook-rM',
         'AraNyakabook-print', 'AraNyakabook-kindle', 'AraNyakabook-kindle-scribe', 'AraNyakabook-kindle-lscape',
         'vedamantrabook', 'vedamantrabook-print', 'vedamantrabook-kindle', 'vedamantrabook-kindle-scribe']


def main(srcdir, outdir='.'):
    n = 0
    for d in DIRS:
        for f in sorted(os.listdir(os.path.join(srcdir, d))):
            if not f.endswith('.tex'):
                continue
            # the source's own snapshots are not needed here
            if f.endswith(('.orig.tex', '.R0.tex')):
                continue
            text = open(os.path.join(srcdir, d, f), encoding='utf-8').read()
            os.makedirs(os.path.join(outdir, d), exist_ok=True)
            with open(os.path.join(outdir, d, f), 'w', encoding='utf-8') as out:
                out.write(convert_tex(text))
            n += 1
    for f in ROOT_FILES:
        text = open(os.path.join(srcdir, f), encoding='utf-8').read()
        with open(os.path.join(outdir, f), 'w', encoding='utf-8') as out:
            out.write(convert_tex(text))
        n += 1
    for b in BOOKS:
        path = os.path.join(srcdir, b + '.tex')
        if os.path.exists(path):
            with open(os.path.join(outdir, b + '.tex'), 'w', encoding='utf-8') as out:
                out.write(convert_tex(open(path, encoding='utf-8').read()))
            n += 1
    n += samhita_print(outdir)
    n += split_brahmana(outdir)
    print('%d files written' % n)


def samhita_print(outdir):
    """vedamantra-book has only Kindle masters for the Samhita; the A5 print
    book is the same master with its own switches flipped (two-sided A5, the
    mirror margins it already carries under \\ifbool{print})."""
    s = open(os.path.join(outdir, 'SamhitaBook-kindle.tex'), encoding='utf-8').read()
    for a, b in (('% !TeX root = SamhitaBook-kindle.tex', '% !TeX root = SamhitaBook-print.tex'),
                 ('\\documentclass[oneside,14pt]{book}', '\\documentclass[twoside,14pt]{book}'),
                 ('\\setbool{kindle}{true}', '\\setbool{kindle}{false}'),
                 ('\\setbool{print}{false}', '\\setbool{print}{true}')):
        assert a in s, a
        s = s.replace(a, b, 1)
    with open(os.path.join(outdir, 'SamhitaBook-print.tex'), 'w', encoding='utf-8') as f:
        f.write(s)
    return 1


def split_brahmana(outdir):
    """One file per Brahmana prasna (TaittiriyaBrahmanam-A-P.tex), as
    ashtakas/splitPrashnas.sh did: from each \\sect to its \\prashnaend."""
    lines = open(os.path.join(outdir, 'ashtakas', 'TaittiriyaBrahmanam-Ashtakams.tex'), encoding='utf-8').read().split('\n')
    a = p = 0
    cur, n = None, 0
    for line in lines:
        if '\\chapt' in line:
            a, p = a + 1, 0
        if '\\sect' in line:
            p += 1
            cur = []
        if cur is not None:
            cur.append(line)
            if '\\prashnaend' in line:
                with open(os.path.join(outdir, 'ashtakas', 'TaittiriyaBrahmanam-%d-%d.tex' % (a, p)), 'w', encoding='utf-8') as f:
                    f.write('\n'.join(cur) + '\n')
                cur, n = None, n + 1
    return n


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.')
