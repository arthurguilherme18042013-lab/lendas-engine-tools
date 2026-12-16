"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const F=require("./frames.js");
const measure=(csv,skip=0)=>F.analyze(F.parse(csv),60,skip).stats;
test("UE appends counters and adds a complete header at the end",()=>{
  const h="EVENTS,FrameTime,GPUTime,GameThreadTime,RenderThreadTime";
  const a=measure([h,",10,9,4,5",",24,22,4,6,7",h+",Count","[HasHeaderRowAtEnd],1"].join("\n"));
  assert.equal(a.frames,2);
  assert.deepEqual(a.timings,[22,4,6]);
});
test("do not silently accept shifted, unmarked or truncated rows",()=>{
  assert.throws(()=>measure("FrameTime,GPU\n12,1,3\nGPU,FrameTime,Count\n[HasHeaderRowAtEnd],1"));
  assert.throws(()=>measure("FrameTime,GPU\n12,1,3"));
  assert.throws(()=>measure("FrameTime,GPU\n12"));
});
test("a higher average can mask worse pacing",()=>{
  const a=F.analyze(F.demo(false),60,0).stats;
  assert.match(F.verdict(a,{...a,fps:a.fps+10,low:a.low/2}),/pioraram/);
  assert.match(F.verdict(a,{...a,frames:8}),/curta/);
  assert.match(F.verdict(a,F.analyze(F.demo(true),60,0).stats),/melhoraram/);
});
test("bundled reference matches CLI",()=>{
  const a=measure(fs.readFileSync("example.csv","utf8"));
  assert.equal(a.frame,3);
  assert.equal(a.streak,2);
  assert.equal(a.late,25);
  assert.equal(a.fps.toFixed(3),"54.795");
  assert.equal(a.low.toFixed(3),"23.810");
  assert.equal(a.p99,42);
  assert.deepEqual(a.timings,[15,null,null]);
});
test("BOM, metadata and repeated header",()=>{
  const a=measure("\ufeffFrameTime;ID\r\n90;1\r\nFrameTime;ID\r\n12,5;2\r\n[Metadata];ABC",1);
  assert.equal(a.frame,2);
  assert.equal(a.fps,80);
});
test("quoted events and tab delimiter",()=>{
  assert.equal(F.parse('FrameTime,Events\n12,"a,b"').values[0],12);
  assert.equal(F.parse("id\tms\n1\t11,2","ms").values[0],11.2);
});
test("missing and invalid durations",()=>{
  for(const text of ["","GPU\n1","FrameTime\nNaN","FrameTime\n-5","FrameTime\n0","FrameTime,FrameTime\n2,3"])
    assert.throws(()=>F.parse(text));
});
test("reject bad sample ranges",()=>{
  assert.throws(()=>measure("FrameTime\n5",1));
  assert.throws(()=>F.analyze(F.demo(true),0,0));
});
test("worst 1 percent and p99 differ",()=>{
  const a=measure("FrameTime\n"+"10\n".repeat(198)+"25\n75");
  assert.equal(a.p99,10);
  assert.equal(a.low,20);
});
test("advice distinguishes CPU, GPU and missing data",()=>{
  const advise=row=>F.advice(measure("FrameTime,GPU,GameThread,RenderThread\n"+row),60);
  assert.match(advise("25,22,8,5"),/limite de GPU/);
  assert.match(advise("25,8,22,5"),/GameThread acima/);
  assert.match(advise("25,8,5,22"),/RenderThread acima/);
  assert.match(advise("25,8,,5"),/Sem tempos/);
});
test("only allowed Unreal variables and levels",()=>{
  assert.deepEqual(F.plan("resolution",100,90),["r.ScreenPercentage 90","r.ScreenPercentage 100"]);
  assert.deepEqual(F.plan("shadows",3,2),["sg.ShadowQuality 2","sg.ShadowQuality 3"]);
  for(const x of [["other",1,2],["resolution",80,80],["shadows",5,0],["shadows",0,1.2]])
    assert.throws(()=>F.plan(...x));
});
test("demo paired samples",()=>{
  const a=F.analyze(F.demo(false),60,0),b=F.analyze(F.demo(true),60,0);
  assert.equal(a.a.length,720);
  assert.ok(a.stats.late>b.stats.late);
});

test("rank sustained delays above isolated spikes and flush final streak",()=>{
  const r=F.episodes([40,10,30,30],60);
  assert.equal(r.count,2);
  assert.deepEqual(r.top.map(e=>[e.first,e.last,e.peak,e.startMs]),[[3,4,3,50],[1,1,1,0]]);
  assert.ok(Math.abs(r.excessMs-50)<1e-8);
});
test("warm-up keeps original clock and peak frame",()=>{
  const r=measure("FrameTime\n50\n20\n31",1).episodes;
  assert.equal(r.top[0].startMs,50);
  assert.equal(r.top[0].peak,3);
  assert.equal(r.top[0].first,2);
});
test("exact budget breaks a streak, ties stay chronological and export is bounded",()=>{
  const r=F.episodes(Array(8).fill([11,10]).flat(),100);
  assert.equal(r.count,8);
  assert.deepEqual(r.top.map(e=>e.first),[1,3,5,7,9]);
  assert.deepEqual(F.episodes([10],100),{count:0,excessMs:0,top:[]});
});
