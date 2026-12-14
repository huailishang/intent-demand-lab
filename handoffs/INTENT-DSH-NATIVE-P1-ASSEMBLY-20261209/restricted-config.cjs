// Static native CLI configuration dump only. No host start, no prompt or model call.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const desktop='D:/SoftWare/DSH/install/DeepSeek Harness.exe';
const asar='D:/SoftWare/DSH/install/resources/app.asar';
const cli=asar+'/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js';
const profile='intent-role-config-preflight';
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const root=path.join(__dirname,'runs','config-'+crypto.randomUUID());
fs.mkdirSync(root,{recursive:true});
const user=path.join(root,'home'),home=path.join(root,'dsh-home');
for(const d of [user,home,path.join(root,'tmp'),path.join(user,'AppData','Local'),path.join(user,'AppData','Roaming'),path.join(root,'gh'),path.join(root,'lark')])fs.mkdirSync(d,{recursive:true});
const env=Object.fromEntries(Object.entries(process.env).filter(([k])=>/^(SystemRoot|SystemDrive|WINDIR|COMSPEC)$/i.test(k)));
const win=env.SystemRoot??env.SYSTEMROOT??'C:/Windows';
Object.assign(env,{PATH:[path.dirname(process.execPath),path.join(win,'System32'),win].join(';'),PATHEXT:'.COM;.EXE;.BAT;.CMD',HOME:user,USERPROFILE:user,LOCALAPPDATA:path.join(user,'AppData','Local'),APPDATA:path.join(user,'AppData','Roaming'),TEMP:path.join(root,'tmp'),TMP:path.join(root,'tmp'),DSH_HOME:home,GH_CONFIG_DIR:path.join(root,'gh'),LARKSUITE_CLI_CONFIG_DIR:path.join(root,'lark'),GIT_CONFIG_NOSYSTEM:'1',GIT_TERMINAL_PROMPT:'0',ELECTRON_RUN_AS_NODE:'1',DSH_SUPERAGENT_FIXTURE_KEY:'synthetic-local-only-fixture-key'});
const result={scope:'native CLI dump-config only',root,profile,envNames:Object.keys(env).sort(),actualSession:0,modelCalls:0,hostStarted:false,osIsolationProven:false};
try {
 result.asarSha256=sha(asar);assert.equal(result.asarSha256,'5ec8acd9e72b93b6680c953c1be44a729fd3a5170e472e8025690a1713d20f69');
 const dump=args=>spawnSync(desktop,['--expose-internals',cli,profile,...args,'--dump-config'],{env,cwd:root,encoding:'utf8',timeout:20000,windowsHide:true,maxBuffer:4*1024*1024});
 const init=dump(['--from-default-profile','web']);result.initExit=init.status;assert.equal(init.status,0,'initial config dump failed');
 const dir=path.join(home,'profiles',profile),pkg=JSON.parse(fs.readFileSync(path.join(dir,'package.json'),'utf8'));
 result.dependencies=pkg.dependencies;result.bundles=pkg.dsh.profile.bundles;assert.deepEqual(pkg.dependencies,{});assert.deepEqual(result.bundles,['@deepseek-ai/dsh-base','@deepseek-ai/dsh-web-app']);
 fs.copyFileSync(path.join(__dirname,'restricted-role.patch.yml'),path.join(dir,'cordis.patch.yml'));
 const second=dump([]);result.dumpExit=second.status;assert.equal(second.status,0,'patched config dump failed');
 const raw=second.stdout;fs.writeFileSync(path.join(root,'synthetic-effective-config.txt'),raw,{flag:'wx'});result.dumpLength=raw.length;result.dumpSha256=crypto.createHash('sha256').update(raw).digest('hex');
 result.presetMentioned=raw.includes('intent-semantic-pilot');result.personaMentioned=raw.includes('你只负责从合成家庭文印对话');result.fixtureProviderMentioned=raw.includes('lab-fixture');
 result.loopbackMentioned=raw.includes('127.0.0.1:3099/v1');result.actualToolsVerified=false;
 // Do not print configuration bodies. Dump is a static artifact, not actual role resolution.
 assert.ok(result.presetMentioned&&result.fixtureProviderMentioned&&result.loopbackMentioned,'preset/provider absent from effective dump');
 result.ok=true;
}catch(e){result.ok=false;result.error=e.message;process.exitCode=1}
finally{fs.writeFileSync(path.join(root,'result.json'),JSON.stringify(result,null,2),{flag:'wx'});console.log(JSON.stringify(result))}
