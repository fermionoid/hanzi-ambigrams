/* Stroke geometry shared by the browser editor and geometry checks. No remote calls. */
'use strict';
const Ink = (()=>{
 const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), ramp=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
 function resample(s,t) {
   const d=[0]; for(let i=1;i<s.length;i++)d.push(d[i-1]+Math.hypot(s[i][0]-s[i-1][0],s[i][1]-s[i-1][1]));
   return Array.from({length:16},(_,k)=>{
     let i=0; const v=k*d.at(-1)/15;
     while(i<d.length-2 && d[i+1]<=v)i++;
     const f=(v-d[i])/((d[i+1]-d[i])||1), a=s[i],b=s[i+1]||s[i];
     let x=(a[0]+(b[0]-a[0])*f)/1024,y=(900-a[1]-(b[1]-a[1])*f)/1024;
     if(t==='rot180'||t==='mirrorH')x=1-x;
     if(t==='rot180'||t==='mirrorV')y=1-y;
     return [x,y];
   });
 }
 // Linear assignment with one dummy row/column per unmatched stroke.
 function assign(cost){
   const n=cost.length,u=Array(n+1).fill(0),v=u.slice(),p=u.slice(),way=u.slice();
   for(let i=1;i<=n;i++){
     p[0]=i;
     let j=0; const best=Array(n+1).fill(Infinity),seen=Array(n+1).fill(false);
     do{
       seen[j]=true;
       let a=p[j], dd=Infinity,nj=0;
       for(let b=1;b<=n;b++)if(!seen[b]){
         const delta=cost[a-1][b-1]-u[a]-v[b];
         if(delta<best[b]){best[b]=delta;way[b]=j}
         if(best[b]<dd){dd=best[b];nj=b}
       }
       for(let b=0;b<=n;b++)if(seen[b]){u[p[b]]+=dd;v[b]-=dd}else best[b]-=dd;
       j=nj;
     }while(p[j]!==0);
     while(j!==0){p[j]=p[way[j]];j=way[j]}
   }
   const a=[];for(let j=1;j<=n;j++)a[p[j]-1]=j-1;return a;
 }
 function match(a,b){
   const n=a.length,m=b.length;
   const len=s=>s.slice(1).reduce((l,[x,y],i)=>l+Math.hypot(x-s[i][0],y-s[i][1]),0);
   const lengths=a.map(len),other=b.map(len);
   const reversals=a.map(()=>[]);
   const C=Array.from({length:n+m},(_,i)=>Array.from({length:n+m},(_,j)=>{
      if(i>=n||j>=m)return i>=n&&j>=m?0:.13;
      const x=a[i],y=b[j],cost=rev=>x.reduce((d,z,k)=>{let w=y[rev?15-k:k];return d+Math.hypot(z[0]-w[0],z[1]-w[1])/16},0);
      const p=cost(false),q=cost(true);
      reversals[i][j]=q<p;
      const norm=m=>Math.hypot(x[15][0]-x[0][0]+m*(y[15][0]-y[0][0]),x[15][1]-x[0][1]+m*(y[15][1]-y[0][1]));
      return Math.min(p,q)+.15*Math.min(norm(1),norm(-1))+.1*Math.abs(lengths[i]-other[j]);
   }));
   return assign(C).slice(0,n).flatMap((j,i)=>j<m&&C[i][j]<.26?[[i,j,reversals[i][j]]]:[]);
 }
 function structure(db,item) {
   const a=db[item.x].map(s=>resample(s,'')),b=db[item.y].map(s=>resample(s,item.T));
   const pairs=item.map||match(a,b),left=[],right=[],kinds=[],x=new Set(),y=new Set();
   for(const [i,j,rev]of pairs){x.add(i);y.add(j);left.push(a[i]);right.push(rev?b[j].slice().reverse():b[j]);kinds.push('shared')}
   for(const [v,d,s]of [[a,x,'X'],[b,y,'Y']]){
     v.forEach((q,i)=>{if(!d.has(i)){left.push(q);right.push(q);kinds.push(s)}});
   }
   let z=[.5,.115,1.20,1.,0.,...kinds.flatMap(k=>[0,0,0,k==='shared'?1:.40,0])];
   if(item.z)z=item.z;
   if(z.length!==5+5*left.length)throw new Error('Shape parameters do not match the stroke inventory.');
   return {left,right,kinds,z,n:pairs.length,k:left.length,base:clamp(.153/Math.sqrt(.5*(a.length+b.length)),.032,.087)};
 }
 function draw(g,settings={}){
   let z=g.z,[t,tip,swell,w,slant]=z;
   const {bias=0,weight=1,accent=1}=settings;
   const rows=g.left.map((s,j)=>{const k=5+j*5,a=clamp(t+bias+z[k],0,1);
     return s.map(([x,y],i)=>{let v=g.right[j][i],q=Math.exp(-Math.pow(i/15-.5,2)/.08);return [x*(1-a)+v[0]*a+q*z[k+1],y*(1-a)+v[1]*a+q*z[k+2]]})
   });
   const pts=rows.flat(),xx=pts.map(p=>p[0]),yy=pts.map(p=>p[1]);
   const lo=Math.min(...xx),hi=Math.max(...xx),up=Math.min(...yy),bt=Math.max(...yy);
   const scale=.68/Math.max(.1,hi-lo,bt-up);
   return rows.map((s,j)=>{
     const k=5+j*5;
     const mapped=s.map(([x,y])=>{const h=(y-.5*(bt+up))*scale;return [(x-.5*(lo+hi))*scale+.5-slant*h,h+.5]});
     let a=Array.from({length:64},(_,i)=>{
       const f=15*i/63,u=Math.min(14,Math.floor(f));
       return mapped[u].map((x,h)=>x+(mapped[u+1][h]-x)*(f-u));
     });
     for(let l=0;l<3;l++)a=a.map((q,i)=>i===0||i===63?q:q.map((v,h)=>(a[i-1][h]+2*v+a[i+1][h])*.25));
     const width=z[k+3]*w*g.base*weight*(g.kinds[j]==='shared'?1:accent);
     if(width<=.003)return null;
     let l=[],r=[];
     a.forEach(([x,y],i)=>{
       const q=i/63, before=a[Math.max(0,i-1)],after=a[Math.min(i+1,63)],dx=after[0]-before[0],dy=after[1]-before[1];
       const taper=ramp(q/Math.max(.03,tip))*ramp((1-q)/Math.max(.03,tip));
       const radius=.5*width*(1+(swell-1)*Math.exp(-Math.pow((q-.2)/.17,2)))*(.25+.75*taper)*(1+z[k+4]*(1-2*q));
       const v=radius/Math.max(1e-12,Math.hypot(dx,dy));
       l.push([x-dy*v,y+dx*v]);r.push([x+dy*v,y-dx*v]);
     });
     return l.concat(r.reverse());
   });
 }
 const matrix={mirrorH:'matrix(-1 0 0 1 1024 0)',mirrorV:'matrix(1 0 0 -1 0 1024)',rot180:'matrix(-1 0 0 -1 1024 1024)'};
 function paths(g,p,hidden,colors=false){
   return p.map((poly,i)=>{
     if(!poly||hidden.has(i))return '';
     const shade=colors?(g.kinds[i]==='X'?'#ae3926':g.kinds[i]==='Y'?'#236d72':'#242323'):'#191815';
     const points=poly.map(q=>q.map(v=>(1024*v).toFixed(2)).join(',')).join(' ');
     return '<polygon data-layer="'+g.kinds[i]+'" fill="'+shade+'" points="'+points+'"/>';
   }).join('');
 }
 return {structure,draw,paths,matrix};
})();
if(typeof module!=='undefined')module.exports=Ink;
