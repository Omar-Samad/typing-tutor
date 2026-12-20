import { $, el, api } from "./site.js";
import {category} from "./catalog.js";
import { generateAdaptiveExercise } from "../core/index.js";

function button(label,fn){
  const b=el("button",label);b.onclick=fn;return b;
}
function link(label,href){
  const a=el("a",label,"btn");a.href=href;return a;
}
export function showResult(result,config,lesson,start,advance){
  const box=$("results");
  $("play").hidden=true;box.hidden=false;
  const label=!result?"No text entered":result.passed===false?"Try again for 90% accuracy":
    result.passed?"Lesson passed":result.activity==="adaptive"?"Personalized exercise complete":"Practice complete";
  box.replaceChildren(el("h2",label));
  const choices=el("div",null,"row");
  if(config.activity!=="adaptive") choices.append(button(config.practice?"↻ Restart":"Try again",()=>start(config)));
  if(config.activity==="practice"){
    const settings=button("Change settings",()=>{start(config,false);$("settings").querySelector("button").focus();});
    choices.firstElementChild.title="Repeat this text";
    const next=button("→ Next Test",advance);
    next.title="Try different content with these settings";
    choices.append(next,settings,link("Dashboard","/dashboard"));
  }
  if(lesson){
    if(lesson.id<120) choices.append(link("Next lesson","/learning/"+(lesson.id+1)));
    choices.append(link("All lessons","/learning"));
  }else if(!config.practice) choices.append(link("New test","/practice"));
  choices.append(link("View progress","/progress"));
  box.append(choices);box.focus();
  if(!result) return;
  if(config.practice) box.insertBefore(el("p",category(config.practice)),choices);
  const detail=el("p","WPM "+result.wpm.toFixed(1)+" · Accuracy "+result.accuracy.toFixed(1)+"% · Raw WPM "+result.raw_wpm.toFixed(1)+" · "+result.incorrect_attempts+
    " errors · "+result.final_correct+" correct characters · "+result.final_incorrect+" incorrect characters · "+(result.elapsed_ms/1000).toFixed(2)+" seconds");
  const message=el("div","Saving…","label");message.setAttribute("role","status");
  const recommendation=el("div");
  box.insertBefore(detail,choices);box.insertBefore(message,choices);box.insertBefore(recommendation,choices);
  async function save(){
    message.textContent="Saving…";
    try{
      await api("results",result);
    }catch(err){
      message.replaceChildren(el("span","Not saved. "+err.message+" "),button("Retry save",save));
      return;
    }
    message.textContent="Saved to your account.";
    if(config.practice){
      try{
        const {items}=await api("bests");
        message.append(items.some(r=>r.result_id===result.result_id)?" Personal best!":" Not a personal best.");
      }catch{message.append(" Personal best unavailable.");}
    }
    if(result.activity==="adaptive") return;
    try{
      const words=config.words.length ? config.words : (await api("words")).words;
      const allowed_keys=lesson?.allowed_keys || Array.from({length:95},(_,i)=>String.fromCharCode(32+i));
      const drill=generateAdaptiveExercise({result,allowed_keys,words,seed:config.seed});
      if(!drill) return;
      const launch=button("Start personalized exercise",()=>{
        $("mode").textContent="Personalized exercise";
        $("instructions").textContent="Practice the keys from your last result.";
        $("title").textContent="Targeted practice";
        if($("settings")) $("settings").hidden=true;
        start({activity:"adaptive",parent_result_id:result.result_id,lesson_id:null,
          text:drill.text,seed:config.seed,words:[],practice:null});
      });
      launch.className="primary";
      recommendation.className="row";
      recommendation.append(el("strong","Weak keys: "+drill.targets.map(k=>k===" "?"Space":k).join(", ")),
        launch,button("Skip",()=>{recommendation.remove();choices.firstElementChild.focus();}));
    }catch{recommendation.textContent="Personalized exercise unavailable.";}
  }
  save();
}
