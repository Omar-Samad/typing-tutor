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
async function progress(){
  const [p,b]=await Promise.all([api("progress"),api("bests")]);
  $("summary").textContent=p.completed_count+" of "+p.total+" lessons completed.";
  $("bar").value=p.completed_count;
  table("bests",["Category","WPM","Accuracy"],b.items.map(r=>[describe(r),...stats(r)]),"No qualifying practice scores yet.");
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
if($("summary")) progress().catch(report);
if($("ranking")) settings(board,()=>{
  query++;
  $("ranking").textContent="Loading…";
});
