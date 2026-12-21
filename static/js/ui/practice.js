import { $, el, report } from "./site.js";
import { catalog } from "./catalog.js";

export function settings(change,pending){
  const form=$("settings"), input=$("amount"), content=$("content");
  // Only the leaderboard needs to filter scores by a specific text.
  if(!$("ranking")) $("pick")?.remove();
  const item=$("item");
  let mode="time", amount=30, custom=false, request=0, list, lastId;
  async function apply(focus=false,advance=false){
    const id=++request;
    report(null);
    pending();
    try{
      const scope=$("scope")?.value;
      const legacy=scope==="legacy";
      form.hidden=scope==="all";
      if(form.hidden) return change({});
      const words=content.value==="words";
      const p={mode,amount,
        numbers:words?$("numbers").checked:null,punctuation:words?$("punctuation").checked:null};
      if(legacy) return change(p);
      p.content_type=content.value;
      p.difficulty=$("difficulty").value;
      if(item) item.disabled=true;
      const data=await catalog(p.content_type,p.difficulty);
      if(id!==request) return;
      if(words){
        if(!data.words.length) throw Error("No words available for this level.");
        change({...p,content_id:null,content_revision:data.content_revision},focus,data.words,advance);
      }else{
        if(!data.items.length) throw Error("No passages available for this level.");
        if(!item){
          const pool=data.items.length>1 ? data.items.filter(row=>row.id!==lastId) : data.items;
          const row=pool[Math.floor(Math.random()*pool.length)];
          lastId=row.id;
          return change({...p,content_id:row.id,content_revision:row.content_revision},focus,[],advance,row.title);
        }
        if(list!==data.items){
          list=data.items;
          item.replaceChildren(...list.map(r=>new Option(r.id+" · "+r.title,r.id)));
        }
        item.disabled=false;
        if(advance) item.selectedIndex=(item.selectedIndex+1)%list.length;
        const row=list[item.selectedIndex];
        change({...p,content_id:row.id,content_revision:row.content_revision},focus,[],advance,row.title);
      }
    }catch(err){if(id===request) report(err);}
  }
  function render(){
    const legacy=$("scope")?.value==="legacy";
    if(legacy) content.value="words";
    for(const b of form.querySelectorAll("[data-mode]")){
      b.setAttribute("aria-pressed",b.dataset.mode===mode);
    }
    $("kind").hidden=$("level").hidden=legacy;
    $("flags").hidden=content.value!=="words";
    if(item) $("pick").hidden=content.value==="words";
    const time=mode==="time";
    input.min=time?5:1;input.max=time?3600:1000;
    $("units").textContent=(time?"Seconds":"Words")+" ("+input.min+"–"+input.max+")";
    $("customRow").hidden=input.disabled=!custom;
    $("sizes").replaceChildren();
    for(const n of [...(time?[15,30,60]:[10,30,50,100]),null]){
      const b=el("button",n===null?"Custom":n+(time?"s":""));
      b.type="button";
      b.setAttribute("aria-pressed",n===null?custom:!custom&&amount===n);
      b.onclick=()=>{
        custom=n===null;
        if(!custom) amount=n;
        input.value=amount;
        render();
        if(custom){input.focus();input.select();}
        else apply(true);
      };
      $("sizes").append(b);
    }
  }
  for(const b of form.querySelectorAll("[data-mode]")) b.onclick=()=>{
    mode=b.dataset.mode;amount=30;custom=false;render();apply();
  };
  form.onsubmit=e=>{e.preventDefault();amount=input.valueAsNumber;apply(true);};
  form.onchange=e=>{if(e.target!==input){render();apply();}};
  if($("scope")) $("scope").onchange=()=>{render();apply();};
  render();apply();
  return ()=>apply(true,true);
}
