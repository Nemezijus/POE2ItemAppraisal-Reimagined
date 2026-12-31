// Offline navigation test. No browser, profile requests or real timers.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
let stone=false, delay=0, tick, active, onHover, messages=[], name='One',cls='Master at Arms';
const location={pathname:'/poe2/builds/conquerorsofwraeclast/character/Demo-1234/One'};
const slots=['Ring','Ring2','Gloves','Weapon','Amulet'].map(gridArea=>{
 const img={src:gridArea,getBoundingClientRect:()=>({x:1,y:2,width:4,height:3}),
 dispatchEvent(e){active=e.type.endsWith('out')?null:gridArea;if(onHover)onHover()}};
 return {parentElement:{parentElement:{gridArea,offsetWidth:30,isConnected:true,querySelector:()=>img}}};
});
let set=1;
const tabs=[1,2].map(n=>({innerText:'I'.repeat(n),classList:{contains:()=>n!==set},click(){set=n}}));
for(const el of slots)el.parentElement.parentElement.parentElement={children:[{gridArea:'WTab',children:tabs}]};
const doc={
 querySelector(){return {innerText:'Demo#1234\nLevel 100 '+cls+'\nMAIN SKILLS\nGas Arrow\nPassive tree',
 querySelectorAll:()=>[{innerText:name}]}},
 querySelectorAll(q){
 if(q.startsWith('button'))return slots;
 if(!active)return [];
 if(stone&&active==='Gloves')return [{innerText:'Armageddon Paw\n'+(name==='Seven'?'Runeforged ':'')+'Fists of Stone',color:'rgb(255, 255, 117)',closest:()=>false,parentElement:{parentElement:{
 offsetWidth:100,querySelector:()=>null,innerText:'Armageddon Paw\nFists of Stone\nGloves\nItem Level: 80\nP\nAttacks Gain 23% of Damage as Extra Physical Damage\nS\n+3.34% to Critical Hit Chance'}}}];
 return [{innerText:active,color:active==="Ring"?"rgb(255, 255, 117)":"unique",closest:()=>false,parentElement:{parentElement:{
 offsetWidth:100,querySelector:()=>null,innerText:active+'\nItem Level: 80\n'+(active==='Ring'&&delay-->0?'':' T1 \n')+'+47 to Spirit'}}}];
 }};
class E{constructor(type){this.type=type}}
vm.runInNewContext(fs.readFileSync('reader.js','utf8'),{window:{touchstoneClass:cls,chrome:{webview:{postMessage:s=>messages.push(JSON.parse(s))}}},
 location,document:doc,getComputedStyle:x=>x,setInterval:f=>tick=f,setTimeout:f=>f(),PointerEvent:E,MouseEvent:E,crypto,TextEncoder});
const saved=()=>messages.filter(m=>m.kind==='profile');
(async()=>{
 await tick();await tick();assert.equal(saved().length,1);
 assert.equal(set,1);
 assert.deepEqual(saved()[0].data.items.map(i=>i.set),[0,0,0,1,0,2]);
 assert.equal(saved()[0].data.setsChecked,true);
 location.pathname=location.pathname.replace('One' ,'Two');
 await tick();assert.equal(saved().length,1);
 name='Two';await tick();assert.equal(saved().length,2);
 assert.notEqual(saved()[0].data.id,saved()[1].data.id);
 location.pathname=location.pathname.replace('Two','Three');name='Three';
 onHover=()=>{location.pathname=location.pathname.replace('Three','Four')};
 await tick();assert.equal(saved().length,2);
 name='Four';cls='Assassin';await tick();assert.equal(saved().length,2);
 onHover=null;cls='Master at Arms';delay=4;
 await tick();assert.equal(saved().length,3);assert.ok(!saved()[2].data.items.some(i=>i.tierMissing));
 location.pathname=location.pathname.replace('Four','Five');name='Five';delay=100;
 await tick();assert.equal(saved().length,4);
 assert.deepEqual(saved()[3].data.items.filter(i=>i.tierMissing).map(i=>i.slot),['Ring']);
 stone=true;delay=0;location.pathname=location.pathname.replace('Five','Six');name='Six';
 await tick();assert.equal(saved().length,5);
 assert.equal(saved()[4].data.items.find(i=>i.slot==='Gloves').specialPool,'Fists of Stone');
 assert.ok(!saved()[4].data.items.some(i=>i.tierMissing));
 location.pathname=location.pathname.replace('Six','Seven');name='Seven';
 await tick();assert.equal(saved().length,6);
 const glove=saved()[5].data.items.find(i=>i.slot==='Gloves');
 assert.equal(glove.specialPool,'Fists of Stone');
 assert.ok(!glove.tierMissing);
 console.log('Passed normal and Runeforged Fists of Stone capture.');
 console.log('Passed slow tiers, whitespace and partial capture tests.');
 console.log('Passed initial, repeated, stale, Next, interrupted and wrong-class navigation checks.');
})()


