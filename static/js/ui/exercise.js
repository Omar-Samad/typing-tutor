import { showResult } from "./results.js";
import { $, api, el, report } from "./site.js";
import {openSession,seed,submission} from "./session.js";

const target = $("target");
const lessonId = Number($("exercise").dataset.lesson);
let advance, generation=0, initial;
let engine, config, lesson, frame, lastClock, text="", cursor=0;
function stat(state) {
  const stats=state.stats;
  $("speed").textContent=stats.wpm.toFixed(1);
  $("accuracy").textContent=stats.total_attempts ? stats.accuracy.toFixed(1)+"%" : "—";
  const ms=state.remaining_ms ?? state.elapsed_ms;
  $("clock").textContent=(ms/1000).toFixed(1)+"s";
}
function render(state) {
  if(!state.text.startsWith(text)){
    target.replaceChildren();
    text="";
  }
  if(state.text.length>text.length){
    const fragment=document.createDocumentFragment();
    for(const ch of state.text.slice(text.length)) fragment.append(el("span",ch));
    target.append(fragment);
    text=state.text;
  }
  const i=state.cursor;
  for(const pos of new Set([cursor,i])){
    const span=target.children[pos];
    if(!span) continue;
    const wrong=pos<i && state.typed[pos]!==text[pos];
    span.className=pos===i?"current":pos>i?"":wrong?"bad":"good";
    span.textContent=wrong && text[pos]===" "?"·":text[pos];
  }
  cursor=i;
  const current=target.children[i];
  if(current){
    const r=current.getBoundingClientRect(), b=target.getBoundingClientRect();
    if(r.bottom>b.bottom-6 || r.top<b.top) target.scrollTop+=r.top-b.top-b.height/3;
  }
  const p=config.practice;
  $("completion").textContent=p?.mode==="words" ?
    (text.slice(0,i).split(" ").length-1)+" / "+p.amount+" words complete" :
    p?.mode==="time" ? i+" characters" : i+" / "+text.length+" characters · "+Math.floor(i*100/text.length)+"%";
  stat(state);
}
function dispatch(action){
  if(!engine) return;
  const s=engine.dispatch(action,performance.now());
  if(s.status==="completed"){
    cancelAnimationFrame(frame);
    const result=submission(engine,config);
    engine.dispose();
    engine=null;
    stat(s);
    document.body.classList.remove("running");
    finish(result);
    return;
  }
  if(s.status==="running" && !document.body.classList.contains("running")){
    document.body.classList.add("running");
    target.scrollIntoView({block:"nearest"});
  }
  if(action.type!=="tick") render(s);
  else if(performance.now()-lastClock>=90){stat(s);lastClock=performance.now();}
  if(s.status==="running" && !frame) frame=requestAnimationFrame(tick);
}
function tick(){frame=0;dispatch({type:"tick"});}
function stop(){
  document.body.classList.remove("running");
  cancelAnimationFrame(frame);frame=0;
  engine?.dispose(); engine=null;
}
function start(next,focus=true){
  stop();
  report(null);
  config=next;
  engine=openSession(config);
  initial=engine.getState().text;
  if($("advance")) $("advance").hidden=!config.practice;
  if($("advance")) $("advance").disabled=false;
  $("results").hidden=true;

  $("play").hidden=false;
  $("restart").disabled=false;
  $("clockLabel").textContent=config.practice?.mode==="time"?"Remaining":"Elapsed";
  text="";cursor=0;lastClock=0;
  target.replaceChildren();target.scrollTop=0;
  render(engine.getState());
  if(focus) target.focus();
}
target.addEventListener("keydown",e=>{
  if(!engine || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
  if(e.key!=="Backspace" && !/^[ -~]$/.test(e.key)) return;
  e.preventDefault();
  if(!e.repeat) dispatch(e.key==="Backspace"?{type:"backspace"}:{type:"type",key:e.key});
});
for(const type of ["paste","drop","beforeinput"]) target.addEventListener(type,e=>e.preventDefault());
document.addEventListener("visibilitychange",()=>{if(engine) dispatch({type:"tick"});});
window.addEventListener("pagehide",stop);
$("restart").onclick=()=>start(config);

function finish(result){
  $("clockLabel").textContent="Elapsed";
  if(result) $("clock").textContent=(result.elapsed_ms/1000).toFixed(1)+"s";
  showResult(result,config,lesson,start,advance);
}
async function init(){
  if(!lessonId){
    $("mode").textContent="Practice";
    $("title").textContent="Practice typing";
    $("leave").href="/dashboard";$("leave").textContent="Dashboard";
    const {settings}=await import("./practice.js");
    $("instructions").textContent="Timing starts on your first character.";
    function pending(){
      generation++;
      stop();
      $("play").hidden=false;
      $("results").hidden=true;
      $("restart").disabled=$("advance").disabled=true;
      target.textContent="Loading…";
      $("title").textContent="Practice typing";
      $("completion").textContent="";
      $("speed").textContent=$("accuracy").textContent=$("clock").textContent="—";
    }
    advance=settings(async(practice,focus,words,next,title)=>{
      const id=generation;
      let passage="";
      try{
        if(practice.content_id){
          const {item}=await api("practice/content/"+practice.content_id);
          if(id!==generation) return;
          if(item.content_revision!==practice.content_revision) throw Error("Library updated. Reload this page.");
          passage=item.text;
        }
        $("title").textContent=title||"Practice typing";
        $("mode").textContent="Practice · "+practice.mode+" · "+practice.difficulty;
        const previous=initial;
        for(let attempt=0;attempt<8;attempt++){
          start({activity:"practice",lesson_id:null,practice,words,text:passage,parent_result_id:null,seed:seed()},focus);
          if(!next || initial!==previous) return;
        }
        throw Error("No different text available. Choose another level.");
      }catch(err){
        if(id!==generation) return;
        stop();
        target.textContent=passage||"Choose another configuration.";
        $("restart").disabled=true;
        $("advance").disabled=false;
        report(err);
      }
    },pending);
    $("advance").onclick=advance;
  } else {
    lesson=(await api("lessons/"+lessonId)).lesson;
    $("mode").textContent="Guided lesson · "+lesson.id+" / 120";
    $("title").textContent=lesson.title;
    $("instructions").textContent=lesson.instructions;
    start({activity:"lesson",lesson_id:lesson.id,text:lesson.text,words:[],practice:null,parent_result_id:null,seed:1});
  }
}
init().catch(report);
