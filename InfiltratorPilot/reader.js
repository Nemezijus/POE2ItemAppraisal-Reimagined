(()=>{
if(window.__touchstonePilot)return;
window.__touchstonePilot=true;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const send=(kind,data)=>window.chrome.webview.postMessage(JSON.stringify({kind,data}));
const profile=()=>decodeURIComponent(location.pathname).replace(/\/$/,'');
const area=el=>getComputedStyle(el).gridArea.split(' ')[0];
function gear(){
 const buttons=[...document.querySelectorAll('button[title="Copy Path of Building item code"]')];
 const slots=new Map();
 for(const button of buttons){
  const el=button.parentElement.parentElement;
  const slot=area(el);
  if(!el.offsetWidth||!el.querySelector('img')||getComputedStyle(el).visibility==='hidden'||getComputedStyle(el).opacity==='0')continue;
  if(/^(Belt|Ring2?|BodyArmour|Weapon|Amulet|Gloves|Offhand|Helm|Boots)$/i.test(slot))slots.set(slot,el);
 }
 return [...slots];
}
function ready(path){
 const [account,name]=path.split('/').slice(-2);
 const main=document.querySelector('main');
 if(!main||!path.includes('/conquerorsofwraeclast/character/'))return false;
 const text=main.innerText;
 const match=text.match(/\bLevel\s+(\d+)\s+Infiltrator\b/i);
 if(!match||!text.includes(account.replace(/-(\d+)$/,'#$1'))||
 ![...main.querySelectorAll('h1')].some(h=>h.innerText.trim()===name))return false;
 return Number(match[1]);
}
function emit(el,type){
 const r=el.getBoundingClientRect();
 const ctor=type.startsWith('pointer')?PointerEvent:MouseEvent;
 el.dispatchEvent(new ctor(type,{bubbles:true,clientX:r.x+r.width/2,clientY:r.y+r.height/2,relatedTarget:document.body,pointerType:'mouse'}));
}
function tip(){
 for(const h of document.querySelectorAll('h1')){
  const box=h.parentElement.parentElement;
  if(box.offsetWidth&&box.innerText.length<5000&&/Item Level\s*:\s*\d+/i.test(box.innerText)&&!box.querySelector('article')){
   if(h.closest('article')&&box.querySelector('button[title="Copy Path of Building item code"]'))continue;
   return {title:h.innerText.trim(),body:box.innerText.trim(),color:getComputedStyle(h).color};
  }
 }
}
async function inspect(el){
 const target=el.querySelector('img');
 if(!target)return null;
 try{
  for(const type of ['pointerover','mouseover','mousemove'])emit(target,type);
  for(let n=0;n<10;n++){
   await wait(55);
   const item=tip();
   if(item){
     // The first tooltip can lack tiers while the site's own rendering settles.
     await wait(260);
     let full=tip();
     if(full && full.color==='rgb(255, 255, 117)'&&!/\nT\d+\n/.test(full.body)){
       await wait(420);full=tip();
     }
     return full && full.title===item.title ? full : null;
   }
  }
 }finally{
  for(const type of ['pointerout','mouseout'])emit(target,type);
  for(let n=0;n<6;n++){await wait(30);if(!tip())break}
 }
 return null;
}
let last='',busy=false,attempts=0,previous='';
async function scan(){
 if(busy)return;
 busy=true;
 try{
  const path=profile();
  if(!path.includes('/conquerorsofwraeclast/character/')){
   if(location.search.includes('class=Infiltrator')){
    const urls=[...new Set([...document.querySelectorAll('a[href*="/character/"]')].filter(a=>a.offsetWidth&&a.origin===location.origin&&a.pathname.startsWith('/poe2/builds/conquerorsofwraeclast/character/')).map(a=>a.href))].slice(0,100);
    if(urls.length&&previous!==urls.join('|')){previous=urls.join('|');send('links',urls)}
    return;
   }
   if(previous!==path)send('status','Open an Infiltrator from the list');
   previous=path;return;
  }
  if(previous!==path){previous=path;attempts=0;last='';send('status','Waiting for Infiltrator…')}
  if(last===path||attempts>=3)return;
  const level=ready(path);
  const slots=gear();
  if(!level||slots.length<5)return;
  const stamp=slots.map(([,el])=>el.querySelector('img').src);
  const current=()=>profile()===path&&ready(path)===level&&slots.every(([,el],i)=>el.isConnected&&el.querySelector('img')?.src===stamp[i]);
  await wait(450);
  if(!current())return;
  attempts++;
  const items=[];
  for(const [slot,el] of slots){
   if(!current())return;
   send('status','Reading equipment   '+(items.length+1)+' / '+slots.length);
   const item=await inspect(el);
   if(!item||!current())break;
   items.push({...item,slot});
  }
  if(!current())return;
  if(items.length!==slots.length||gear().length!==slots.length){
   send('status','Incomplete   ·   move pointer away from gear, then Retry');
   return;
  }
  const section=document.querySelector('main').innerText.split(/MAIN SKILLS/i)[1]?.split(/Passive tree/i)[0]||'';
  const skills=section.split('\n').map(s=>s.trim()).filter(s=>/^[A-Z][a-zA-Z '’-]{2,45}$/.test(s)).slice(0,8);
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('touchstone-infiltrator-v1/'+path));
  if(!current())return;
  const id=[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('');
  if(items.some(item=>item.color==='rgb(255, 255, 117)'&&!/\n(?:T|C)\d+\n/.test(item.body))){
    send('status','Tier data incomplete   ·   move pointer away from gear, then Retry');return;
  }
  send('profile',{id,level,skills,items});
  last=path;
 }catch(e){send('status','Could not read the equipment. Retry.');attempts=3}
 finally{busy=false}
}
window.__touchstoneRetry=()=>{last='';attempts=0};
setInterval(scan,450);
})()

