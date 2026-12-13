# Held-out Hanzi experiment · design lock

This is a dated local design lock before generation on the 750-pair challenge. It is not a public preregistration. Development included an older 550-run archive, the six-font natural-read atlas including aggregate transfer-reader diagnostics, and smoke tests on known characters. No optimized challenge outputs were available when this plan was written.

## Target and unit

The unit is one tuple (X, Y, T), X different from Y, with a fixed upright label X and a fixed transformed label Y. Generate a single 160×160 grayscale raster. Every test uses that exact raster or an array-index permutation of it. No new drawing, relabeling, orientation detector, spelling correction, or alternate glyph at test time.

The inventory contains 3,000 characters covered by all three OCR vocabularies. Exclude all 501 inventory characters used in the older 550 runs, then sample 750 disjoint pairs from the remaining 2,499. Each of the 1,500 selected code points occurs exactly once. Earlier atlas screening of the characters is allowed. The ordered file `results/challenge.csv` is normative. SHA-256 is `54ca6b6e3d0efbf94e543e34c9d9f2b54c1a4d84595ff43bfd0420b8e7bc24ac`.

1. Read arm. For each transform, 100 pairs with high one-way EasyOCR confidence on any of six fonts. Filter to correct native top-1, require a distinct valid partner and take the highest minimum across both orientations, directions and fonts. No CnOCR, PP or closed-set outcomes are used for selection.
2. Near arm. For each transform, 100 geometrically near pairs. For each character keep three nearest neighbors by normalized coarse ink L2 after transforming, pool directed edges, rank by exact 24-grid W2, greedy disjoint selection interleaved with the read arm. A global top-4000 prefilter ran out of disjoint endpoints after 59 rounds. The per-source rule replaced it before generation.
3. Random remainder. For each transform, 50 unselected pairs drawn without replacement from the remaining characters. This is a stress test of the residual pool. It does not estimate population prevalence.

Use frequency order for orientation. Order of the six occupied queues is shuffled per round with Python seed 20261214. Selection strata answer different questions and may differ in glyph complexity. Report each stratum and the fixed mixture.

## Algorithms

Search variants have the same 96 proposal images per case (12 rounds × 8), random stream seeded by a SHA-256 prefix over characters, transform and repetition. Each proposal is read at both orientations with FP32 EasyOCR and CnOCR. In single-reader variants the unused output never enters decisions. All selection happens before any test-recognizer call. Search ends after 96 proposals with no stopping rule.

- **Joint** maximizes the smallest single-label CTC log probability over both directions and both source models. **Easy** and **CN** optimize only their own two directions. **Gate** uses the same geometry and search as Easy with zero utility until both greedy predictions match and both confidences reach 0.45. This isolates a failure mode of the archived optimizer. It does not reproduce all its settings.
- **Center** substitutes greedy matching for assignment, using the correct em box. **Shift** uses greedy matching with the inherited 248/1024 vertical offset for top-bottom flips and half turns. The left-right outputs should be pixel-identical for the two variants, a negative control.
- **Print** chooses a pure endpoint of six fonts and either direction. **Sweep** maximizes the Joint score over 6 fonts × 16 evenly spaced opacity ratios, including both endpoints. **Overlay** takes the dark union of the default sans endpoint masks. Report also plain upright, 50% blend and the unoptimized initial stroke merge.
- Secondary diagnostics include the Joint trajectory at 8, 32 and 64 proposals, reselecting by average over models for the same proposals, and removing unmatched strokes without refitting geometry, framing or rank. Masks that remove all strokes count as failures. Deletion alone does not prove an aesthetic or perceptual mechanism.

## Outcomes

Primary endpoint is exact, unprompted two-view top-1 agreement by held-out PP-OCRv4 using 48×320 normalized padded input. The second, differently trained check is a scratch 3,000-class convolutional classifier trained for 25 epochs on ordinary upright glyphs from 13 other font files. Its class inventory is known, its test accuracy on ordinary fonts will be reported. Also report their intersection, even if it is small. Tesseract PSM 10 read only 64/150 plain sans and 77/150 plain Kai in calibration and is diagnostic only.

Primary contrast is Joint versus Sweep on all 750 pairs. Report exact paired discordant counts, a two-sided binomial test on discordances and 95% percentile intervals resampling pairs within transform × arm. Interpret intervals as sensitivity to pair mix, not uncertainty about an entire writing system. Comparisons to single readers, ablations, rotations, and random re-seeding are descriptive. Report failures and non-improvements. Give all rates with denominators. There is no human endpoint in the new experiment.

## Execution

`results/frozen_search.json` pins inputs and executable files. The worker has no test reader. Preserve every case, including misses. Validate inputs and pixel digests before model readout. Accept floating point variation between ARM and x86, keep the stored frames authoritative for exact scoring. If a run fails, only repair infrastructure, log the correction and retain the original protocol. Do not tune the locked method on test outputs.
