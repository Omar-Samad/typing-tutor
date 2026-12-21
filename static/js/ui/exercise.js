import { lessonActions, showResult } from "./results.js";
import { $, api, el, report } from "./site.js";
import {openSession,seed} from "./session.js";
import {keyGuide} from "../core/index.js";

const target = $("target");
const lessonId = Number($("exercise").dataset.lesson);
let advance, generation=0, initial;
let engine, config, lesson, frame, text="", cursor=0;
let actions, counter;
let wordEnds=[], completedWords=0;

function practiceProgress(state){
  const p=config.practice;
  if(!p) return;
  let label;
  if(p.mode==="time"){
    const seconds=Math.ceil(state.remaining_ms/1000);
    label=Math.floor(seconds/60)+":"+String(seconds%60).padStart(2,"0")+" left";
  }else{
    while(completedWords<wordEnds.length && state.cursor>=wordEnds[completedWords]) completedWords++;
    while(completedWords>0 && state.cursor<wordEnds[completedWords-1]) completedWords--;
    label=completedWords+"/"+p.amount+" words";
  }
  if(counter.textContent!==label) counter.textContent=label;
}
function setupLesson(){
  // Older running servers can still send the original Restart / All lessons footer.
  $("restart")?.closest(".split")?.remove();
  $("allLessons")?.remove();
  const header=el("div",null,"split lesson-heading");
  const all=el("a","☰ All lessons","btn");
  all.id="allLessons";
  all.href="/learning#lesson-"+lessonId;
  const mode=$("mode");
  mode.before(header);
  header.append(all,mode);

  target.setAttribute("aria-describedby","instructions");
  // A running server may still have the previous lesson markup cached.
  for(const id of ["title","tip","completion","liveAccuracy"]) $(id)?.remove();
  $("play").querySelector(".finger-cue")?.remove();
  actions=lessonActions(lessonId,()=>start(config));
  $("play").append(actions);
}
function lessonInstruction(lesson){
  const key=lesson.new_keys[0];
  if(lesson.instructions.startsWith("Locate ") || (lesson.category==="home" && /return to the home row/i.test(lesson.instructions))){
    if(!key) return "Keep your hands relaxed and tap each key lightly.";
    const {finger}=keyGuide(key);
    if(finger==="thumb") return "Tap the space bar with either thumb.";
    return "Press "+key+" with your "+finger.replace("_"," ")+(finger.endsWith("pinky")?".":" finger.");
  }
  return lesson.new_keys.length===1 ? lesson.instructions.split(/(?<=\.) /)[0] : lesson.instructions;
}
function stat(state) {
  if($("metrics").hidden) return;
  const stats=state.stats;
  const accuracy=stats.total_attempts ? stats.accuracy.toFixed(1)+"%" : "—";
  $("speed").textContent=stats.wpm.toFixed(1);
  $("accuracy").textContent=accuracy;
  const ms=state.remaining_ms ?? state.elapsed_ms;
  $("clock").textContent=(ms/1000).toFixed(1)+"s";
}
let timedAhead=0;
function fitTimedText(){
  if(!engine || config.practice?.mode!=="time") return;
  const play=$("play");
  play.classList.add("timed");
  const style=getComputedStyle(target);
  const line=parseFloat(style.lineHeight);
  const padding=parseFloat(style.paddingTop)+parseFloat(style.paddingBottom);
  // Reserve the settings above and the controls below the typing area.
  const box=target.getBoundingClientRect();
  const below=play.getBoundingClientRect().bottom-box.bottom;
  const available=window.innerHeight-window.scrollY-box.top-below-12;
  const rows=Math.max(2,Math.floor((available-padding)/line));
  play.style.setProperty("--timed-height",Math.ceil(rows*line+padding)+"px");
  const columns=Math.ceil(target.clientWidth/(parseFloat(style.fontSize)*0.5));
  timedAhead=(rows+2)*columns;
  render(engine.getState());
}
function render(state) {
  if(timedAhead && state.text.length-state.cursor<timedAhead){
    state=engine.ensureAhead(timedAhead*2);
  }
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
  for(let pos=Math.min(cursor,i);pos<=Math.max(cursor,i);pos++){
    const span=target.children[pos];
    if(!span) continue;
    const wrong=pos<i && state.typed[pos]!==text[pos];
    span.className=pos===i?"current":pos>i?"":wrong?"bad":"good";
    span.textContent=wrong && text[pos]===" "?"·":text[pos];
  }
  cursor=i;
  const current=target.children[i];
  if(current && timedAhead){
    target.scrollTop=current.getBoundingClientRect().top-target.firstElementChild.getBoundingClientRect().top;
    return;
  }
  if(current){
    const r=current.getBoundingClientRect(), b=target.getBoundingClientRect();
    if(r.bottom>b.bottom-6 || r.top<b.top) target.scrollTop+=r.top-b.top-b.height/3;
  }
}
function dispatch(action){
  if(!engine) return;
  const s=engine.dispatch(action,performance.now());
  if(s.status==="completed"){
    cancelAnimationFrame(frame);
    practiceProgress(s);
    const result=engine.getResult();
    engine.dispose();
    engine=null;
    $("metrics").hidden=false;
    stat(s);
    document.body.classList.remove("running");
    finish(result);
    return;
  }
  if(lessonId && s.status==="running" && !document.body.classList.contains("running")){
    document.body.classList.add("running");
    target.scrollIntoView({block:"nearest"});
  }
  practiceProgress(s);
  if(action.type!=="tick") render(s);
  if(config.practice?.mode==="time" && s.status==="running" && !frame) frame=requestAnimationFrame(tick);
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
  const ready=engine.getState();
  initial=ready.text;
  if(config.practice){
    target.hidden=false;
    completedWords=0;
    wordEnds=config.practice.mode==="words" ? Array.from(initial.matchAll(/\S+/g),m=>m.index+m[0].length) : [];
    counter.hidden=false;
    practiceProgress(ready);
  }
  if($("advance")) $("advance").hidden=!config.practice;
  if($("advance")) $("advance").disabled=false;
  $("results").hidden=true;
  $("metrics").hidden=true;

  $("play").hidden=false;
  if(actions){
    $("play").append(actions);
    $("restart").classList.remove("failed");
    $("nextLesson")?.classList.remove("passed");
  }
  $("restart").disabled=false;
  $("clockLabel").textContent=config.practice?.mode==="time"?"Remaining":"Elapsed";
  text="";cursor=0;
  target.replaceChildren();target.scrollTop=0;
  if(config.practice?.mode==="time") fitTimedText();
  else render(ready);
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
if(!lessonId) $("restart").onclick=()=>start(config);

function finish(result){
  $("clockLabel").textContent="Elapsed";
  if(result) $("clock").textContent=(result.elapsed_ms/1000).toFixed(1)+"s";
  showResult(result,config,lesson,start,actions);
}
async function init(){
  if(!lessonId){
    $("mode").hidden=true;
    $("title")?.remove();
    counter=el("div",null,"practice-counter");
    counter.id="practiceProgress";
    counter.hidden=true;
    target.before(counter);
    const results=$("results");
    results.className="practice-results";
    results.setAttribute("aria-label","Practice results");
    target.after(results);
    results.append($("metrics"));
    const {settings}=await import("./practice.js");
    window.addEventListener("resize",fitTimedText);
    new ResizeObserver(fitTimedText).observe($("settings"));
    $("instructions").hidden=true;
    function pending(){
      generation++;
      stop();
      timedAhead=0;
      $("play").classList.remove("timed");
      $("play").hidden=false;
      $("results").hidden=true;
      target.hidden=false;
      $("restart").disabled=$("advance").disabled=true;
      target.textContent="Loading…";
      counter.hidden=true;
      $("metrics").hidden=true;
      $("speed").textContent=$("accuracy").textContent=$("clock").textContent="—";
    }
    advance=settings(async(practice,focus,words,next)=>{
      const id=generation;
      let passage="";
      try{
        if(practice.content_id){
          const {item}=await api("practice/content/"+practice.content_id);
          if(id!==generation) return;
          if(item.content_revision!==practice.content_revision) throw Error("Library updated. Reload this page.");
          passage=item.text;
        }
        const previous=initial;
        for(let attempt=0;attempt<8;attempt++){
          start({activity:"practice",lesson_id:null,practice,words,text:passage,parent_result_id:null,seed:seed()},focus);
          if(!next || practice.content_id || initial!==previous) return;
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
    setupLesson();
    lesson=(await api("lessons/"+lessonId)).lesson;
    $("mode").textContent="Lesson "+lesson.id+" / 120";
    $("instructions").textContent=lessonInstruction(lesson);
    start({activity:"lesson",lesson_id:lesson.id,text:lesson.text,words:[],practice:null,parent_result_id:null,seed:1});
  }
}
init().catch(report);
