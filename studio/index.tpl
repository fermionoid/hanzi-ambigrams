<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>一字两读 · Hanzi Ambigrams</title>
<style>@@STYLE@@</style>
</head>
<body><main>
<header>
 <div class="brand"><svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="3.8" stroke-linecap="square"><path d="M24 5V43 M24 13H36 M7 24H41 M24 35H12"/></g></svg>
 <div><b data-t="name">一字两读</b><small>HANZI AMBIGRAMS</small></div></div>
 <nav><button id="about" data-t="how">原理与数据</button><button id="lang">EN</button></nav>
</header>
<section class="hero">
 <div class="paper">
  <div class="stripe"><span id="caseIndex"></span><button class="subtle" id="hide" data-t="blind">先猜读法</button></div>
  <button id="turn" class="ink" aria-label="翻转字形">
   <svg id="grid" viewBox="0 0 400 400" aria-hidden="true"><path d="M200 0V400M0 200H400M0 0L400 400M400 0L0 400"/><circle cx="200" cy="200" r="198"/></svg>
   <div id="glyph"></div>
  </button>
  <div class="stripe base"><span id="orientation"></span><span class="keyboard"><kbd>←</kbd> <kbd>→</kbd> <span data-t="switch">换字</span>　<kbd data-t="space">空格</kbd> <span data-t="flip">翻转</span></span><span class="mobile" data-t="tap">轻触字形翻转</span></div>
 </div>
 <div class="inspector">
  <div class="titleline"><div id="type"></div><button id="reset" class="subtle" data-t="restore">复原</button></div>
  <h1><button id="sideX" aria-label="正面"></button><svg viewBox="0 0 58 27" aria-hidden="true"><path stroke="currentColor" fill="none" stroke-width="1.6" d="M1 9H54L45 1M57 18H4L13 26"/></svg><button id="sideY" aria-label="翻面"></button></h1>
  <p class="caption" id="description"></p>
  <div class="tools"><button class="primary" id="toggle"><span id="icon"></span><span id="flipLabel"></span></button><button id="download" class="secondary"><svg viewBox="0 0 22 22" aria-hidden="true"><path d="M11 2V15M5 9L11 15L17 9M3 15V20H19V15"/></svg><span data-t="export">导出 SVG</span></button></div>
  <div class="strip"><h2 data-t="anatomy">笔画拆解</h2><label class="check"><input id="color" type="checkbox"><span></span><span data-t="colors">来源分色</span></label></div>
  <div id="masks" class="segments"><button data-mask="both" data-t="all">全部</button><button data-mask="hideX" id="maskX"></button><button data-mask="hideY" id="maskY"></button><button data-mask="nores" data-t="shared">只留共用</button></div>
  <div id="solo" class="segments" hidden></div><div class="legend" id="legend"></div>
  <div id="verdict" aria-live="polite"></div>
  <details id="edit"><summary><span data-t="edit">调节笔形</span><span></span></summary>
   <div id="sliders">
   <label><span data-t="bias">偏向</span><input type="range" min="-50" max="50" value="0" id="bias"><output id="biasVal">0</output></label>
   <label><span data-t="weight">笔宽</span><input type="range" min="40" max="155" value="100" id="weight"><output id="weightVal">100%</output></label>
   <label><span data-t="accent">独用笔宽</span><input type="range" min="0" max="220" value="100" id="accent"><output id="accentVal">100%</output></label>
   </div>
  </details>
 </div>
</section>
<section class="collection">
 <div class="bar"><div class="tabs" id="tabs"><button data-tab="picked" data-t="picked">选集</button><button data-tab="cues" data-t="cues">遮笔实验</button><button data-tab="bank" data-t="bank">实验字库</button><button data-tab="custom" data-t="custom">自由配字</button></div>
 <div class="page"><button id="prev" aria-label="上一组">←</button><span id="pageNo"></span><button id="next" aria-label="下一组">→</button></div>
 </div>
 <div id="filters" hidden><input id="query" maxlength="4" type="search" aria-label="查找字形" placeholder="输入一个或两个汉字"><select id="status"><option value="any" data-t="any">所有结果</option><option value="both" data-t="bothpass">两模型都通过</option><option value="stable" data-t="stable">三次都通过</option><option value="split" data-t="split">两模型有分歧</option><option value="fail" data-t="fail">两模型都未通过</option></select>
 <select id="direction"></select><span id="total"></span></div>
 <p id="listNote"></p>
 <div id="cards"></div>
 <form id="custom" hidden>
 <div class="customControls"><label><span data-t="source">正面</span><input id="cx" value="水" autocomplete="off" maxlength="2"></label>
 <label><span data-t="other">翻面</span><input id="cy" value="火" autocomplete="off" maxlength="2"></label>
 <label><span data-t="action">变换</span><select id="ct"></select></label><button type="submit" class="primary" data-t="make">生成草图</button></div>
 <p id="customMessage" role="status"></p>
 </form>
</section>
<footer><span data-t="footer">同一张字形，换个方向读。</span><button class="subtle" id="credits" data-t="sources">来源与许可</button></footer>
</main>
<dialog id="dialog"><button id="close" aria-label="关闭">×</button><div id="detail"></div></dialog>
<script id="payload" type="application/json">@@DATA@@</script>
<script>@@GEOMETRY@@</script>
<script>@@APP@@</script>
</body></html>
