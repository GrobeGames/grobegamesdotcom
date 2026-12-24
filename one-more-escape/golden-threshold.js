// Golden Threshold (A1), six seconds. The approved lettering is baked into the
// supplied image so the brand never depends on fonts installed on the device.
function goldenThreshold(canvas, plate) {
 const hi='#fff8ce',mid='#f7c468',lo='#a56527',shade='#331708',wood='#152737',dark='#020b13',fire='#ffb94d';
 const c=canvas.getContext('2d'),scale=canvas.width/1000;
 const PI=Math.PI,tau=2*PI,clamp=v=>Math.max(0,Math.min(1,v));
 const smooth=t=>(t=clamp(t),t*t*(3-2*t));
 const opening=t=>smooth((t-.46)/1.42)*(1-smooth((t-3.86)/1.46));
 function gradient(x,y,X,Y,stops) {
   const g=c.createLinearGradient(x,y,X,Y);
   stops.forEach((s,i)=>g.addColorStop(i/(stops.length-1),s));return g
 }
 function paint(p,f,s,w=1){
   if(f){c.fillStyle=f;c.fill(p)}
   if(s){c.lineWidth=w;c.strokeStyle=s;c.stroke(p)}
 }
 function path(d,f,s,w){paint(new Path2D(d),f,s,w)}
 function line(d,s,w=1){path(d,null,s,w)}
 function ring(x,y,r,f,s,w=1){const p=new Path2D();p.arc(x,y,r,0,tau);paint(p,f,s,w)}
 function glow(x,y,r,col,o=1,ry=r){
   c.save();c.globalAlpha*=o;c.translate(x,y);c.scale(r,ry);
   const g=c.createRadialGradient(0,0,0,0,0,1);
   g.addColorStop(0,col);g.addColorStop(.32,col+'60');g.addColorStop(1,col+'00');
   c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore()
 }
 function star(x,y,r,col,rot=0) {
   c.save();c.translate(x,y);c.rotate(rot);c.scale(r,r);
   path('M0 -1Q.055 -.08 .72 0Q.055 .08 0 1Q-.055 .08 -.72 0Q-.055 -.08 0 -1',col);
   c.restore()
 }

 const R=70,cy=115;
 const arch='M430 247V115A70 70 0 0 1 570 115V247Z';
 function panel(k){
   const anchor=570,angle=k*1.07,min=430,max=570;
   function pt(x,y){

     const rel=x-anchor,depth=Math.abs(rel)*Math.sin(angle),d=490/(490+depth);
     return [500+(anchor-500+rel*Math.cos(angle))*d,147+(y-147)*d]
   }
   function shape(vertices,f,s,w=1,closed=true){
     const points=vertices.map(v=>pt(...v));
     const d='M'+points.map(v=>v.join(' ')).join('L')+(closed?'Z':'');
     path(d,f,s,w)
   }
   function top(x,p){
     return cy-Math.sqrt(Math.max(0,(R-p)**2-(x-500)**2));
   }
   function cut(p,base,f,s,w){
     const a=min+p,b=max-p,vs=[[a,base]];
     for(let j=0;j<=50;j++){const x=a+(b-a)*j/50;vs.push([x,top(x,p)])}
     vs.push([b,base]);shape(vs,f,s,w)
   }
   const left=pt(min,155)[0],right=pt(max,155)[0];
   const surface=gradient(left,0,right,0,[dark,wood,dark,wood,dark]);
   cut(0,247,surface,shade,2);

   cut(5,242,null,mid,2);cut(10,237,null,lo,1.5);
     const l=min+18,r=max-18;
     shape([[l,198],[r,198],[r,228],[l,228]],dark,mid,1.5);
     shape([[l+6,204],[r-6,204],[r-6,222],[l+6,222]],wood,lo,1.5);
     const [x,y]=pt(500,139),ratio=(right-left)/140;
     c.save();c.translate(x,y);c.scale(ratio,1-.08*k);
     ring(0,0,42,null,lo,2);ring(0,0,37,dark,mid,1.4);
     for(let j=0;j<12;j++){
       const a=j*tau/12;ring(39*Math.sin(a),39*Math.cos(a),1.7,hi);
     }
     glow(0,0,39,fire,.25+.6*k);
     path('M-6 2A13 13 0 1 1 6 2L12 25H-12Z',gradient(0,-24,0,25,[hi,mid,lo,hi]),hi,1.6);
     c.restore();

   const latch=pt(min+12,172);
   ring(...latch,5,shade,mid,1);ring(latch[0]-1,latch[1]-1,3.4,hi);
   shape([[min,top(min,0)],[min,247]],null,mid,2+k*2,false)
 }
 let seed=872;
 const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const dust=Array.from({length:142},(_,i)=>({start:.86+rand()*2.55,life:1.24+rand()*1.12,rot:rand()*tau,side:(i+Math.floor(i/8))%2?1:-1,
   span:75+rand()*320,dy:rand()*142,phase:rand()*6,sz:i%8===0?10+rand()*13:1+rand()*3.6,shape:i%8===0}));
 function particles(t,k){
   c.save();c.globalCompositeOperation='lighter';
   for(const d of dust){
     const age=(t-d.start)/d.life;
     if(age<=0||age>=1)continue;
     const ease=1-(1-age)**1.45,arc=Math.sin(ease*PI);
     const x=479+ease*d.span*d.side;
     const y=166+(d.dy-70)*ease-53*arc+14*Math.sin(d.phase+age*6)*age;
     const pulse=.74+.26*Math.sin(d.phase+age*15),alpha=Math.sin(age*PI)**.8*pulse;
     c.globalAlpha=alpha;
     const r=d.sz*(.65+.44*age)*pulse;
     glow(x,y,r*(d.shape?2:3),fire,.68);
     if(d.shape)star(x,y,r,hi,d.rot+age*1.9);else ring(x,y,r*.55,hi);
   }
   c.globalAlpha=1;
   if(k>0){
     const x=475;
     glow(x,222,165,fire,.35*k,65);
     glow(x,247,162,hi,.65*k,5);
     const a=smooth((t-.7)/1.25)*(1-smooth((t-3.9)/1.13));
     glow(x,244,55,hi,a*.58);
     star(x,244,26*a,hi)
   }
   // A restrained glint tracks the raised lettering once after the opening.
   const f=clamp((t-1.25)/2.4),x=68+864*f;
   c.globalAlpha=.55*Math.sin(f*PI);
   glow(x,382,89,hi,.78,68);
   for(const xx of [78,427,899]){
     const a=smooth(f*10)*smooth((1-f)*10)*Math.exp(-Math.pow((x-xx)/55,2));
     c.globalAlpha=a;
     const y=361;
     glow(xx,y,40,mid,.9);star(xx,y,33,hi,.16)
   }
   c.restore()
 }
 return function render(t){
   const k=opening(t);
   c.setTransform(scale,0,0,scale,0,0);c.clearRect(0,0,1000,560);
   c.drawImage(plate,0,0,1000,560);
   c.save();c.clip(new Path2D(arch));

   const sky=gradient(500,40,500,247,['#be5113','#ffb137','#ffec92','#fffde4']);
   c.fillStyle=sky;c.fillRect(407,30,186,219);
   c.save();c.globalAlpha=.26;
   for(let i=0;i<13;i++){
     const x=420+i*14;path('M490 239L'+x+' 28h6Z',hi)
   }
   c.restore();
   panel(k);
   c.restore();
   if(k>0){
     const a=465;
     c.save();c.globalAlpha=k*.76;
     const fade=gradient(a,244,a,287,[hi,fire+'81',fire+'00']);
     path('M'+(a-38)+' 245H'+(a+39)+'L'+(a+138)+' 288H'+(a-138)+'Z',fade);c.restore();
     glow(a,149,171,fire,k*.105)
   }
   particles(t,k)
 }
}
