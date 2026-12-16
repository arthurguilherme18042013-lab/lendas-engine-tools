"use strict";
const $=id=>document.getElementById(id);
const fmt=(x,d=1)=>x.toLocaleString("pt-BR",{minimumFractionDigits:d,maximumFractionDigits:d});
let sources=[], runs=[], sample=true, slot=0, focusFrame=0, payload;
const labels=["FPS médio","1% low · FPS","P99 · ms","Acima da meta · %"];
const keys=["fps","low","p99","late"];

function example(){
  sample=true;
  sources=[{data:Frames.demo(false)},{data:Frames.demo(true)}];
  $("skip").value=0;
  $("col").value="FrameTime";
  render();
}
$("demo").onclick=example;
function openFile(i){
  slot=i;
  $("file").value="";
  $("file").click();
}
$("a").onclick=()=>openFile(0);
$("b").onclick=()=>openFile(1);
$("file").onchange=async()=>{
  const f=$("file").files[0];
  if (!f) return;
  const i=slot;
  try {
    if(f.size>16*1024*1024) throw Error("Arquivo acima de 16 MiB.");
    const raw=await f.text();
    const newData=Frames.parse(raw,$("col").value);
    if(i===1 && sample) throw Error("Abra um CSV base antes de comparar.");
    sample=false;
    if (!i) sources=[];
    sources[i]={raw,data:newData,name:f.name,column:$("col").value};
    render();
  } catch(err) {
    $("status").textContent=err.message+" A visualização anterior foi mantida.";
  }
};
function download(file,content){
  const url=URL.createObjectURL(new Blob([content],{type:"text/plain;charset=utf-8"}));
  const a=document.createElement("a");
  a.href=url; a.download=file; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$("export").onclick=()=>download("lendas.json",JSON.stringify(payload,null,2));
function render(){
  try {
    const target=+$("target").value, skip=$("skip").valueAsNumber;
    if(!sample && sources.some(s=>s.column!==$("col").value))
      throw Error("Confira a coluna em ambas as capturas.");
    runs=sources.map(s=>Frames.analyze(s.data,target,skip));
    const [a,b]=runs.map(r=>r.stats);
    const s=b||a;
    const verdict=Frames.verdict(a,b);
    $("verdict").textContent=(sample?"Exemplo fictício · ":"")+verdict;
    payload={version:"1.1.0",synthetic:sample,target,skip,baseline:a,candidate:b,
      componentOrder:["GPU","GameThread","RenderThread"],advice:Frames.advice(s,target),verdict};
    $("results").hidden=false;
    $("export").disabled=false;
    $("b").disabled=sample;
    $("legendB").hidden=!b;
    $("budget").textContent="┄ Meta "+fmt(1000/target,2)+" ms";
    $("status").textContent=(sample?"DEMONSTRAÇÃO  /  Duas capturas fictícias":sources.map(f=>f.name).join("  →  "))+
      (b?"  ·  Indicadores da comparação":"  ·  Indicadores da base")+
      (Math.min(a.frames,s.frames)<100?"  ·  Amostra curta, capture mais quadros.":"");
    $("metrics").innerHTML=keys.map((key,i)=>{
      const delta=s[key]-a[key];
      const cls=Math.abs(delta)<.05?"":(i<2?delta>0:delta<0)?"good":"bad";
      const note=b?(delta>0?"+":"")+fmt(delta)+(i===3?" p.p.":"")+" vs. base":"Captura base";
      return '<article><span>'+labels[i]+'</span><strong>'+fmt(s[key])+'</strong><small class="'+cls+'">'+note+'</small></article>';
    }).join("");
    const rows=[["frames","Quadros",0],["fps","FPS médio",2],["low","1% low",2],
      ["p99","P99 (ms)",2],["late","Fora da meta (%)",2],["streak","Maior sequência lenta",0],
      ["worst","Pior tempo (ms)",2],["frame","Pior quadro",0]];
    $("table").innerHTML="<tr><th>Métrica</th><th>Base</th>"+(b?"<th>Comparação</th>":"")+"</tr>"+
      rows.map(([k,label,d])=>"<tr><td>"+label+"</td><td>"+fmt(a[k],d)+"</td>"+
        (b?"<td>"+fmt(b[k],d)+"</td>":"")+"</tr>").join("");
    $("advice").textContent=payload.advice;
    $("timing").textContent=(s.late?"Médias nos quadros lentos":"Médias gerais")+" · "+
      s.timings.map((v,i)=>payload.componentOrder[i]+" "+(v===null?"—":fmt(v)+" ms")).join(" / ");
    $("track").disabled=!b;
    $("track").value=b?"1":"0";
    showEpisodes();
    focusFrame=s.frame-skip-1;
    draw();
  } catch(err){
    $("status").textContent=err.message;
    $("results").hidden=true;
    $("export").disabled=true;
  }
}
$("target").onchange=$("skip").oninput=render;
$("col").onchange=()=>{
  if(sample) return;
  try{
    sources=sources.map(s=>({...s,data:Frames.parse(s.raw,$("col").value),column:$("col").value}));
    render();
  }catch(e){
    $("status").textContent=e.message;
    $("results").hidden=true;
    $("export").disabled=true;
  }
};
function showEpisodes(){
  const {count,excessMs,top}=runs[+$("track").value].stats.episodes;
  $("totals").textContent=count ? count+(count===1?" trecho lento":" trechos lentos")+" · "+fmt(excessMs,2)+" ms de atraso total" : "Todos os quadros ficaram dentro da meta.";
  $("events").replaceChildren(...top.map(e=>{
    const btn=document.createElement("button");
    btn.innerHTML="<b>"+fmt(e.startMs/1000,3)+" s</b><span>Quadros "+e.first+"–"+e.last+"</span><span>Pico "+fmt(e.peakMs,2)+" ms</span><span>+"+fmt(e.excessMs,2)+" ms de atraso</span>";
    btn.onclick=()=>{
      focusFrame=e.peak-1-payload.skip;
      draw();
      plot.focus({preventScroll:true});
      plot.scrollIntoView({block:"center"});
    };
    btn.dataset.peak=e.peak;
    return btn;
  }));
}
$("track").onchange=()=>{
  showEpisodes();
  focusFrame=runs[+$("track").value].stats.frame-1-payload.skip;
  draw();
};
const plot=$("plot");
let span=1, scale=1, paths=[];
function draw(){
  if ($("results").hidden || !runs.length) return;
  const w=plot.clientWidth,h=plot.clientHeight,d=window.devicePixelRatio||1;
  const ctx=plot.getContext("2d");
  plot.width=w*d;plot.height=h*d;ctx.scale(d,d);
  const budget=1000/payload.target;
  const top=Math.ceil(Math.max(budget,...runs.map(r=>r.stats.worst))/5)*5;
  span=Math.max(...runs.map(r=>r.a.length));
  scale=(w-62)/Math.max(span-1,1);
  const X=i=>42+i*scale, Y=v=>h-26-v/top*(h-42);
  ctx.font="12px Segoe UI, sans-serif";
  ctx.fillStyle="#acb7c8";ctx.strokeStyle="#303641";
  for(let j=0;j<=4;j++){
    const v=top*j/4,y=Y(v);
    ctx.fillText(fmt(v,v%1?1:0),2,y+4);
    ctx.fillRect(42,y,w-62,.18);
  }
  ctx.textAlign="center";
  const ticks=Math.min(span,Math.max(2,Math.floor(w/90)));
  for(let j=0;j<ticks;j++){
    const i=Math.round((span-1)*j/Math.max(1,ticks-1));
    ctx.fillText(i+1+payload.skip,X(i),h-5);
  }
  ctx.setLineDash([6,5]);ctx.strokeStyle="#ffd080";
  ctx.beginPath();ctx.moveTo(42,Y(budget));ctx.lineTo(w-20,Y(budget));ctx.stroke();ctx.setLineDash([]);
  paths=runs.map(({a},j)=>{
    const path=new Path2D();
    // Retain min and max within each horizontal pixel bucket.
    const step=Math.max(1,Math.ceil(1/scale));
    for(let i=0;i<a.length;i+=step){
      let lo=i,hi=i;
      for(let k=i+1;k<Math.min(a.length,i+step);k++){
        if(a[k]<a[lo]) lo=k;
        if(a[k]>a[hi]) hi=k;
      }
      for(const k of [Math.min(lo,hi),Math.max(lo,hi)]) path.lineTo(X(k),Y(a[k]));
    }
    ctx.strokeStyle=j?"#baf760":"#b49bff";ctx.lineWidth=1.7;ctx.stroke(path);
    return path;
  });
  const base=ctx.getImageData(0,0,plot.width,plot.height);
  function inspect(i){
    focusFrame=Math.min(span-1,Math.max(0,i));
    for(const btn of $("events").children)
      btn.setAttribute("aria-pressed",String(+btn.dataset.peak===focusFrame+1+payload.skip));
    ctx.putImageData(base,0,0);
    ctx.fillStyle="#ffffff60";ctx.fillRect(X(focusFrame),12,1,h-37);
    $("cursor").textContent="Quadro "+(focusFrame+1+payload.skip)+"  ·  "+
      runs.map(({a},j)=>{
        const ms=a[focusFrame];
        if(ms!==undefined){
          ctx.fillStyle=j?"#baf760":"#b49bff";ctx.beginPath();ctx.arc(X(focusFrame),Y(ms),4,0,7);ctx.fill();
        }
        return (j?"Comparação ":"Base ")+(ms===undefined?"—":fmt(ms,2)+" ms");
      }).join("  ·  ");
  }
  inspect(focusFrame);
  plot.onpointermove=e=>inspect(Math.round((e.offsetX-42)/scale));
  plot.onkeydown=e=>{
    if(["ArrowLeft","ArrowRight"].includes(e.key)){e.preventDefault();inspect(focusFrame+(e.key==="ArrowRight"?1:-1));}
  };
}
window.addEventListener("resize",draw);

function updatePlan(){
  try{
    const kind=$("kind").value;
    const [test,undo]=Frames.plan(kind,$("current").valueAsNumber,$("trial").valueAsNumber);
    $("plan").textContent="1. Capture a base  ·  csvprofile frames=1800\n2. Após a captura, use  "+test+"\n3. Repita a volta  ·  csvprofile frames=1800\n4. Após a captura, restaure  "+undo;
    $("savePlan").disabled=false;
  }catch(e){$("plan").textContent=e.message;$("savePlan").disabled=true;}
}
$("kind").onchange=()=>{
  $("current").value="";
  $("trial").value=$("kind").value==="resolution"?90:2;
  updatePlan();
};
$("current").oninput=$("trial").oninput=updatePlan;
$("savePlan").onclick=()=>download("teste-unreal.txt","Lendas · Meta "+$("target").value+" FPS\nConfira o valor original antes de testar.\n"+$("plan").textContent+"\nCompare os CSVs e confira a qualidade visual.");
example();
updatePlan();
