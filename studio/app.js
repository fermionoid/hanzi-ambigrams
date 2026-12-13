'use strict';
(()=>{
 const d=JSON.parse(document.getElementById('payload').textContent);
 const db=d.fontdata.medians,$=s=>document.getElementById(s),many=s=>Array.from(document.querySelectorAll(s));
 const words={
 name:['一字两读','一字两读'],how:['原理与数据','Study'],blind:['先猜读法','Hide targets'],reveal:['揭晓读法','Reveal targets'],switch:['换字','Browse'],flip:['翻转','Flip'],space:['空格','Space'],restore:['复原','Reset'],
 export:['导出 SVG','Save SVG'],anatomy:['笔画拆解','Stroke layers'],colors:['区分笔画来源','Color by origin'],all:['全部','All'],shared:['只留共用','Shared'],edit:['调节笔形','Edit strokes'],bias:['偏向','Blend'],weight:['笔宽','Width'],accent:['独用笔宽','Extra width'],
 picked:['选集','Picks'],cues:['遮笔实验','Ablation'],bank:['实验字库','All 750'],custom:['自由配字','Make a pair'],any:['所有结果','All outcomes'],bothpass:['两模型都通过','Both passed'],stable:['三次都通过','Passed 3 seeds'],split:['两模型有分歧','Disagreement'],fail:['两模型都未通过','Both missed'],source:['正面','Upright'],other:['翻面','Transformed'],action:['变换','Transform'],make:['生成草图','Compose'],footer:['同一张字形，换个方向读。','One drawing, two readings.'],sources:['来源与许可','Credits & license'],tap:['轻触字形翻转','Tap to flip'],
 mirrorH:['左右镜像','Left–right reflection'],mirrorV:['上下镜像','Top–bottom reflection'],rot180:['旋转 180°','Half-turn · 180°'],anyT:['所有方向','All transforms'],
 close:['关闭','Close'],back:['上一组','Previous group'],forward:['下一组','Next group'],example:['演示','DEMO'],sketch:['草图','SKETCH'],
 hint:['输入一个或两个汉字','Find by either character'],missing:['请填入字库收录的两个单字。','Enter one supported character in each field.'],none:['没有符合条件的字对。试试换一个字或筛选条件。','No match. Try a different character or filter.'],
 n_picked:['精选含新生成的示例和实验字对。点击字形翻面，试试你能读出什么。','Selected examples and study pairs. Tap the drawing to test your own reading.'],
 n_bank:['750 对固定目标，包含失败样本。筛选依据是独立模型对原图的双向识别。','All 750 preselected targets, including failures. Filters refer to the original, unedited drawing.'],
 n_cues:['这 9 对字在两套模型上都出现方向特异的读法变化。试着分别遮掉正面和翻面独用的笔画。','For these 9 cases, removing one side’s unmatched strokes selectively changed that reading in both models. Try either mask.'],
 n_custom:['从本地的 9,574 个字形与部件中任选两个。浏览器按笔画几何配对，草图未经模型验证。','Choose two of 9,574 local glyphs and components. The browser matches strokes geometrically. Sketches are untested.'],
 local:['新字形只在此设备上生成。可用上方滑杆微调。','Generated locally. Use the sliders to tune your drawing.'],
 flipX:['返回正面','Show upright'],flipY:['翻到反面','Flip drawing'],noinfo:['当前改动没有实测读数。复原可查看原图记录。','No measured readings for this edit. Reset to inspect the stored results.'],
 free:['几何草图，尚未做识别测试。可下载后继续编辑。','Geometric sketch. No recognition test. Export to continue editing.'],
 try:['先读出这个字，再翻面。答案随时可以揭晓。','Read it once, then flip it. Reveal the targets when ready.'],
 manual:['手选示例，仅作演示，不计入 750 对测试。','Selected illustration outside the 750-pair test.'],
 norec:['此遮挡没有对应的实测图。','No stored readout for this mask.'],
 modnote:['读数来自黑色原图，不对分色图重新评分。','Readings refer to the black drawing. Color is explanatory.'],
 quote:['正面独用','Upright only'],ref:['翻面独用','Other only'],joint:['共用','Shared'],stage:['点击翻转字形','Flip the drawing'],
 removed:['已遮挡','Hidden'],intro:['演示与证据','Demo & evidence']};
 let en=d.locale==='en',tab='picked',page=0,face=0,blind=false,mask='both',mode='any',dir='anyT';
 let list=d.picked,idx=0,item=list[0],g,settings,custom=null;
 const W=key=>words[key][+en],S=(x,y)=>en?y:x;
 const pageSize=8,pages=()=>Math.max(1,Math.ceil(list.length/pageSize));
 const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const badge=(txt,k)=>'<span class="leg'+k+'"><b></b>'+esc(txt)+'</span>';
 const names=()=>blind?['A','B']:[item.x,item.y];
 function text(id,s){$(id).textContent=s}
 function options(sel,vals,preset){sel.innerHTML=vals.map(k=>'<option value="'+k+'">'+W(k)+'</option>').join('');sel.value=preset}
 function label(){
  document.documentElement.lang=en?'en':'zh-CN';
  document.title=S('一字两读 · 汉字双向字','Hanzi Ambigrams · One drawing, two readings');
  many('[data-t]').forEach(e=>e.textContent=W(e.dataset.t));
  for(const [id,k]of [['close','close'],['prev','back'],['next','forward'],['turn','stage'],['sideX','source'],['sideY','other'],['query','hint']])$(id).setAttribute('aria-label',W(k));
  text('lang',en?'中文':'EN');$('query').placeholder=W('hint');
  options($('direction'),['anyT','mirrorH','mirrorV','rot180'],dir);
  options($('ct'),['mirrorH','mirrorV','rot180'],$ ('ct').value||'mirrorV');
  if(custom)text('customMessage',W('local'));
 }
 function svgBody(p){return '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 1024 1024">'+p+'</svg>'}
 function getMask(){
  const hidden=new Set();
  g.kinds.forEach((k,i)=>{
   if((mask===('stroke'+i))||(mask==='hideX'&&k==='X')||(mask==='hideY'&&k==='Y')||(mask==='nores'&&k!=='shared'))hidden.add(i)
  });return hidden
 }
 function currentPaths(){return Ink.paths(g,Ink.draw(g,settings),getMask(),$('color').checked)}
 function stage(){
   const [x,y]=names();
   const orig=item.id>=0&&item.id<750;
   text('caseIndex',item.custom?W('sketch'):orig?'ID '+String(item.id).padStart(3,'0')+'  ·  '+S('实验字对','TEST PAIR'):W('example')+' · '+item.code);
   text('type',W(item.T));text('hide',blind?W('reveal'):W('blind'));
   text('orientation',W(face?'other':'source')+'  ·  '+(face?y:x));
   text('sideX',x);text('sideY',y);$('sideX').classList.toggle('active',!face);$('sideY').classList.toggle('active',!!face);
   $('turn').setAttribute('aria-pressed',String(!!face));
   text('flipLabel',blind?W(face?'flipX':'flipY'):S((face?'翻回「':'翻到「')+(face?x:y)+'」','Flip to '+(face?x:y)));
   text('maskX',S('遮「'+x+'」','Hide '+x));text('maskY',S('遮「'+y+'」','Hide '+y));
   const nx=g.kinds.filter(k=>k==='X').length,ny=g.k-g.n-nx;
   $('maskX').disabled=!nx;$('maskY').disabled=!ny;
   many('[data-mask]').forEach(b=>{
     b.classList.toggle('active',mask===b.dataset.mask);
     b.setAttribute('aria-pressed',String(mask===b.dataset.mask));
     if(b.dataset.mask==='nores')b.disabled=!(nx+ny);
   });
   $('legend').innerHTML=badge(W('joint')+' '+g.n,'B')+badge(S(x+' 独用 ',x+' only ')+nx,'X')+badge(S(y+' 独用 ',y+' only ')+ny,'Y');
   const solo=nx+ny===0;
   $('solo').hidden=!solo;
   $('masks').hidden=solo;
   $('color').parentNode.hidden=solo;
   $('accent').parentNode.hidden=solo;
   if(solo){
    $('legend').textContent=S('这 '+g.k+' 笔由两个字共用。可以单独遮掉一笔。','All '+g.k+' strokes are shared. Hide one to inspect its role.');
    $('solo').replaceChildren();
    const count=Math.min(g.k+1,6);
    $('solo').style.gridTemplateColumns='repeat('+count+',1fr)';
    for(let j=-1;j<g.k;j++){
      const key=j<0?'both':'stroke'+j;
      const b=document.createElement('button');b.textContent=j<0?W('all'):S('遮 '+(j+1),'Hide '+(j+1));
      b.classList.toggle('active',key===mask);b.setAttribute('aria-pressed',String(key===mask));b.disabled=j===0&&g.k===1;
      b.onclick=()=>{mask=key;stage();$('solo').children[j+1].focus({preventScroll:true})};$('solo').append(b);
    }
   }
   const changed=settings.bias!==0||settings.weight!==1||settings.accent!==1;
   let note;
   if(blind)note=W('try');
   else if(item.custom)note=S('先翻面看效果，再调节两组笔画的占比。','Flip to check the result, then adjust the blend.');
   else if(!orig)note=W('manual');
   else if(tab==='cues'&&$('color').checked)note=S('分别遮掉红笔和青笔，看哪一面失去读法。','Hide each group in turn. Which reading disappears?');
   else note=S('3 次生成中，有 '+item.stable+' 次两套模型都读对了正反面。','Both test readers got both views right in '+item.stable+' of 3 runs.');
   text('description',note);
   $('verdict').innerHTML='';
   if(blind)text('verdict',S('目标字与识别记录已隐藏。','Target labels and model readings are hidden.'));
   else if(item.custom)text('verdict',W('free'));
   else if(changed)text('verdict',W('noinfo'));
   else if(!item.read?.[mask])text('verdict',W('norec'));
   else {
    const r=item.read[mask];
    const fmt=a=>a.map((s,i)=>'<strong class="'+(s===[item.x,item.y][i]?'pass':'')+'">'+esc(s||'∅')+'</strong>').join(' / ');
    const tag=$('color').checked&&!solo?W('modnote'):S('模型按正面 / 翻面顺序读图，未做真人评分。','Upright / flipped predictions. No human scores.');
    $('verdict').innerHTML='<div>PP-OCRv4　'+fmt(r[0])+'　　 CNN　'+fmt(r[1])+'</div><div>'+tag+'</div>';
   }
   $('glyph').innerHTML=svgBody(currentPaths());
   const symbols={rot180:'M4 9a8 8 0 1 1 .4 6M4 3v6h6',mirrorH:'M11 2V20M3 5V17L8 11ZM19 5V17L14 11Z',mirrorV:'M2 11H20M5 3H17L11 8ZM5 19H17L11 14Z'};
   $('icon').innerHTML='<svg viewBox="0 0 22 22" aria-hidden="true"><path d="'+symbols[item.T]+'"/></svg>';
   $('glyph').className=face?item.T:'';
   $('download').disabled=!$('glyph').querySelector('polygon');
 }
 function reset(snap=true){
  face=0;mask='both';settings={bias:0,weight:1,accent:1};
  ['bias','weight','accent'].forEach(k=>{$(k).value=settings[k]*100;text(k+'Val',k==='bias'?'0':'100%')});
  if(snap){$('glyph').className='snap';void $('glyph').offsetWidth}
  stage();
 }
 function flip(){face=1-face;stage()}
 function openItem(k,scroll=false){
   if(!list.length)return;
   idx=(k+list.length)%list.length;page=Math.floor(idx/pageSize);item=list[idx];
   g=Ink.structure(db,item);$('color').checked=(tab==='cues'&&!blind);reset();cards();
   if(scroll&&window.matchMedia('(max-width:760px)').matches)$('turn').closest('.paper').scrollIntoView({block:'start'});
 }
 function cards(){
   const customMode=tab==='custom';
   many('[data-tab]').forEach(b=>{b.classList.toggle('current',b.dataset.tab===tab);b.setAttribute('aria-pressed',String(b.dataset.tab===tab))});
   $('filters').hidden=tab!=='bank';$('custom').hidden=!customMode;$('cards').hidden=customMode;
   $('prev').parentNode.hidden=customMode||list.length<=pageSize;
   text('listNote',!customMode&&!list.length?W('none'):W('n_'+tab));
   text('total',S(list.length+' 对',list.length+' pairs'));text('pageNo',(page+1)+' / '+pages());
   $('cards').replaceChildren();
   if(customMode)return;
   list.slice(page*pageSize,page*pageSize+pageSize).forEach((q,t)=>{
     const i=page*pageSize+t,b=document.createElement('button'),f=Ink.structure(db,q);
     b.className='card'+(q===item?' active':'');
     b.setAttribute('aria-label',(blind?'#'+(i+1):q.x+' · '+q.y)+' '+W(q.T));
     b.setAttribute('aria-pressed',String(q===item));
     b.innerHTML=svgBody(Ink.paths(f,Ink.draw(f),new Set()))+'<span>'+(blind?'# '+String(1+i).padStart(2,'0'):q.x+' ↔ '+q.y)+'</span>';
     b.onclick=()=>openItem(i,true);$('cards').append(b);
   });
 }
 function filter(){
  mode=$('status').value;dir=$('direction').value;
  const q=Array.from($('query').value.trim().replace(/\s+/g,''));
  list=d.bank.filter(i=>{
   const n=i.passes[0]+i.passes[1];
   const ok={any:true,both:n===2,stable:i.stable===3,split:n===1,fail:n===0}[mode];
   return ok&&(dir==='anyT'||dir===i.T)&&q.every(k=>i.x===k||i.y===k);
  });
  page=0;if(list.length)openItem(0);else cards();
 }
 function selectTab(key){
  tab=key;page=0;
  if(key==='bank')return filter();
  if(key==='custom'){list=custom?[custom]:[];if(custom)openItem(0);else cards();$('cx').focus({preventScroll:true});$('cx').select();return}
  list=d[tab];openItem(0);
 }
 function save(){
  const [x,y]=names(),name='Hanzi-'+x+y+'-'+item.T+'-'+mask+(face?'-turned':'')+'.svg';
  const license='Adapted 2026-12-14 from Make Me a Hanzi stroke medians via matching, interpolation and variable-width ribbons. Arphic Public License. No warranty.\n'+d.license;
  const markup='<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><title>'+esc(x+' / '+y)+'</title><metadata>'+esc(license)+'</metadata><g'+(face?' transform="'+Ink.matrix[item.T]+'"':'')+'>'+currentPaths()+'</g></svg>';
  const blob=new Blob([markup],{type:'image/svg+xml;charset=utf-8'}),url=URL.createObjectURL(blob);
  const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),4000);
 }
 function explain(credits=false){
   let blocks=[];
   if(credits){
    blocks=[
     [W('sources'),S('页面离线运行，不上传你的输入。字形取自 Make Me a Hanzi 的 graphics.txt。2026 年 12 月 14 日提取 9,574 条中线记录，并通过配对、插值及变宽描边生成衍生轮廓。','The page works offline and sends no input. On 14 December 2026 we extracted 9,574 centerline entries from Make Me a Hanzi graphics.txt and generated modified outlines through matching, interpolation and variable-width drawing.')],
     [S('字形授权','Glyph license'),'© 1999 Arphic Technology Co., Ltd. '+S('字形及其改作沿用 Arphic Public License。无担保。下方附完整许可。','Modified glyph data retain the Arphic Public License and carry no warranty. The full license follows.')]];
   }else{
    blocks=[
     [W('intro'),S('一个字形有两个目标读法。正面读第一个字，左右镜像、上下镜像或旋转 180° 后读第二个字。按钮只变换同一组轮廓。','One drawing has two target readings. Read the first character upright and the second after a reflection or a half-turn. The button transforms the same outlines.')],
     [S('看一笔负责哪一面','Which strokes carry each reading?'),S('先把第二个字翻到第一个字的坐标系，按位置、走向与长度匹配笔画。匹配的两笔共用一条线。剩余笔画各自保留，可以调粗、调细或遮掉。分色时，黑色表示共用，朱红表示正面独用，青色表示翻面独用。','Map the second character into the first character’s coordinates. Match strokes by location, direction and length. A matched pair shares one path. Unmatched strokes remain editable. Black marks shared paths, red marks upright-only paths and teal marks flipped-only paths.')],
     [S('如何读实验记录','Reading the evidence'),S('实验字库包含 750 对不同的目标字，字符不重复。EasyOCR 和 CnOCR 为每对字从 96 个方案中选一个。未参与搜索的 PP-OCRv4 与卷积神经网络（CNN）随后分别识别两张 160 像素实验图。界面显示第一次运行的原始读数。∅ 表示未读出文字。重复 3 次有 55 对每次都通过两套模型。','The benchmark contains 750 pairs with no repeated character. EasyOCR and CnOCR select a drawing from 96 proposals. PP-OCRv4 and a separate convolutional neural network (CNN) then read the original 160-pixel experimental images. The display shows the first run. ∅ denotes an empty prediction. Both test models passed 55 pairs across all three seeds.')],
     [S('边界','Limits'),S('浏览器用矢量放大展示，读数来自保存的实验位图。手动修改和自选草图不会在浏览器里重新评分。模型认得的字，人不一定认得。选集含单独筛选的演示例，不能用来估算成功率。','The browser displays vector outlines. Stored predictions come from the experimental raster. Edits and custom sketches are not rescored. Model agreement does not establish human readability. Curated illustrations cannot estimate the success rate.')]
    ];
   }
   $('detail').innerHTML=blocks.map(([a,b],i)=>'<h'+(i?3:2)+'>'+esc(a)+'</h'+(i?3:2)+'><p>'+esc(b)+'</p>').join('');
   if(credits)$('detail').innerHTML+='<a rel="noreferrer" href="https://github.com/skishore/makemeahanzi/tree/bddc96d41bef78427ed0e034e9f7e31d71fd1b92" target="_blank">Make Me a Hanzi ↗</a><pre>'+esc(d.license)+'</pre>';
   $('dialog').showModal();$('dialog').scrollTop=0;
 }
 $('turn').onclick=$('toggle').onclick=flip;
 $('sideX').onclick=()=>{face=0;stage()};$('sideY').onclick=()=>{face=1;stage()};
 $('color').onchange=stage;$('reset').onclick=()=>{$('color').checked=false;reset()};
 $('hide').onclick=()=>{blind=!blind;stage();cards()};
 $('download').onclick=save;
 $('lang').onclick=()=>{en=!en;label();stage();cards()};
 many('[data-tab]').forEach(b=>b.onclick=()=>selectTab(b.dataset.tab));
 many('[data-mask]').forEach(b=>b.onclick=()=>{mask=b.dataset.mask;stage()});
 ['bias','weight','accent'].forEach(k=>$(k).oninput=()=>{
   settings[k]=Number($(k).value)/100;text(k+'Val',$(k).value+(k==='bias'?'':'%'));stage()
 });
 $('query').oninput=filter;$('direction').onchange=filter;$('status').onchange=filter;
 $('prev').onclick=()=>{page=(page+pages()-1)%pages();cards()};$('next').onclick=()=>{page=(page+1)%pages();cards()};
 $('custom').onsubmit=e=>{
   e.preventDefault();
   const x=$('cx').value.trim(),y=$('cy').value.trim(),T=$('ct').value;
   if(![x,y].every(k=>Array.from(k).length===1&&Object.hasOwn(db,k))){text('customMessage',W('missing'));return}
   custom={x,y,T,custom:true};list=[custom];openItem(0);text('customMessage',W('local'));
 };
 $('about').onclick=()=>explain();$('credits').onclick=()=>explain(true);$('close').onclick=()=>$('dialog').close();
 $('dialog').onclick=e=>{if(e.target===$('dialog')){let r=$('dialog').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('dialog').close()}};
 document.addEventListener('keydown',e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||$('dialog').open||['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;
  if(e.code==='Space'){if(e.target.matches('button:focus-visible,summary:focus-visible'))return;e.preventDefault();flip()}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();openItem(idx+(e.key==='ArrowRight'?1:-1))}
 });
 label();openItem(0);
})();
