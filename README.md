# Hanzi Ambigrams · 一字两读

**One drawing, two Hanzi.** Flip 水 vertically to look for 火, or turn 悲 upside down to look for 罪. The second view always uses the same strokes.

![One drawing per pair. The same paths reflect vertically, rotate by a half-turn, or reflect horizontally.](docs/turn.gif)

**[Download the offline studio](https://github.com/fermionoid/hanzi-ambigrams/releases/download/v1.0.0/Hanzi-Ambigrams.html)** · [June 2026 demo](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5) · [Development record](history/) · [Methods and results](docs/experiment.md) · [中文](#中文)

Save `index.html` and open it in a modern browser. The single file includes the editor, examples and stroke data. No installation, network connection, model downloads or account needed.

- Click the drawing or press Space to switch readings. Arrow keys cycle through pairs. Hide the labels to try reading first.
- Open **Ablation**. Hide each character's unmatched strokes and inspect the two held-out predictions. The numbers describe saved black-on-white rasters.
- Browse all 750 target pairs, including failures. Filter by transform, reader disagreement or repeatability.
- In **Make a pair**, combine any two of 9,574 supported glyphs and components. Tune the blend, edit stroke widths, then save the visible orientation as a vector SVG. Custom drawings use a geometric initializer. They have no measured accuracy.

## Where this started

I began this project in June 2026. The original implementation already included stroke correspondence, rotation and mirror tests on June 14. A [timestamped four-pair demo](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5) survives in its original June 24 revision. An earlier version was submitted to SIGGRAPH Asia Posters in July and was not accepted. The public code package dates from December. [Check the artifacts and chronology](history/README.md).

## From geometry to a reading

We match the first character’s strokes to an inverse view of its partner. Each accepted match shares a centerline. Unmatched strokes remain separately adjustable. A search varies the paths and pen widths to support both target labels. This gives a way to ask a concrete question about a specific stroke. Which reading changes when that stroke disappears?

Two observations shaped the release.

1. A glyph close to its own reflection often reads as **itself**. On 3,000 simplified characters in the original left–right reflection scan, 377 of 468 successful two-view reads returned the same character and only 91 returned a different one.
2. A design can succeed in one recognizer and fail in another. The main benchmark fixes 750 distinct pairs before drawing and uses 1,500 non-repeating characters. Each method examines 96 candidates per pair with two source readers. Two other models score the selected image.

| Exact two-view successes out of 750 | PP-OCRv4 | Separate 3,000-class CNN | Both on the same image |
|---|---:|---:|---:|
| Stroke search | 236 | 225 | 127 |
| Font opacity sweep | 282 | 189 | 116 |
| Stroke search, thresholded after selection | 236 | 221 | 123 |
| Font sweep, thresholded after selection | 54 | 86 | 24 |

The comparison changes with the reader and output medium. Among separate one-bit controls, optimal transport interpolation gave the highest main-set intersection, 151/750. A shape-based control led the 330-pair extension. [See all controls](results/shapes_table.csv). On grayscale images, the difference between 127 and 116 joint successes is inconclusive. The benchmark mixes three selection strata. These are **machine readings on a selected inventory**, with no claim of human legibility or general success on arbitrary pairs. See [results and controls](docs/experiment.md).

## Render from Python

Use Python 3.10 or later. After downloading the source, run these commands from its root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python ambigram.py 水 火 -t mirrorV
python ambigram.py 悲 罪 -t rot180
python ambigram.py 人 入 -t mirrorH --mode geometry
python -m unittest discover -s tests
```

Each run writes the upright SVG, two PNGs and a parameter record to `drawing/`. Use `--out` for an alternate location. By default saved examples use their measured parameters and other pairs use a geometric sketch. The optional `--mode search` needs local recognition models. See [research setup](docs/experiment.md). No weights are bundled.

## 中文

**一字两读**是一个汉字双向字实验。点一下“水”，同一组笔画上下翻转，就能试着读出“火”。“悲”和“罪”则要旋转 180°。可以先隐藏答案，再看自己的第一反应。

下载 [单文件演示](https://github.com/fermionoid/hanzi-ambigrams/releases/download/v1.0.0/Hanzi-Ambigrams.html)，保存为 `index.html`，直接在浏览器打开。选集展示作品，遮笔实验演示独用笔画的作用，实验字库保留全部成败记录。自由配字支持 9,574 个字形及部件，可以导出 SVG，无需联网。自选草图未跑识别模型。

项目于 2026 年 6 月开始开发，[6 月 24 日的四组动画](https://gist.github.com/fermionoid/baccf7b9b05e2f348c54609a814935cf/ffe20b4bff33ba46e0b424b20330cd9625422df5)仍可按原始版本核验，7 月曾投稿。12 月整理开源。实测中，预测镜像后仍是原字与预测读出指定的另一个字，难度差别很大。两个模型都识别成功也不保证人能读对。

## Credits and reuse

Related projects include [Shirakawa and Uchida’s Ambifusion](https://doi.org/10.1007/978-3-031-41682-8_20), [Otsu et al.'s kanji study](https://doi.org/10.11371/wiieej.21.04.0_87), [THEi’s Chinese ambigram project](https://thei.edu.hk/thei-research-webinar-creating-chinese-ambigrams-with-neural-networks-was-successfully-held-on-13-march-2025/) and [Claudio Drews’s Sinogram Ambigrams](https://github.com/ClaudioDrews/sinogram-ambigram).

Original software is under [MIT](LICENSE). [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) stroke data and derived glyphs retain the [Arphic Public License](licenses/ARPHICPL.TXT). See [notices](NOTICE.md) and [citation metadata](CITATION.cff).
