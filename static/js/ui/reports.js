import {category,params} from "./catalog.js";
import {settings} from "./practice.js";
import { $, api, el, report } from "./site.js";
const percent=n=>n.toFixed(1)+"%";
function table(id,fields,rows,empty){
  const host=$(id);
  host.className="table-wrap";
  if(!rows.length){host.replaceChildren(el("p",empty));return;}
  const t=el("table");
  t.setAttribute("aria-label",id);
  const head=t.createTHead().insertRow();
  for(const title of fields) head.append(el("th",title));
  const body=t.createTBody();
  for(const values of rows){
    const row=body.insertRow();
    for(const value of values) row.insertCell().textContent=value;
  }
  host.replaceChildren(t);
}
function describe(item){
  return item.practice?category(item.practice):item.lesson_id?"Lesson "+item.lesson_id+
    (item.passed?" · Passed":" · Retry"):"Personalized";
}
const stats=r=>[r.wpm.toFixed(1),percent(r.accuracy)];
let query=0;
async function historyPage(offset,filters){
  const id=++query;
  $("prev").disabled=$("next").disabled=true;
  const data=await api("history?limit=10&offset="+offset+"&"+params(filters));
  if(id!==query) return;
  table("history",["Activity","WPM","Accuracy","Errors","Date"],data.items.map(r=>
    [describe(r),...stats(r),r.incorrect_attempts,new Date(r.created_at).toLocaleString()]),"No saved exercises yet.");
  $("prev").disabled=!offset;
  $("next").disabled=data.next_offset===null;
  $("page").textContent="Page "+(offset/10+1);
  $("prev").onclick=()=>historyPage(offset-10,filters).catch(report);
  $("next").onclick=()=>historyPage(data.next_offset,filters).catch(report);
}
async function progress(){
  const [p,b,k]=await Promise.all([api("progress"),api("bests"),api("keys")]);
  $("summary").textContent=p.completed_count+" of "+p.total+" lessons completed.";
  $("bar").value=p.completed_count;
  $("completed").textContent=p.completed_count?"Completed lessons: "+p.completed_ids.join(", "):"Pass a lesson to see it here.";
  table("bests",["Category","WPM","Accuracy"],b.items.map(r=>[describe(r),...stats(r)]),"No qualifying practice scores yet.");
  table("keys",["Key","Correct","Incorrect","Accuracy"],k.keys.map(r=>
    [r.key===" "?"Space":r.key,r.correct,r.incorrect,percent(r.accuracy)]),"No key data yet.");
}
async function board(p){
  const id=++query;
  $("category").textContent=category(p);
  $("ranking").textContent="Loading…";
  try{
    const data=await api("leaderboard?"+params(p));
    if(id===query) table("ranking",["Rank","Username","WPM","Accuracy"],data.items.map(r=>
      [r.rank,r.username,...stats(r)]),"No qualifying scores for these settings yet.");
  }catch(err){if(id===query){$("ranking").textContent="";report(err);}}
}
if($("history")) progress().catch(report);
settings(p=>{
  if($("ranking")) return board(p);
  if($("scope").value==="legacy") p.legacy=true;
  historyPage(0,p).catch(report);
},()=>{
  query++;
  if($("history")) $("prev").disabled=$("next").disabled=true;
  ($("history")||$("ranking")).textContent="Loading…";
});
