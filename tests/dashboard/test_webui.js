// The browser preview draws the same planner strip as DashMode.cpp. This runs
// the page's own mdrawAll() on a recording canvas and checks the geometry.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const zlib=require('node:zlib');
// The page as shipped: unpacked from the generated header.
const packed=fs.readFileSync('src/vikno_html.h','utf8').split('PROGMEM = {')[1];
const html=zlib.gunzipSync(Buffer.from(packed.match(/0x[0-9a-f]{2}/g).map(Number))).toString();
const script=/<script>([\s\S]*)<\/script>/.exec(html)[1];
const start=script.indexOf('var LANG='),end=script.indexOf('// tabs');
assert.ok(start>=0&&end>start);
const page=vm.createContext({});
vm.runInContext(script.slice(start,end),page);

function draw(plan,time){
 const rects=[],texts=[];
 const c={fillStyle:'',save(){},restore(){},beginPath(){},arc(){},fill(){},stroke(){},moveTo(){},lineTo(){},
  translate(x,y){this.x=x;this.y=y},scale(){},measureText(){return{width:1}},
  fillText(s){texts.push({s:String(s),x:this.x,y:this.y})},
  fillRect(x,y,w,h){rects.push({x,y,w,h,color:this.fillStyle})}};
 page.mdrawAll(c,{plan,time},{weather:{city:'Kyiv'}});
 return {slot:i=>rects.filter(r=>r.x===2+i&&r.w===1&&r.y>=66&&r.y<88),
  now:rects.filter(r=>r.w===2&&r.y===65),texts};
}
const strip='2'.repeat(10)+'1'.repeat(10)+'0'.repeat(150)+'2'.repeat(10);

let view=draw(strip+'w45m','2026-12-23 07:03');
assert.equal(view.slot(9)[0].color,'#384f6d');
assert.equal(view.slot(10)[0].color,'#303743','the current slot stays bright');
assert.equal(view.slot(175)[0].color,'#709eda');
assert.deepEqual([view.slot(0)[0].y,view.slot(0)[0].h],[66,22]);
assert.equal(view.now[0].x,12);
assert.ok(view.texts.some(t=>t.s==='45m'&&t.x===204));

view=draw(strip+'d3h+t','2026-12-23 21:30');
assert.equal(view.now.length,0,'tomorrow has no current time line');
assert.equal(view.slot(0)[0].color,'#709eda','tomorrow is never dimmed');
assert.deepEqual([view.slot(0)[0].y,view.slot(0)[0].h],[75,13]);
assert.deepEqual([view.slot(10)[1].y,view.slot(10)[1].h],[78,7]);
assert.ok(view.texts.some(t=>t.s==='TOMORROW'));
assert.ok(view.texts.some(t=>t.s==='3h+'&&t.x===204),'the marker is not part of the countdown');

for(const time of ['2026-12-23 00:10','2026-12-23 05:59',''])
 assert.equal(draw(strip+'-',time).slot(0)[0].color,'#709eda');
assert.equal(draw(strip+'-','2026-12-23 23:59').slot(178)[0].color,'#384f6d');
assert.equal(draw('2'.repeat(120)+'-','2026-12-23 09:00').slot(9)[0].color,'#384f6d','legacy strip');
for(const plan of ['','3'.repeat(180)+'-'])
 assert.ok(draw(plan,'2026-12-23 12:00').texts.some(t=>t.s==='Kyiv'));

{ // A new clock without a location shows where to set it up.
 const texts=[],c=new Proxy({measureText:()=>({width:1}),fillText:s=>texts.push(s)},{get:(t,k)=>t[k]||(()=>{}),set:()=>true});
 page.mdrawAll(c,{ip:'192.0.2.7'},{weather:{},clock:{lat:0,lon:0}});assert.ok(texts.includes('192.0.2.7'));
 texts.length=0;page.mdrawAll(c,{ip:'192.0.2.7'},{weather:{},clock:{lat:1,lon:2}});assert.ok(!texts.includes('192.0.2.7'));
}

{ // The preview speaks the language of the clock.
 page.LANG='uk';const {texts}=draw(strip+'d3h+t','2026-12-23 21:30');
 for(const s of ['Ср 23 гру','ЗАВТРА','3г+'])assert.ok(texts.some(t=>t.s===s),s);
 assert.deepEqual([page.mshort(0),page.mshort(309),page.mshort(4260)],['зараз','5г09х','2д23г']);
 page.LANG='en';assert.equal(page.mshort(309),'5h09m');
}

// ---- layouts for zero to three accounts ----
function accounts(set,st){
 const rects=[],texts=[],stack=[];let ox=0,oy=0;
 const c={fillStyle:'',save(){stack.push([ox,oy])},restore(){[ox,oy]=stack.pop()},beginPath(){},arc(){},fill(){},stroke(){},moveTo(){},lineTo(){},
  translate(x,y){ox+=x;oy+=y},scale(){},measureText(){return{width:1}},
  fillText(s){texts.push({s:String(s),y:oy})},fillRect(x,y,w,h){rects.push({y:y+oy,w,h,color:this.fillStyle})}};
 page.mdrawAll(c,{time:'2026-12-23 12:00',...st},{weather:{},accounts:set});
 return {rows:texts.filter(t=>t.s==='5h'||t.s==='7d').map(t=>t.y),rules:rects.filter(r=>r.w===236).map(r=>r.y),
  clock:texts.find(t=>t.s==='12:00').y,texts,rects};
}
const seen={valid:true,fresh:true,s:10,sr:60,w:20,wr:600};
view=accounts({},{});
assert.deepEqual([view.rows,view.rules,view.clock],[[],[],73],'no account: the header is centred');
view=accounts({},{codex:seen});
assert.deepEqual([view.rows,view.rules,view.clock],[[122,180],[100],3]);
view=accounts({claude:'on',codex:'on'},{codex:seen});
assert.deepEqual([view.rows,view.rules],[[106,140,175,209],[100,169]]);
assert.ok(view.texts.some(t=>t.s==='wait'),'a known account keeps its place without data');
view=accounts({},{claude:seen,codex:seen,other:seen,otherColor:'123456'});
assert.deepEqual([view.rows,view.rules],[[106,127,152,173,198,219],[100,146,192]]);
assert.ok(view.rects.every(r=>r.y+r.h<=240));
assert.ok(view.rects.some(r=>r.color==='#123456'));
assert.deepEqual(accounts({claude:'off'},{claude:seen,codex:seen}).rows,[122,180],'off hides an account that still sends');
{ // Without its 5-hour limit Claude has one row, in the middle of its space.
 const texts=[];let y=0;const c=new Proxy({measureText:()=>({width:1}),save(){},restore(){},translate(a,b){y=b},fillText:s=>texts.push([s,y])},{get:(t,k)=>t[k]||(()=>{}),set:()=>true});
 page.mdrawAll(c,{claude:seen,codex:seen},{weather:{},usage:{hide5h:true}});
 assert.deepEqual(texts.filter(t=>t[0]==='5h'||t[0]==='7d'),[['7d',123],['5h',175],['7d',209]]);
}
// The device draws the same positions.
const dash=fs.readFileSync('src/features/dash/DashMode.cpp','utf8');
assert.deepEqual(JSON.parse(/METERS\[\] = (.+);/.exec(dash)[1].replace(/{/g,'[').replace(/}/g,']')),JSON.parse(JSON.stringify(page.MLAYOUT)));

// ---- every text has its Ukrainian, and none is left over ----
{
 const markup=html.slice(html.indexOf('<body>'),html.indexOf('<script>')).replace(/<select id="lang".*?<\/select>/,''),UK=page.UK;
 const names=/^(Vikno|Wi-Fi|Claude|Codex|RGB|°|\.local|http:\/\/|smalltv-mod|Open-Meteo\.com|[\d°%.\s-]*)$/;
 const texts=[...markup.matchAll(/>([^<>]+)</g),...markup.matchAll(/(?:aria-label|placeholder)="([^"]+)"/g)].map(m=>m[1].trim()).filter(t=>!names.test(t)&&!/^http/.test(t));
 for(const t of texts)assert.ok(UK[t],'no Ukrainian for: '+t);
 const code=script.replace(/var UK=\{[\s\S]*?\n?\};/,'');
 for(const m of code.matchAll(/\b(?:tr|toast|kv)\('([^']+)'/g))if(m[1]!=='Wi-Fi')assert.ok(UK[m[1]],'no Ukrainian for: '+m[1]);
 for(const k of Object.keys(UK))assert.ok(texts.includes(k)||code.includes("'"+k+"'")||code.includes('"'+k+'"')||code.includes(k),'unused: '+k);
 for(const [k,v] of Object.entries(UK))assert.ok(/[А-яЄІЇҐєіїґ]/.test(v),k);
}

// ---- the form, on a minimal fake page ----
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(new Set(ids).size,ids.length,'ids are unique');
for(const m of script.matchAll(/\$\('([^']+)'\)/g))assert.ok(ids.includes(m[1]),'no element for '+m[1]);
for(const m of html.matchAll(/<label for="([^"]+)"/g))assert.ok(ids.includes(m[1]),'label without field '+m[1]);
assert.doesNotMatch(html,/@webui|carousel|Home Assistant|radar/i,'only dashboard options remain');

function element(id){
 return {id,value:'',checked:false,textContent:'',innerHTML:'',hidden:false,placeholder:'',style:{},dataset:{},disabled:false,children:[],
  classList:{set:new Set(),add(c){this.set.add(c)},remove(c){this.set.delete(c)},toggle(c,on){on?this.add(c):this.remove(c)}},
  addEventListener(type,fn){this[type]=fn},appendChild(c){this.children.push(c)},
  getContext:()=>new Proxy({measureText:()=>({width:1})},{get:(t,k)=>t[k]||(()=>{}),set:()=>true})};
}
function open(config,status,zone='Europe/Kiev'){
 const els=Object.fromEntries(ids.map(id=>[id,element(id)])),posts=[];
 const world={console,Promise,Date,Math,JSON,Object,Number,String,parseInt,parseFloat,isNaN,encodeURIComponent,AbortController,TextEncoder,
  setTimeout:()=>0,clearTimeout(){},confirm:()=>true,location:{},
  Intl:{DateTimeFormat:()=>({resolvedOptions:()=>({timeZone:zone})})},
  document:{hidden:false,body:{},documentElement:{},createTreeWalker:()=>({nextNode:()=>null}),getElementById:id=>els[id],querySelectorAll:()=>[],createElement:()=>element(''),addEventListener(){}},
  fetch(url,opt){
   if(opt&&opt.method==='POST'){posts.push([url,JSON.parse(opt.body)]);return Promise.resolve({ok:true,json:async()=>({ok:true})})}
   return Promise.resolve({ok:true,json:async()=>JSON.parse(JSON.stringify(url==='/api/config'?config:status))})}};
 vm.createContext(world);vm.runInContext(script,world);
 return {els,posts,world};
}
const settle=()=>new Promise(r=>setImmediate(()=>setImmediate(()=>setImmediate(r))));
const config={hostname:'vikno',apSsid:'Setup',apPassSet:true,brightness:9,rotation:2,autoBrightness:false,backlightInverted:true,mode:'all',wifi:[{ssid:'net',passSet:true}],
 display:{colorOrder:'bgr',invert:true,rGain:90,gGain:100,bGain:110},usage:{usageUrl:'http://a/',pollSec:45,hide5h:true},codex:{usageUrl:'',pollSec:60,hide5h:false},
 accounts:{claude:'on',codex:'auto',other:'off'},weather:{enabled:true,webhookUrl:'',city:'Kyiv',pollSec:900,unitsF:false,showHumidity:false,format24h:true},
 clock:{tz:'Europe/Kyiv',tzPosix:'EET-2EEST,M3.5.0/3,M10.5.0/4',lang:'en',nightEnabled:true,nightStart:'23:00',nightEnd:'06:30',nightLevel:3,lat:50.45,lon:30.52,sunEnabled:false,sunLow:4,sunRise:30,sunSet:40,sunOverlap:2},auth:{user:'me',passSet:false}};
const status={mode:'sta',ip:'192.0.2.1',version:'<b>1</b>',ssid:'<i>net</i>',synced:true,time:'2026-12-23 12:00',uptime:60,heap:1,plan:'0'.repeat(180)+'-t',
 claude:{valid:true,fresh:true,s:13,w:35,sr:1,wr:1},codex:{valid:true,fresh:true,s:-1,w:51,sr:0,wr:1},wx:{valid:true,temp:5,hum:92,kind:2,isDay:true,next:{temp:0,kind:2}}};

(async()=>{
 let p=open(config,status);await settle();
 const sent=JSON.parse(JSON.stringify(p.world.collect()));
 // An untouched form sends back exactly what the device had, and nothing it does not show.
 for(const [k,v] of Object.entries(sent)){
  if(typeof v!=='object'){assert.equal(v,config[k],k);continue}
  for(const [n,x] of Object.entries(v))assert.deepEqual(x,config[k][n],k+'.'+n);
 }
 for(const k of ['mode','wifi','hostname','apPass','auth'])assert.ok(!(k in sent),k+' is not part of a dashboard save');
 assert.equal(p.els.savebar.classList.set.has('show'),false,'nothing to save yet');
 assert.equal(p.els.claudeState.textContent,'5-hour 13%, weekly 35%');
 assert.equal(p.els.codexState.textContent,'weekly 51%');
 assert.match(p.els.planState.textContent,/tomorrow/);
 assert.doesNotMatch(p.els.statusBox.innerHTML,/<b>1|<i>net/,'device text is escaped');

 p.els.units.value='F';p.els.dashboard.input({target:p.els.units});
 assert.ok(p.els.savebar.classList.set.has('show'));
 await p.world.save();
 assert.equal(p.posts[0][0],'/api/config');assert.equal(p.posts[0][1].weather.unitsF,true);

 p.els.showClaude.checked=false;p.els.showOther.checked=true;
 assert.deepEqual({...p.world.collect().accounts},{claude:'off',codex:'auto',other:'auto'});

 // Picking a place fills the zone and a name that fits the screen.
 vm.runInContext("PLACES=[{name:'San Francisco',latitude:37.77,longitude:-122.42,timezone:'America/Los_Angeles'}]",p.world);
 p.els.locRes.value='0';p.world.placePick();
 assert.deepEqual([p.els.tz.value,p.els.city.value,p.els.locLat.value],['America/Los_Angeles','San Franci','37.7700']);
 assert.equal(p.world.toUnit(5,false,true),41);assert.equal(p.world.toUnit(41,true,false),5);

 // Wi-Fi: a blank hotspot password keeps the stored one; a short one is refused.
 p.world.collectWifi=()=>[{ssid:'net'}];
 assert.ok(!('apPass' in p.world.collectNetwork()));
 p.els.apOpen.checked=true;assert.equal(p.world.collectNetwork().apPass,'');p.els.apOpen.checked=false;
 const before=p.posts.length;p.els.apPass.value='short';p.world.saveWifi();assert.equal(p.posts.length,before);

 // Names the clock cannot use are refused before they are sent.
 for(const [id,bad,good] of [['hostname','My Clock!','vikno'],['hostname','','vikno'],['apSsid','','Setup'],['apSsid','x'.repeat(33),'Setup'],['apPass','p'.repeat(64),'']]){
  p.els[id].value=bad;p.world.saveWifi();assert.equal(p.posts.length,before,id+' is refused');p.els[id].value=good}
 p.world.C.apPassSet=false;p.world.saveWifi();assert.equal(p.posts.length,before,'a hotspot password must be typed or declined');p.world.C.apPassSet=true;
 p.world.confirm=()=>false;p.els.hostname.value='desk';p.world.saveWifi();assert.equal(p.posts.length,before,'a rename asks first');
 p.world.confirm=()=>true;await p.world.saveWifi();assert.equal(p.posts[before][1].hostname,'desk');

 // The language is saved at once, on its own, and keeps unsaved changes.
 {const n=p.posts.length;p.els.units.value='F';p.els.lang.value='uk';await p.world.pickLang();
  assert.deepEqual(JSON.parse(JSON.stringify(p.posts[n])),['/api/config',{clock:{lang:'uk'}}]);
  assert.equal(p.els.units.value,'F');assert.equal(p.els.toast.textContent,'Збережено');
  assert.equal(p.els.claudeState.textContent,'5 годин: 13%, тиждень: 35%');assert.match(p.els.statusBox.innerHTML,/Версія/);
  assert.equal(p.world.runTime(93780),'1 д 2 год 3 хв');
  assert.ok(!('lang' in p.world.collect().clock),'a save leaves the language alone');
  p.els.lang.value='en';await p.world.pickLang();assert.equal(p.els.claudeState.textContent,'5-hour 13%, weekly 35%');}

 // The screen's font: accents go, scripts it lacks are left out.
 assert.deepEqual(['São Paulo','Malmö','Łódź','Kyiv','Київ','Кам’янець-Подільський','東京','San Francisco'].map(p.world.plainName),['Sao Paulo','Malmo','Lodz','Kyiv','Київ','Кам\'янець-','','San Franci']);

 // Saved, but the settings could not be read back.
 const fetched=p.world.fetch;p.els.units.value='C';
 p.world.fetch=(u,o)=>u==='/api/config'&&!o?Promise.reject(new Error('dropped')):fetched(u,o);
 await p.world.save();assert.equal(p.els.toast.textContent,'Saved');assert.equal(p.world.C.weather.unitsF,false);assert.equal(p.world.dirty,false);
 p.world.fetch=(u,o)=>o&&o.method==='POST'?Promise.reject(new Error('dropped')):fetched(u,o);
 await p.world.save();assert.match(p.els.toast.textContent,/^Not saved/);

 // A failed scan says so.
 const box={set innerHTML(v){this.html=v;this.firstChild={}},get innerHTML(){return this.html}};p.els.scanList=box;
 p.world.fetch=()=>Promise.reject(new Error('dropped'));await p.world.scan();assert.match(box.firstChild.textContent,/Scan failed/);
 p.world.fetch=fetched;

 // Restore: only a backup, and never a network without its password.
 const restore=async t=>{const n=p.posts.length;p.els.cfgFile.files=[{text:async()=>t}];await p.world.importCfg();return p.posts.slice(n).map(x=>JSON.parse(JSON.stringify(x[1])))[0]};
 for(const t of ['no','[]','null','{"hello":1}'])assert.equal(await restore(t),undefined,t);
 const backup=wifi=>JSON.stringify({hostname:'a',staSsid:'gone',wifi});
 p.world.C.wifi=[{ssid:'net',passSet:true}];
 assert.deepEqual(await restore(backup([{ssid:'gone',passSet:true},{ssid:'net',passSet:true},{ssid:'cafe',passSet:false}])),
  {hostname:'a',wifi:[{ssid:'net',passSet:true},{ssid:'cafe',passSet:false}]});
 assert.deepEqual(await restore(backup([{ssid:'gone',passSet:true}])),{hostname:'a'});
 assert.equal((await restore(backup([{ssid:'gone',passSet:true,pass:'secret12'}]))).wifi.length,1);

 // A new clock: the browser's zone is suggested, old spelling included.
 const fresh=JSON.parse(JSON.stringify(config));Object.assign(fresh.clock,{tz:'',tzPosix:'UTC0',lat:0,lon:0});
 p=open(fresh,{...status,mode:'ap'});await settle();
 assert.equal(p.els.tz.value,'Europe/Kyiv');assert.ok(p.els.savebar.classList.set.has('show')||p.world.dirty);
 console.log('Vikno page checks passed');
})().catch(e=>{console.error(e);process.exit(1)});
