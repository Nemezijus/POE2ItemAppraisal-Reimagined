// Offline navigation test. No browser, profile requests or real timers.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
let tick, active, onHover, messages=[], name='One',cls='Infiltrator';
const location={pathname:'/poe2/builds/conquerorsofwraeclast/character/Demo-1234/One'};
const slots=['Ring','Ring2','Gloves','Weapon','Amulet'].map(gridArea=>{
 const img={src:gridArea,getBoundingClientRect:()=>({x:1,y:2,width:4,height:3}),
 dispatchEvent(e){active=e.type.endsWith('out')?null:gridArea;if(onHover)onHover()}};
 return {parentElement:{parentElement:{gridArea,offsetWidth:30,isConnected:true,querySelector:()=>img}}};
});
const doc={
 querySelector(){return {innerText:'Demo#1234\nLevel 100 '+cls+'\nMAIN SKILLS\nGas Arrow\nPassive tree',
 querySelectorAll:()=>[{innerText:name}]}},
 querySelectorAll(q){
 if(q.startsWith('button'))return slots;
 if(!active)return [];
 return [{innerText:active,closest:()=>false,parentElement:{parentElement:{
 offsetWidth:100,querySelector:()=>null,innerText:active+'\nItem Level: 80\nT1\n+47 to Spirit'}}}];
 }};
class E{constructor(type){this.type=type}}
vm.runInNewContext(fs.readFileSync('reader.js','utf8'),{window:{chrome:{webview:{postMessage:s=>messages.push(JSON.parse(s))}}},
 location,document:doc,getComputedStyle:x=>x,setInterval:f=>tick=f,setTimeout:f=>f(),PointerEvent:E,MouseEvent:E,crypto,TextEncoder});
const saved=()=>messages.filter(m=>m.kind==='profile');
(async()=>{
 await tick();await tick();assert.equal(saved().length,1);
 location.pathname=location.pathname.replace('One','Two');
 await tick();assert.equal(saved().length,1);
 name='Two';await tick();assert.equal(saved().length,2);
 assert.notEqual(saved()[0].data.id,saved()[1].data.id);
 location.pathname=location.pathname.replace('Two','Three');name='Three';
 onHover=()=>{location.pathname=location.pathname.replace('Three','Four')};
 await tick();assert.equal(saved().length,2);
 name='Four';cls='Assassin';await tick();assert.equal(saved().length,2);
 console.log('Passed initial, repeated, stale, Next, interrupted and wrong-class navigation checks.');
})()


