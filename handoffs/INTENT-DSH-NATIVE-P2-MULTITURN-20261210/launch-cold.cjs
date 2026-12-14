// Reuse the proved Windows desktop CLI startup on a NEW scratch profile.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),net=require('node:net');
const {spawn,spawnSync}=require('node:child_process'),{setTimeout:delay}=require('node:timers/promises');
const {pathToFileURL}=require('node:url');
const desktop='D:/SoftWare/DSH/install/DeepSeek Harness.exe',cli='D:/SoftWare/DSH/install/resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js';
const profile='intent-role-function-fixture';
(async()=>{
 const root=path.resolve(process.argv[2]);assert.match(path.basename(root),/^intent-fixture-[a-f0-9]+$/);
 assert.equal(path.dirname(root),path.resolve(__dirname,'runs'));
 assert.equal(fs.existsSync(path.join(root,'packet.json')),true);
 const user=path.join(root,'home'),home=path.join(root,'dsh-home');
 for(const d of [user,home,path.join(root,'tmp'),path.join(user,'AppData','Local'),path.join(user,'AppData','Roaming'),path.join(root,'gh'),path.join(root,'lark')])fs.mkdirSync(d,{recursive:true});
 const env=Object.fromEntries(Object.entries(process.env).filter(([k])=>/^(SystemRoot|SystemDrive|WINDIR|COMSPEC)$/i.test(k)));
 const win=env.SystemRoot??env.SYSTEMROOT??'C:/Windows';
 Object.assign(env,{PATH:[path.dirname(process.execPath),path.join(win,'System32'),win].join(';'),PATHEXT:'.COM;.EXE;.BAT;.CMD',HOME:user,USERPROFILE:user,LOCALAPPDATA:path.join(user,'AppData','Local'),APPDATA:path.join(user,'AppData','Roaming'),TEMP:path.join(root,'tmp'),TMP:path.join(root,'tmp'),DSH_HOME:home,GH_CONFIG_DIR:path.join(root,'gh'),LARKSUITE_CLI_CONFIG_DIR:path.join(root,'lark'),GIT_CONFIG_NOSYSTEM:'1',GIT_TERMINAL_PROMPT:'0',ELECTRON_RUN_AS_NODE:'1',DSH_SUPERAGENT_FIXTURE_KEY:'synthetic-local-only-fixture-key',INTENT_DSH_PACKET:path.join(root,'packet.json'),INTENT_DSH_RESULT:path.join(root,'cold-result.json')});
 assert.ok(fs.existsSync(path.join(root,'host.json')));assert.equal(JSON.parse(fs.readFileSync(path.join(root,'host.json'),'utf8')).ownedHostClosed,true);assert.equal(JSON.parse(fs.readFileSync(path.join(root,'result.json'),'utf8')).responseSent,false);
 const dir=path.join(home,'profiles',profile),pkg=JSON.parse(fs.readFileSync(path.join(dir,'package.json'),'utf8'));
 assert.deepEqual(pkg.dependencies,{});
 assert.deepEqual(pkg.dsh.profile.bundles,['@deepseek-ai/dsh-base','@deepseek-ai/dsh-web-app']);
 const patch=fs.readFileSync(path.join(__dirname,'../INTENT-DSH-NATIVE-FUNCTION-SMOKE-20261210/role-function-zero-tool.patch.yml'),'utf8')+'\n- insert:\n    - id: intent-native-functional-smoke\n      name: '+pathToFileURL(path.join(__dirname,'cold-probe.mjs')).href+'\n';
 fs.writeFileSync(path.join(dir,'cordis.patch.yml'),patch);
 const port=await new Promise((resolve,reject)=>{const s=net.createServer();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p))})});
 const child=spawn(desktop,['--expose-internals',cli,profile,'--host','127.0.0.1','--port',String(port),'--no-open'],{env,cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
 let closed=false,exit=null,diag=[];let output="";
 child.on('close',code=>{closed=true;exit=code});
 child.on('error',e=>{diag.push(e.name)});
 for(const s of [child.stdout,child.stderr])s.on('data',d=>{output+=d.toString();output=output.slice(-50000);for(const l of d.toString().split(/\r?\n/))if(/error|warn|failed/i.test(l)&&!/secret|password|token|credential|authorization|api[_-]?key/i.test(l))diag.push(l.slice(0,200));diag=diag.slice(-12)});
 let result;
 try{
  const until=Date.now()+25000;
  while(Date.now()<until&&!closed&&!fs.existsSync(env.INTENT_DSH_RESULT))await delay(150);
  assert.ok(fs.existsSync(env.INTENT_DSH_RESULT),'no fixture result');
  result=JSON.parse(fs.readFileSync(env.INTENT_DSH_RESULT,'utf8'));
  assert.equal(result.ok,true,'fixture result rejected');
 }finally{
  if(!closed)child.kill();
  const until=Date.now()+5000;while(!closed&&Date.now()<until)await delay(100);
  fs.writeFileSync(path.join(root,'cold-host.log'),output,{flag:'wx'});fs.writeFileSync(path.join(root,'cold-host.json'),JSON.stringify({freshProfile:false,scope:'native role functional smoke only',ownedHostClosed:closed,exit,diagnostics:diag,actualWorker:false,strongIsolation:false}),{flag:'wx'});
  assert.equal(closed,true,'owned host not closed');
 }
 console.log(JSON.stringify({ok:result.ok,ownedHostClosed:closed,requests:result.requests,headers:result.headers,toolAttempts:result.toolAttempts}));
})().catch(e=>{console.error(e.name+': '+e.message);process.exitCode=1});
