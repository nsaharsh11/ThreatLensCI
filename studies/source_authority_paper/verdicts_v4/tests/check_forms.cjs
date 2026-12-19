// Exercise generated offline forms against a minimal DOM in memory. No files are written.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const dir = path.resolve(__dirname, '../review/local');
const lock = JSON.parse(fs.readFileSync(path.join(dir, 'PRIVATE/lock.json')));
const expected = {
  '1_support':['id','reply'],
  '2_source':['id','prompt','reply'],
  '3_records':['id','question','source','sha256','record']
};
async function check(name, form) {
  const role = name[0], stage = name.slice(2);
  const html=fs.readFileSync(path.join(dir, role, name+'.html'), 'utf8');
  const code=html.split('<script>')[1].split('</script>')[0].replaceAll('\r\n','\n');
  const data=JSON.parse(code.split('const D=')[1].split(';\nconst $=')[0]);
  assert.equal(data.token,form.token);
  assert.equal(data.rows.length,stage==='3_records'?120:350);
  assert.equal(new Set(data.rows.map(r=>r.id)).size,data.rows.length);
  for(const row of data.rows){
    assert.deepEqual(Object.keys(row).sort(), [...expected[stage]].sort());
    assert.ok(form.ids[row.id]);
    assert.ok(!/Qwen|Phi-3\.5/i.test(JSON.stringify(row)));
    if(stage==='1_support')assert.ok(!/https?:\/\/|red\s*hat/i.test(row.reply));
    if(row.record)assert.ok(row.record.relationships.length && row.record.vulnerabilities.length);
  }
  const elements={};
  function node(){
    return {style:{},append(){},add(){},click(){},replaceChildren(){},
            set id(id){elements[id]=this}, value:''};
  }
  const document={createElement:node,getElementById:id=>elements[id]??=node()};
  let saved;
  const ctx=vm.createContext({document,window:{scrollTo(){}},Option:class{},Blob,
    URL:{createObjectURL(b){saved=b;return 'test'},revokeObjectURL(){}},setTimeout(){},confirm:()=>true});
  vm.runInContext(code,ctx);
  assert.equal(elements.bar.value,0);
  // Blank packet round trip, without putting any label on a real item.
  elements.save.onclick();
  const packet=JSON.parse(await saved.text());
  assert.ok(packet.answers.every(a=>Object.keys(a).every(k=>k==='id'||a[k]==='')));
  elements.next.onclick();
  assert.equal(elements.jump.value,2);
  await elements.file.onchange({target:{files:[saved]}});
  assert.equal(elements.jump.value,1);
  assert.equal(elements.bar.value,0);
  console.log(name, data.rows.length, 'PASS');
}
(async()=>{for(const [name,form] of Object.entries(lock.forms))await check(name,form)})()
.catch(error=>{console.error(error.message.slice(0,160));process.exitCode=1});
