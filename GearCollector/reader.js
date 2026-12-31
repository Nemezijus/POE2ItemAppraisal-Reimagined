(()=>{
if(window.__touchstonePilot)return;
window.__touchstonePilot=true;
const asc=window.touchstoneClass||'Infiltrator';
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const send=(kind,data)=>window.chrome.webview.postMessage(JSON.stringify({kind,data,asc}));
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
 const match=text.match(new RegExp('\\bLevel\\s+(\\d+)\\s+'+asc+'\\b','i'));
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
// Way of the Stonefist displays P/S side labels instead of numbered tiers.
const stonefist=item=>/(?:^|\s)Fists of Stone$/i.test(item.title.split('\n').at(-1).trim()) &&
 /^(?:P|S)[ \t]*\r?$/m.test(item.body);
const lacksTier=item=>!stonefist(item)&&item.color==='rgb(255, 255, 117)' &&
 !item.body.split(/\r?\n/).some(line=>/^[TC][1-9]\d?$/.test(line.trim()));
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
     for(const delay of [180,300,480,640]){
       if(!full||full.title!==item.title||!lacksTier(full))break;
       await wait(delay);
       full=tip();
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
// Read the page's actual set selectors. Never infer a pair from a weapon's type.
function selectors(){
 const first=gear()[0];
 if(!first)return [];
 const grid=first[1].parentElement;
 return [...grid.children].filter(e=>['WTab','OTab'].includes(area(e)))
   .map(e=>[...e.children].filter(b=>/^II?$/.test(b.innerText.trim())))
   .filter(t=>t.length===2);
}
function selected(t){
 const dim=t.map(b=>b.classList.contains('opacity-35'));
 return dim[0]===dim[1]?0:dim[0]?2:1;
}
async function switchTo(which,alive){
 if(!alive())return false;
 const tabs=selectors();
 if(!tabs.length)return false;
 for(let i=0;i<tabs.length;i++){
  const t=selectors()[i];
  if(!t||!selected(t)||!alive())return false;
  if(selected(t)!==which){
   t[which-1].click();
   await wait(230);
  }
 }
 return alive()&&selectors().length===tabs.length&&selectors().every(t=>selected(t)===which);
}
async function collect(path,level){
 const alive=()=>profile()===path&&ready(path)===level;
 const items=[];
 const weapon=s=>s==='Weapon'||s==='Offhand';
 const tabs=selectors();
 const initial=tabs.map(selected);
 if(!initial.length||initial.includes(0))throw Error('Set controls unavailable');
 try{
  for(const set of [1,2]){
   if(!await switchTo(set,alive))throw Error('Cannot verify set '+set);
   await wait(140);
   const get=()=>gear().filter(([slot])=>set===1||weapon(slot));
   const slots=get();
   const signature=()=>get().map(([slot,el])=>slot+':'+el.querySelector('img')?.src).join('|');
   const stamp=signature();
   if(set===1&&slots.length<5)throw Error('Incomplete equipment');
   for(const [slot,el] of slots){
    if(!alive()||!el.isConnected||signature()!==stamp)throw Error('Gear changed');
    send('status','Set '+(set===1?'I':'II')+'   ·   '+slot);
    const item=await inspect(el);
    if(!item||!alive()||!el.isConnected||signature()!==stamp)throw Error('Incomplete '+slot);
    if(!selectors().every(t=>selected(t)===set))throw Error('Set changed');
    if(stonefist(item))item.specialPool='Fists of Stone';
    else if(lacksTier(item))item.tierMissing=true;
    items.push({...item,slot,set:weapon(slot)?set:0});
   }
   if(!alive()||signature()!==stamp)throw Error('Profile changed');
  }
  return items;
 }finally{
  if(alive()&&initial[0])await switchTo(initial[0],alive);
 }
}

let last='',busy=false,attempts=0,previous='';
async function scan(){
 if(busy)return;
 busy=true;
 try{
  const path=profile();
  if(!path.includes('/conquerorsofwraeclast/character/')){
   if(new URLSearchParams(location.search).get('class')===asc){
    const urls=[...new Set([...document.querySelectorAll('a[href*="/character/"]')].filter(a=>a.offsetWidth&&a.origin===location.origin&&a.pathname.startsWith('/poe2/builds/conquerorsofwraeclast/character/')).map(a=>a.href))].slice(0,100);
    if(urls.length&&previous!==urls.join('|')){previous=urls.join('|');send('links',urls)}
    return;
   }
   if(previous!==path)send('status','Select '+asc+' on List');
   previous=path;return;
  }
  if(previous!==path){previous=path;attempts=0;last='';send('status','Waiting for '+asc+'…')}
  if(last===path||attempts>=3)return;
  const level=ready(path);
  const slots=gear();
  if(!level||slots.length<5)return;
  const current=()=>profile()===path&&ready(path)===level;
  await wait(450);
  if(!current())return;
  attempts++;
  const items=await collect(path,level);
  if(!current())return;
  const section=document.querySelector('main').innerText.split(/MAIN SKILLS/i)[1]?.split(/Passive tree/i)[0]||'';
  const skills=section.split('\n').map(s=>s.trim()).filter(s=>/^[A-Z][a-zA-Z '’-]{2,45}$/.test(s)).slice(0,8);
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('touchstone-infiltrator-v1/'+path));
  if(!current())return;
  const id=[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('');
  send('profile',{id,level,skills,items,setsChecked:true});
  last=path;
 }catch(e){send('status',e.message+' · Retry if needed')}
 finally{busy=false}
}
window.__touchstoneRetry=()=>{last='';attempts=0};
setInterval(scan,450);
})()

