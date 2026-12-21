import { $, el, api } from "./site.js";
import { generateAdaptiveExercise } from "../core/index.js";

function button(label,fn){
  const b=el("button",label);b.onclick=fn;return b;
}
function link(label,href){
  const a=el("a",label,"btn");a.href=href;return a;
}
export function lessonActions(id,restart){
  const actions=el("div",null,"lesson-actions");
  if(id>1){
    const previous=link("← Previous lesson","/learning/"+(id-1));
    previous.id="previousLesson";
    previous.title="Go to lesson "+(id-1);
    actions.append(previous);
  }
  const retry=button("↻ Restart",restart);
  retry.id="restart";
  retry.title="Repeat this exercise";
  retry.disabled=true;
  actions.append(retry);
  if(id<120){
    const next=link("Next lesson →","/learning/"+(id+1));
    next.id="nextLesson";
    next.title="Go to lesson "+(id+1);
    actions.append(next);
  }
  return actions;
}
export function showResult(result,config,lesson,start,actions){
  const box=$("results");
  if(lesson){
    $("play").hidden=true;
    box.replaceChildren();
  }else{
    $("target").hidden=true;
    box.replaceChildren($("metrics"));
  }
  box.hidden=false;
  if(!result) box.append(el("h2","No text entered"));
  else if(lesson){
    const label=result.activity==="adaptive"?"Personalized exercise complete":
      result.passed?"Lesson passed":"Try again for 90% accuracy";
    box.append(el("h2",label));
  }
  if(lesson){
    $("nextLesson")?.classList.toggle("passed",result?.passed===true);
    $("restart").classList.toggle("failed",result?.passed===false);
    box.append(actions);
  }
  box.focus({preventScroll:!lesson});
  if(!result) return;
  const message=el("div",null,"label");message.setAttribute("role","status");
  box.insertBefore(message,actions || null);
  async function save(){
    message.replaceChildren();
    message.setAttribute("aria-busy","true");
    try{
      await api("results",result);
    }catch(err){
      message.replaceChildren(el("span","Not saved. "+err.message+" "),button("Retry save",save));
      return;
    }finally{
      message.setAttribute("aria-busy","false");
    }
    if(!message.isConnected || !lesson || result.activity!=="lesson") return;
    try{
      const words=(await api("words")).words;
      const drill=generateAdaptiveExercise({result,allowed_keys:lesson.allowed_keys,words,seed:config.seed});
      if(!drill) return;
      const recommendation=el("details");
      const launch=button("Start personalized exercise",()=>{
        $("mode").textContent="Personalized exercise";
        $("instructions").textContent="Practice the keys from your last result.";
        start({activity:"adaptive",parent_result_id:result.result_id,lesson_id:null,
          text:drill.text,seed:config.seed,words:[],practice:null});
      });
      launch.className="primary";
      const weak="Weak keys: "+drill.targets.map(k=>k===" "?"Space":k).join(", ");
      const controls=el("div",null,"row");
      recommendation.append(el("summary",weak+" · Personalized exercise"));
      controls.append(launch,button("Skip",()=>{recommendation.remove();actions.firstElementChild.focus();}));
      recommendation.append(controls);
      box.insertBefore(recommendation,actions);
    }catch{message.append(" Personalized exercise unavailable.");}
  }
  save();
}
