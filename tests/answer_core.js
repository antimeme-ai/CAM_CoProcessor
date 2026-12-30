const assert = require("node:assert/strict"), fs = require("node:fs");
const zip = require("node:zlib");
function rejected(f) { assert.throws(f, /Invalid|truncated|identity/i); }
function equal(a, b) { assert.deepEqual(Array.from(a), Array.from(b)); }
async function checkLocalQuestions() {
  const zipData = new Uint8Array(fs.readFileSync(0));
  const commandData = fs.readFileSync("docs/results/answer/commands.bin");
  const plain = await unpackResource(zipData, process.argv[3], 22571076);
  await assert.rejects(() => unpackResource(zipData, "0".repeat(64), plain.length));
  await assert.rejects(() => unpackResource(zipData, process.argv[3], 3000));
  await assert.rejects(() => unpackResource(zipData.slice(0,-2), process.argv[3], plain.length));
  const broken = plain.slice();
  broken[4731548] ^= 1;
  await assert.rejects(() => unpackResource(zip.deflateSync(broken), process.argv[3], plain.length));
  for (const pos of [0, 9, 21, 22, 43, 61, 249, 1395, 1400, 1406, 1433, plain.length-362600]) {
    const copy = plain.slice();
    copy[pos] = 254;
    rejected(() => readBook(copy, commandData));
  }
  rejected(() => readBook(plain.slice(0,-1),commandData));
  rejected(() => readBook(plain,commandData.subarray(0,2000)));
  const book=readBook(plain,commandData), job=(id)=>book.jobs.get(id);
  assert.equal(book.jobs.size,1960);
  assert.equal(book.first.length,576);
  let rows=0,ties=0;
  for (const b of book.jobs.values()) {
    for(const k of book.methods) {
      const expected=b.issued.get(k), projected=project(book,expected.counts);
      equal(expected.scores,projected.scores);
      assert.equal(expected.code,projected.code);
      if(projected.scores.filter(v=>v===Math.max(...projected.scores)).length>1) ties++;
      rows++;
    }
  }
  const witness = job(10320).issued.get(411);
  equal([witness.code,witness.scores[5],witness.scores[2]],[6,6950,6946]);
  const tied = job(10945).issued.get(11);
  equal([tied.code,tied.scores[2],tied.scores[3]],[2,1498,1498]);
  equal(job(12052).paid[1],[1190,1190,4086,4086]);
  equal(job(12052).paid[2],[1560,1560,3890,3890]);
  const stream=fs.readFileSync(process.argv[2]+"/cases.bin");
  let offset=0, cases=0, swept=0, other=0;
  const bytes=n=>stream.subarray(offset,offset+=n);
  const wasm=process.env.CAM_WASM_MARKS && fs.readFileSync(process.env.CAM_WASM_MARKS);
  for (const k of book.methods) {
    const all=fs.readFileSync(process.argv[2]+"/"+k+".bin");
    const result=all.subarray(-210*1960);
    if(wasm) assert.ok(sameBytes(await execute(all.subarray(0,-result.length),wasm),result));
    let j=0;
    for(const b of book.jobs.values()) {
      const q=book.models.get(k)[b.matrix];
      const problem={...q,caps:b.caps,needs:b.needs};
      const winners=new Map();
      for(const [m,prior] of masks.entries()){
        const winner=verifyWinner(problem,prior,result.subarray(j,j+10));
        winners.set(prior,winner);
        assert.equal(winner.count,b.issued.get(k).counts[m]);
        j+=10;
      }
      checkOptima(problem,winners);
    }
  }
  while (offset<stream.length) {
    const head=bytes(11), b=job(head.readUInt32LE(0)), k=head.readUInt16LE(4);
    const [h,i,j,f,v]=head.subarray(6);
    const original=preview(book,b,k), changed=vary(original,h,i,j,f,v);
    const input=menuRequest(original,changed), reference=bytes(833332);
    assert.ok(sameBytes(input,reference));
    const reply=bytes(420);
    if(wasm) assert.ok(sameBytes(await execute(input,wasm),reply));
    assert.ok(sameBytes(physicalRequest(3929,b),bytes(463)));
    const [first,second]=checkedPlans(book,[original,changed],reply,b.issued.get(k));
    assert.equal(first.code,b.issued.get(k).code);
    const changedMasks=masks.filter((m,l)=>first.counts[l]!==second.counts[l]);
    if (b.id===12052 && k===411 && v===3) {
      const bad=Uint8Array.from(reply);
      bad.fill(0,280,290);
      rejected(()=>checkedPlans(book,[original,changed],bad,b.issued.get(k)));
      bad.copyWithin(210,0,210);
      rejected(()=>checkedPlans(book,[original,changed],bad,b.issued.get(k)));
      // On singleton 1 both 67 and 99 achieve one declaration. 67 comes first.
      const tied=Uint8Array.from(reply);
      assert.equal(tied[212],67);
      tied[212]=99;
      assert.equal(verifyWinner(changed,1,tied.subarray(210,220)).count,1);
      rejected(()=>checkedPlans(book,[original,changed],tied,b.issued.get(k)));
    }
    if (b.id===12052 && k===411) {
      equal(changedMasks,v===2?[]:[17,255]);
      equal([first.code,second.code],[1,v===2?1:2]);
      if(v!==2) for(const m of changedMasks) equal(second.winners.get(m).row,[1,35,82,0,0,0,82,0,0,0]);
      swept++;
    }
    if(b.id===249795 || b.id===10945){
      equal(changedMasks,b.id===249795?[4,68,196]:[16]);
      equal([first.code,second.code],[b.id===249795?4:0,2]);
      other++;
    }
    if(!cases){
      for (const n of [0,1,2,70,211,282,283,289,419]) {
        const bad=Uint8Array.from(reply);
        bad[n]=n===283?1:255;
        rejected(()=>checkedPlans(book,[original,changed],bad,b.issued.get(k)));
      }
      rejected(()=>checkedPlans(book,[original,changed],reply.subarray(0,400),b.issued.get(k)));
      rejected(()=>checkedPlans(book,[original,changed],reply,b.issued.get(11)));
      rejected(()=>vary(original,0,i,j,f,v));
      rejected(()=>vary(original,h,113,j,f,v));
      rejected(()=>vary(original,h,i,0,f,v));
      rejected(()=>vary(original,h,i,j,4,v));
      rejected(()=>vary(original,h,i,j,f,17));
      rejected(()=>physicalRequest(4113,b));
      rejected(()=>physicalRequest(7001,b));
    }
    cases++;
  }
  equal([12051,12052,12053,12054].map(id=>job(id).issued.get(411).code),[2,1,6,2]);
  const b=job(12052), cal=preview(book,b,11), wide=preview(book,b,411), nn=preview(book,b,111);
  assert.equal(named(cal,6,3,9,1).status,1);
  equal(named(cal,6,3,9,1).blocked,[2]);
  equal(named(cal,6,3,8,1).first.map(s=>s.reading),[7,5]);
  assert.equal(named(cal,6,1,8,1).status,0);
  const finish=preview(book,job(10064),11);
  assert.equal(named(finish,16,5,35,1).status,2);
  assert.notEqual(named(finish,17,5,35,1).status,2);
  equal(named(cal,17,1,35,83).blocked,[5]);
  assert.equal(named(cal,17,1,35,83).status,3);
  const impossible=vary(cal,5,35,83,2,2);
  assert.equal(named(impossible,17,1,35,83).status,4);
  const result=named(cal,17,5,35,82);
  equal([result.status,result.group,result.final,result.declared],[4,17,16,true]);
  const mistaken=named(wide,17,5,35,82);
  equal([mistaken.group,mistaken.final,mistaken.declared],[17,17,false]);
  const zero=named(vary(wide,5,35,82,3,0),17,5,35,82);
  equal([zero.status,zero.final,zero.declared],[4,16,true]);
  assert.equal(named(cal,17,5,0,0).status,5);
  assert.equal(named(cal,17,5,35,0).status,6);
  assert.equal(named(cal,17,5,35,113).status,4);
  assert.equal(named(cal,17,5,115,35).group,17);
  const inspect=(q,h,i,j)=>examine(b,q,cal,h,i,j);
  const actual=inspect(cal,5,35,82);
  equal([actual.after.low,actual.after.level,actual.after.reply],[0,2,3]);
  equal([actual.sameT,actual.coherent,actual.minimum,actual.endpoint],[true,true,true,true]);
  equal(actual.u,[3,2,2,3]);
  assert.equal(inspect(wide,5,35,82).endpoint,false);
  assert.equal(inspect(impossible,5,35,83).markers[1],false);
  assert.equal(inspect(nn,5,35,33).minimum,false);
  assert.equal(inspect(nn,7,14,1).coherent,false);
  const tooDeep=job(10095), model=preview(book,tooDeep,111), exact=preview(book,tooDeep,11);
  const jumped=examine(tooDeep,model,exact,1,24,33);
  equal([jumped.sameT,jumped.coherent,jumped.minimum,jumped.endpoint,jumped.withinLast],[true,true,true,true,false]);
  assert.equal(examine(tooDeep,model,exact,2,13,1).withinFirst,false);
  assert.equal(examine(tooDeep,exact,exact,1,24,33).withinLast,true);
  assert.equal(actual.withinLast,true);
  const probe=named(preview(book,job(10480),411),17,1,35,113);
  assert.equal(probe.status,4);
  equal(probe.second.map(v=>v.reading),[0,3]);
  assert.equal(probe.two.cap,null);
  assert.equal(probe.two.floor,null);
  const je=job(249795);
  const moved=examine(je,preview(book,je,111),preview(book,je,11),3,50,69);
  equal([moved.sameT,moved.coherent,moved.markers[0]],[true,true,false]);
  assert.ok(sameBytes(plain,zip.inflateSync(zipData)));
  console.log(rows,ties,cases,swept,other);
}
checkLocalQuestions().catch(e=>{ console.error(e);process.exitCode=1; });
