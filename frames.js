/* Lendas Engine Tools. Pure functions shared by browser and Node tests. */
"use strict";
const Frames = (() => {
  function split(line, sep) {
    const fields = [];
    let quoted = false, field = "";
    for (let i=0; i<line.length; i++) {
      const c = line[i];
      if (c === '"') {
        if (quoted && line[i+1] === '"') { field += c; i++; }
        else quoted = !quoted;
      } else if (c === sep && !quoted) { fields.push(field.trim()); field = ""; }
      else field += c;
    }
    if (quoted) throw Error("Aspas abertas. Use uma linha por quadro.");
    return fields.concat(field.trim());
  }

  function parse(text, column="FrameTime") {
    const lines = text.trim().split(/\r?\n/);
    const sep = [",",";","\t"].sort((a,b)=>split(lines[0],b).length-split(lines[0],a).length)[0];
    const header = split(lines[0],sep).map(s=>s.toLowerCase());
    const key = column.trim().toLowerCase();
    const index = header.indexOf(key);
    if (!key || index<0 || index !== header.lastIndexOf(key))
      throw Error("Confira o nome da coluna de tempo em ms. Ela precisa aparecer uma vez.");
    // UE may append counters during a capture and repeat the expanded header at the end.
    const dynamic=/^\[HasHeaderRowAtEnd\][,;\t]1(?:[,;\t]|$)/i.test(lines[lines.length-1]);
    let width=header.length;
    if (dynamic) {
      lines.pop();
      const endHeader=split(lines.pop()||"",sep).map(s=>s.toLowerCase());
      if (!header.every((name,i)=>name===endHeader[i]))
        throw Error("Cabeçalho final incompatível. Verifique a ordem das colunas.");
      width=endHeader.length;
    }
    const columns = ["gpu","gamethread","renderthread"].map(k=>
      header.includes(k) ? header.indexOf(k) : header.indexOf(k+"time"));
    const values = [], components = columns.map(()=>[]);
    const number = s => {
      const value = sep === "," ? s : s?.replace(",",".");
      return /^[+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value) ? Number(value) : NaN;
    };
    for (let i=1; i<lines.length; i++) {
      if (!lines[i].trim()) continue;
      const row = split(lines[i], sep);
      if (row[0].toLowerCase()==="[metadata]") break;
      if (row.length===header.length && row.every((v,j)=>v.toLowerCase()===header[j])) continue;
      const ms = number(row[index]);
      if (row.length<header.length || row.length>width || !Number.isFinite(ms) || ms<=0 || ms>3600000 || ms<.00001)
        throw Error("Linha "+(i+1)+" inválida. Confira o separador e o tempo em ms.");
      values.push(ms);
      columns.forEach((j,k)=>components[k].push(number(row[j])));
    }
    if (!values.length) throw Error("CSV sem quadros.");
    return {values,components};
  }

  const mean = a => a.reduce((s,v)=>s+v,0)/a.length;
  function analyze(data,target,skip) {
    if (!Number.isInteger(target) || target<1 || target>1000) throw Error("Meta inválida.");
    if (!Number.isInteger(skip) || skip<0 || skip>=data.values.length)
      throw Error("Reduza a quantidade de quadros ignorados.");
    const a=data.values.slice(skip), sorted=[...a].sort((x,y)=>x-y);
    const n=a.length, budget=1000/target, worst=sorted[n-1];
    let streak=0, run=0, late=0;
    for (const ms of a) {
      if (ms>budget) {late++; run++; streak=Math.max(streak,run);}
      else run=0;
    }
    const timings=data.components.map(series=>{
      const subset=series.slice(skip);
      if (!subset.every(v=>Number.isFinite(v) && v>=0)) return null;
      const misses=subset.filter((_,i)=>a[i]>budget);
      return mean(misses.length ? misses : subset);
    });
    const stats={frames:n, fps:1000/mean(a), low:1000/mean(sorted.slice(-Math.ceil(n/100))),
      p99:sorted[Math.ceil(.99*n)-1], late:100*late/n, streak, worst,
      frame:skip+a.indexOf(worst)+1, timings, episodes:episodes(data.values,target,skip)};
    return {stats, a};
  }

  // Rank contiguous late frames by total time above budget. Keep the export bounded.
  function episodes(values,target,skip=0) {
    const budget=1000/target, top=[];
    let elapsed=0, active=null, count=0, excess=0;
    function finish(){
      if(!active) return;
      count++;
      if(top.length<5 || active.excessMs>top[4].excessMs){
        top.push(active);
        top.sort((a,b)=>b.excessMs-a.excessMs);
        if(top.length>5) top.pop();
      }
      active=null;
    }
    for(let i=0;i<values.length;i++){
      const ms=values[i];
      if(i>=skip && ms>budget){
        if(!active) active={startMs:elapsed,first:i+1,peak:i+1,peakMs:ms,excessMs:0};
        active.last=i+1;
        if(ms>active.peakMs){active.peak=i+1;active.peakMs=ms;}
        active.excessMs+=ms-budget;
        excess+=ms-budget;
      } else finish();
      elapsed+=ms;
    }
    finish();
    return {count,excessMs:excess,top};
  }

  function advice(s, target) {
    if (!s.late) return "A captura atingiu a meta em todos os quadros. Repita em uma cena mais pesada antes de aumentar a qualidade.";
    const [gpu,game,render] = s.timings;
    if (s.timings.includes(null)) return "Sem tempos completos de GPU, GameThread e RenderThread. Use stat unit na Unreal para investigar os picos.";
    const budget=1000/target;
    if (gpu>budget && gpu>Math.max(game,render)*1.1)
      return "Possível limite de GPU. Teste a escala de resolução antes de reduzir sombras. Confira a nitidez em movimento.";
    if (game>budget && game>Math.max(gpu,render)*1.1)
      return "GameThread acima da meta. Investigue ticks e IA no Unreal Insights antes de reduzir a qualidade gráfica.";
    if (render>budget && render>Math.max(gpu,game)*1.1)
      return "RenderThread acima da meta. Compare chamadas de desenho e instâncias com stat scenerendering.";
    return "Sem um componente dominante. Confira sincronização, streaming e compilação de shaders no Unreal Insights.";
  }

  function plan(kind,current,trial) {
    const res=kind==="resolution";
    const valid=v=>Number.isInteger(v) && (res ? v>=10 && v<=100 : v>=0 && v<=4);
    if (!["resolution","shadows"].includes(kind) || !valid(current) || !valid(trial) || current===trial)
      throw Error(res ? "Use dois valores diferentes de 10 a 100." : "Use dois níveis diferentes de 0 a 4.");
    const cmd=res?"r.ScreenPercentage":"sg.ShadowQuality";
    return [cmd+" "+trial,cmd+" "+current];
  }

  function demo(second) {
    const values=[], components=[[],[],[]];
    for(let i=0;i<720;i++){
      const wave=Math.sin(i/26)+.7*Math.cos(i/8)+.45*Math.sin(i*4.81);
      const spike= [68,142,217,349,422,510,651].reduce((v,k)=>v+Math.exp(-Math.abs(i-k)/2.1),0);
      const ms=(second?12.8:16.4)+wave*(second?.74:1.27)+spike*(second?8:20);
      values.push(ms);
      components[0].push(ms*.96);
      components[1].push(6.2+wave);
      components[2].push(8.1+wave);
    }
    return {values,components};
  }
  function verdict(a,b) {
    if (!b) return "Abra uma segunda captura do mesmo percurso para avaliar a alteração.";
    if (Math.min(a.frames,b.frames)<100) return "Amostra curta demais para recomendar uma mudança. Capture pelo menos 100 quadros por volta.";
    if (b.fps>a.fps && (b.low<a.low*.98 || b.p99>a.p99*1.02))
      return "A média subiu, mas os quadros lentos pioraram. Repita o teste antes de manter o ajuste.";
    if (b.fps>=a.fps && b.low>=a.low && b.p99<=a.p99 && b.late<=a.late && b.low>a.low*1.02)
      return "Os quadros lentos melhoraram sem queda da média. Confirme em outra volta e verifique a qualidade visual.";
    if (b.fps<a.fps*.98 && b.low<a.low*.98)
      return "A média e o 1% low caíram. Restaure o valor original e repita a volta.";
    return "Resultado inconclusivo. Repita o teste sem alterar outros parâmetros.";
  }
  return {parse,analyze,episodes,advice,plan,demo,verdict};
})();
if (typeof module !== "undefined") module.exports=Frames;
