const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const read=n=>zlib.gunzipSync(fs.readFileSync(path.join(root,'yoRadio/data/www',n+'.gz'))).toString();
test('magic eye stays hidden until firmware reports a capable display',()=>{
  assert.match(read('options.html'),/class="checkbox hidden" id="me" data-command="magiceye"/);
  const source=read('script.js');
  const start=source.indexOf('function setupElement(id,value){');
  let depth=0,end=start;
  for(let i=source.indexOf('{',start);i<source.length;i++) {
    if(source[i]==='{')depth++;
    if(source[i]==='}' && --depth===0){end=i+1;break;}
  }
  // The capability path returns before touching any unrelated player DOM.
  const hidden=new Set(['hidden']);
  const element={classList:{toggle:(name,on)=>on?hidden.add(name):hidden.delete(name)}};
  const context={getId:id=>id==='me'?element:null};
  vm.runInNewContext(source.slice(start,end),context);
  context.setupElement('mecap',1); assert(!hidden.has('hidden'));
  context.setupElement('mecap',0); assert(hidden.has('hidden'));
  context.getId=()=>null; context.setupElement('mecap',1); // player page has no setting
});
test('reference remains self-contained and free of network dependencies',()=>{
  const reference=fs.readFileSync(path.join(root,'docs/reference/6E5C_magic_eye_128x128_v7.html'),'utf8');
  assert.doesNotMatch(reference,/<script[^>]+src=|<link[^>]+href=|fetch\(|https?:\/\//i);
});
