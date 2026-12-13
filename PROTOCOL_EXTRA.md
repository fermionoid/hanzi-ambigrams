# Follow-up on one-bit output and candidate allocation

This addendum follows the original 750-pair analyses, the full-image PP and CNN results, and two repeated seeds. The main comparison remains unchanged. The benchmark runner, input hashes and the 330 extra pairs are recorded before testing the follow-up. This is a local design record, not a public preregistration.

## Why these tests

The primary comparison favored the font sweep on PP-OCRv4 but the stroke search on the closed-set CNN. Their respective intersection counts were 116 and 127, with only 44 shared pairs. Exploratory selection by the larger of the two source scores, with an unfair 192 previews, reached 150. The follow-up gives a mixed method exactly 96 previews. A second concern is that opacity can convey information in gray that disappears in a binary image. For binary endpoints, thresholding an unequal blend at the midpoint leaves the heavier endpoint. Antialiased glyphs need a direct measurement.

## Additional sample

The test extension uses 660 code points from the 999 remaining in the original inventory. No target character is present in either the 750-pair test or the old 550 runs. These characters were available to the earlier screen, so this is a residual-pool check. It is not an independent draw from the original population. There are 45 pairs per transform in each of the read and near strata, plus 20 random remaining pairs per transform. An attempted 50 per selected stratum ran out of disjoint EasyOCR read edges at round 47. We reduced both quotas to 45 before any generation. The new pair-list SHA-256 is `7b4cbdcd69bca9bb6929270bb339869caf53ac347539824d7d42bbd880745c97`.

## Fixed algorithms and contrasts

* Repeat both 96-proposal searches and verify the original 750 cases against stored results. Mixed uses the first 48 stroke proposals, then 6 fonts times 8 opacity indices (0, 3, 5, 7, 8, 10, 12, 15). Compare the source minimum log probability of the best in each family and break ties toward the strokes. The same decision rule is applied separately for each medium.
* Gray is the original 160-pixel raster. Post thresholds the selected gray output at 128. Binary thresholds every proposal at 128 before source scoring and delivers the corresponding two-level raster. Black is a grayscale value <128. No dithering is used. All three methods have equal budgets within each condition.
* Report each of the two transfer readers and their intersection for all methods, all three rendering conditions and both samples. Report the difference in loss from Gray to Post for Sweep versus Joint. Contrast Binary Joint with Binary Sweep as a medium-controlled follow-up. In the new sample, check the 96-preview mixed strategy against both 96-preview single families on the intersection. Keep failures, and report these results as secondary.
* The transfer reader is called once selection within a block is complete and never determines a submission. The other reader is evaluated on the recovered frames in a separate process.

## Post hoc intervention

The original no-residuals check prompted two additional interventions, both exploratory. On the 636 cases with unmatched strokes on both sides, remove all unmatched X strokes or all unmatched Y strokes, without refitting. In a tighter control choose a single stroke per side with visible areas within a factor of 1.25 and at least ten equivalent black pixels each. Maximize the smaller of the two areas using geometry alone (335 pairs). Compare same-observer target correctness after own versus opposite removal. The contrast is half the sum of the two signed accuracy differences. All rows are included even when the starting drawing failed. A positive value is directional specificity. It does not establish that the stroke is beautiful, decorative, or necessary to a human.
