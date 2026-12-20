import { $, el, report } from "./site.js";
import { catalog } from "./catalog.js";

export function settings(change,pending){
  const form=$("settings"), input=$("amount"), content=$("content"), item=$("item");
  let mode="time", amount=30, custom=false, request=0, list;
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
      const p={mode,amount:mode==="passage"?null:amount,
        numbers:words?$("numbers").checked:null,punctuation:words?$("punctuation").checked:null};
      if(legacy) return change(p);
      p.content_type=content.value;
      p.difficulty=$("difficulty").value;
      item.disabled=true;
      const data=await catalog(p.content_type,p.difficulty);
      if(id!==request) return;
      if(words){
        if(!data.words.length) throw Error("No words available for this level.");
        change({...p,content_id:null,content_revision:data.content_revision},focus,data.words,advance);
      }else{
        if(!data.items.length) throw Error("No passages available for this level.");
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
    if(legacy && mode==="passage") mode="time";
    if(mode==="words"||legacy) content.value="words";
    if(mode==="passage" && content.value==="words") content.value="sentences";
    for(const b of form.querySelectorAll("[data-mode]")){
      b.setAttribute("aria-pressed",b.dataset.mode===mode);
      b.hidden=legacy && b.dataset.mode==="passage";
    }
    for(const opt of content.options) opt.disabled=mode==="passage" && opt.value==="words";
    $("kind").hidden=$("level").hidden=legacy;
    content.disabled=mode==="words";
    $("flags").hidden=content.value!=="words";
    $("pick").hidden=content.value==="words";
    const time=mode==="time";
    input.min=time?5:1;input.max=time?3600:1000;
    $("units").textContent=(time?"Seconds":"Words")+" ("+input.min+"–"+input.max+")";
    $("customRow").hidden=input.disabled=!custom;
    $("sizes").replaceChildren();
    if(mode==="passage") return;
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
