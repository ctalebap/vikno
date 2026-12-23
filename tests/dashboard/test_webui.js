// The browser preview draws the same planner strip as DashMode.cpp. This runs
// the page's own mdrawAll() on a recording canvas and checks the geometry.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync(process.env.WEBUI_HTML||'src/webui.html','utf8');
const start=html.indexOf('var MC={'),end=html.indexOf('function showAccountPreview');
assert.ok(start>=0&&end>start);
const page=vm.createContext({});
vm.runInContext(html.slice(start,end),page);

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
console.log('dashboard preview checks passed');
