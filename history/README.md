# Development record

This repository publishes an independent implementation of Hanzi ambigrams. Its public commits have their real release dates. The research was already under way several months earlier.

| Date (UTC+8) | What can be checked |
| --- | --- |
| 14 June 2026 | The original private repository began with commit `d13e9728a9daab5e23faf1ff04df8ef01122341e`. The [source extracts](june14/) preserve the original code for resampling, correspondence and drawing. The example table includes successes and failures. |
| 24 June 2026 | A render-in-the-loop implementation and a four-pair animation existed by this date. The [original GitHub Gist revision](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5) is dated 10:18:54 UTC. The demo shows 人/入, 上/下, 干/士 and 拜/挂. The animation matches the copy in the original source commit `bfe3c157be85abd06efe4a93d4f786ae2827b076`. |
| 27 July 2026 | An earlier version was submitted to SIGGRAPH Asia Posters. The submission was not accepted. The archived PDF and representative image match the fingerprints on the private submission receipt. |
| December 2026 | The project was re-evaluated on distinct targets with independent readers, stroke-removal controls and binary outputs. This is the first open-source release of this package. |

The June link is an archival copy of an unlisted preview. Its footer and research claims reflect that early draft. The owner has authorized linking the unchanged revision. Please use the current repository for results. In particular, self-symmetry is a poor proxy for two different readings.

The dates identify different events. Git author dates alone are editable. The Gist API lets a reader check an externally hosted artifact and its creation time without access to the private project. Neither a private submission nor an unlisted preview establishes a public release on its creation date. No claim is made to inventing ambigrams, to being the first to automate them, or about the intentions of other developers.

## Verify the record

Run `python history/verify_demo.py` for offline checks. Add `--online` to fetch that single immutable revision from the GitHub API, verify the owner, date and HTML fingerprint, and compare the embedded animation against the June commit. No API key is required. The [record](record.json) lists the file fingerprints. The archived extracts have a trailing .txt extension so that they are never imported by the current code.

## 中文

这份代码在 2026 年 12 月整理公开。原仓的第一版算法可追溯到 6 月 14 日。6 月 24 日保存的四组字形动画可以通过 GitHub 固定版本独立核验。7 月曾投 SIGGRAPH Asia Posters，未获录用。此处记录各阶段发生的时间，不把内部开发和未列出演示的日期当作公开发布日期。
