# Development timeline

| Date | Milestone |
| --- | --- |
| June 14, 2026 | First commit in [cjk-ambigram (private)](https://github.com/fermionoid/cjk-ambigram). The [original source files](june14/) include stroke matching, drawing and test results. |
| June 24, 2026 | The [four-pair demo](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5) shows 人 / 入, 上 / 下, 干 / 士 and 拜 / 挂. The embedded animation matches the one saved in commit `bfe3c15`. |
| July 27, 2026 | I submitted an early version to SIGGRAPH Asia 2026 Posters. |
| December 14, 2026 | I released [Hanzi Ambigrams 1.0](https://github.com/fermionoid/hanzi-ambigrams/releases/tag/v1.0.0) with the offline editor, source code and 750-pair benchmark. |

Dates use UTC+8. The June demo preserves the early prototype. See the [current experiments](../docs/experiment.md) for the updated results.

## Verify the early files

Run `python history/verify_demo.py` from the repository root to check the June 14 files against the [recorded hashes](record.json). Add `--online` to verify the original Gist revision, its creation time and the embedded animation through the GitHub API. Both checks work without access to the private repository.

## 中文

第一版算法于 2026 年 6 月 14 日提交到[原仓库 cjk-ambigram（私有）](https://github.com/fermionoid/cjk-ambigram)。[早期源码](june14/)和[6 月 24 日的演示](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5)都可以直接查看。7 月 27 日，我把早期版本投给了 SIGGRAPH Asia 2026 Posters。12 月 14 日，离线编辑器、源码和 750 对字的实验结果一起开源。
