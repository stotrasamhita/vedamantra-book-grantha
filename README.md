# vedamantra-book-grantha

The Taittirīya texts of [vedamantra-book](https://github.com/stotrasamhita/vedamantra-book)
in Grantha, typeset with XeLaTeX. **Download the PDFs from the
[pdfs release](https://github.com/stotrasamhita/vedamantra-book-grantha/releases/tag/pdfs)**:
one per praśna or text (A5, and `-kindle`), and the books.

The text is not edited here. `tools/convert.py` regenerates every `.tex` from
vedamantra-book, and the workflow rebuilds the PDFs on each push and weekly:

```
python3 tools/convert.py ../vedamantra-book .
python3 tools/build_pdfs.py --jobs 4 --books      # build/ ; needs XeLaTeX and the Noto fonts
```

The svaras follow Grantha Yajurveda books, as on the
[Taittirīya site](https://stotrasamhita.github.io/taittiriya/): a cup above
for the svarita, a stroke above for the dīrgha svarita, and for the anudātta a
bar under 75% of the akṣara, below its deepest letter. They are drawn by
`\gsv{flags}{akṣara}` in `shloka.sty`, so a deep stack or a tall letter opens
the line only where it must. The svara is written before the visarga; ꣳ ꣴ
are Grantha's Vedic anusvāras; numbers are Tamil digits; English stage
directions are set in Noto Serif.
