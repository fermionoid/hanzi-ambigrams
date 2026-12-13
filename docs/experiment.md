# What was tested

## Targets

A case fixes two different Hanzi X and Y and one transform T. The input image is an opaque 160 × 160 square. X must be the exact unprompted top-1 prediction for the upright image and Y must be the exact top-1 prediction after T. Identical labels, partial credit and a choice among proposed target strings are excluded. Every transform is its own inverse. In the files `mirrorH` means reverse columns, `mirrorV` means reverse rows, and `rot180` reverses both.

The main 750 pairs are partitioned into 300 chosen by cross-reading ordinary print, 300 nearest-shape pairs and 150 random pairs from the rest. Each transform has 250 pairs. No character repeats. Selection deliberately enriches plausible candidates. An extension uses 330 more pairs from the leftover inventory. These numbers do not estimate a prevalence in written Chinese. See [the design lock](../PROTOCOL.md) and [the follow-up](../PROTOCOL_EXTRA.md).

## Drawing

1. Convert the [source em box](https://github.com/skishore/makemeahanzi#graphicstxt-keys) to a screen square with `(x, y) → (x, 900-y) / 1024`. Apply T to the partner. Sample 16 points at uniform arc-length intervals on each stroke.
2. Minimize a linear assignment of stroke distances, using the cheaper drawing direction, a chord penalty, a length penalty and unmatched costs of 0.13 per stroke. Each matched pair has an interpolation weight and a local displacement. A separate width and tilt controls each ribbon. Unmatched strokes remain individually removable. See [stroke.py](../stroke.py).
3. Render each proposal on white. [reader.py](../reader.py) computes the exact CTC probability of a single-character output with an empty-prefix, a nonblank-run and a trailing-blank state. [search.py](../search.py) maximizes the smallest target log probability across two orientations and two recognizers. The search starts with eight drawings and retains the best two as parents for eleven more batches of eight. Saved examples store numeric parameters instead of opaque model weights.
4. The opacity control uses six typefaces and 16 equally spaced opacity ratios per face, including the two endpoints. It uses the same candidate count and source utility. In the one-bit follow-up we either threshold the selected image at intensity 128 or apply that threshold before scoring every candidate.

## Readers and evidence

[EasyOCR](https://github.com/JaidedAI/EasyOCR) zh_sim_g2 and [CnOCR](https://github.com/breezedeus/CnOCR) densenet_lite_136-gru drive search. The independent checks are [PP-OCRv4](https://github.com/PaddlePaddle/PaddleOCR) mobile recognition through [RapidOCR](https://github.com/RapidAI/RapidOCR) and a 3,000-class CNN trained from scratch on 39,000 upright renders using 13 other font files. Neither receives the target label when decoding.

- Exact results for the original step budget are in [the per-pair table](../results/dual.csv). The [paired contrasts](../results/contrasts.csv) compare the stroke search (a) to each row (b). Positive differences favor the stroke search.
- In the primary PP comparison, stroke search won 90 discordances and opacity search won 136. The difference is −6.13 percentage points with a 95% stratified pair-bootstrap interval from −9.87 to −2.27. The exact two-sided discordance test gives p = 0.00268. The closed-set CNN reverses the direction. The study measures reader dependence.
- The intersection changes from 127 to 123 after converting selected stroke drawings to black and white. 115 remain correct and 8 enter the successful set. For the opacity sweep 14 of 116 remain correct and 10 enter. Binary-only selection is evaluated separately in [the medium table](../results/medium_counts.csv).
- [Directional tests](../results/localization.csv) remove unmatched strokes without recentering, resizing or a second search. For 335 pairs a single stroke on each side can be matched within a factor of 1.25 in visible ink area. The stronger effect of removing the target's own stroke is an exploratory machine-level result. We cannot infer what a reader sees from it.
- Across three seeds, both models passed 127, 128 and 131 cases. Only 55 cases passed all three. The main UI displays the first seed, including misses. The curated set also contains explicitly labeled demonstrations outside the test.

## Reuse

The distribution supports exact replay of the chosen stroke geometry without OCR. For instance, `python ambigram.py 事 拿 -t rot180 --hide X` removes the strokes specific to the upright reading. The unedited experimental rasters are indexed in [main_pixel_hashes.csv](../results/main_pixel_hashes.csv). The file hashes are SHA-256 on raw 160 × 160 grayscale bytes, before PNG compression. Pillow version and platform can affect edge pixels. Our two original machines agreed byte-for-byte on all 750 cases.

Install `requirements-research.txt` for the optional evaluation packages. To recompute the aggregate tables from the included reader records, run `python statistics_v7.py` and `python medium.py summary` in a working copy. Both scripts regenerate result tables.

To search new pairs, supply your own local OCR installations. The experiment used Python 3.13, PyTorch 2.12, EasyOCR 1.7.2, CnOCR 2.3.2.3, RapidOCR 3.7.0, ONNX 1.21 and ONNX Runtime 1.26. [export_ocr.py](../export_ocr.py) expects the already downloaded zh_sim_g2 weights, the CnOCR 2.3 DenseNet Lite ONNX model, and RapidOCR's bundled PP-OCRv4 recognition model. It exports them to a local directory. It will not download models or upload a drawing. See [model fingerprints](../results/ocr_provenance.json).

```sh
python export_ocr.py models
python ambigram.py 悲 罪 -t rot180 --mode search --models models --out fresh
```

The closed-set reader is specified in [control_cnn.py](../control_cnn.py). No external checkpoints or font binaries are redistributed. Full resynthesis of every comparison needs these third-party inputs. The UI itself needs none of them.

## One-bit comparison

A binary mask represents ink by black or white only. Contrast post-selection thresholding with searching entirely in that medium. To avoid comparing only to a weakened opacity sweep, we also generated candidates from signed Euclidean distance fields, an area-controlled variant, and displacement interpolation of ink. Each method uses six faces and sixteen ratios. The transport plan is optimal for 32 × 32 normalized ink using squared Euclidean cost. We splat interpolated particles bilinearly, smooth with a Gaussian of 2.3 pixels on the 160 grid, and keep the correct interpolated amount of ink. The resulting raster is a projection and need not be an exact Wasserstein midpoint.

| Both readers pass | Main (750) | Extension (330) |
|---|---:|---:|
| Stroke search on binary renders | 116 | 31 |
| Threshold-aware opacity sweep | 37 | 1 |
| Signed distance interpolation | 130 | 27 |
| Area-controlled signed distance | 121 | 38 |
| Transport interpolation | 151 | 29 |

These follow-ups were run after the original comparison. They document a sensitivity to output format. No generator wins every comparison. The [implementation](../shape_worker.py), [records](../results/shapes_table.csv) and [paired differences](../results/shapes_contrasts.csv) are included.

## Reproduce the main experiment

Run from a copy of this repository. Supply font files matching [fonts.json](../results/fonts.json) and the local ONNX models described above. Rerunning analysis writes to the results directory. Reuse a frozen job only when inputs match. The full search evaluates more than 400,000 rendered proposals. To try a single block first, pass the limit option shown below.

```sh
python prepare.py /path/to/fonts --strict
python select_pairs.py bank
python freeze.py run-main bank models results/challenge.csv 3
python run_local.py run-main --limit 1
python run_local.py run-main --workers 4
python recover.py run-main results/challenge.csv raw/main bank/strokes.json replay
python evaluate.py pp models raw/main raw/replay-pp.csv
python build_studio.py data/medians.json studio-rebuilt.html
```

The single-case terminal interface and the offline HTML do not require this pipeline. For a new closed-set reader, use the other [13 fonts](../results/control_fonts.json) with `python control_fonts.py /path/to/fonts bank checkpoints`, then `python control_cnn.py checkpoints bank --device cpu` (or `mps` or `cuda`). The recorded training run used MPS. Cross-device training is not bit-deterministic. The stored per-view CSVs are authoritative for the reported readouts.

The face bank uses Noto Sans CJK SC Regular and Bold, Noto Serif CJK SC Regular and Light, LXGW WenKai Regular and LXGW Neo XiHei. These are six faces, not six independent font families. The 128-class diffusion checkpoint from the exploratory project is not needed for any of the tables above.
