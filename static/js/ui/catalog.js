import {api} from "./site.js";

export function category(p){
  return [p.mode==="passage"?"Passage":p.amount+(p.mode==="time"?" seconds":" words"),
    p.content_type==="words"?"Random words":p.content_type||"Legacy",p.difficulty,p.content_id,
    p.numbers?"numbers":"",p.punctuation?"punctuation":"",p.content_revision?.slice(0,8)]
    .filter(Boolean).join(" · ");
}
export function params(p){
  return new URLSearchParams(Object.entries(p).filter(([,value])=>value!=null));
}
const cache=new Map();
async function load(content_type,difficulty){
  const q=params({content_type,difficulty});
  const get=()=>api("practice/content?"+q);
  if(content_type==="words") return get();
  const items=[];
  q.set("limit",100);
  let offset=0;
  do{
    q.set("offset",offset);
    const page=await get();
    items.push(...page.items);
    offset=page.next_offset;
  }while(offset!==null);
  return {items};
}
export function catalog(kind,level){
  const key=kind+level;
  if(!cache.has(key)) cache.set(key,load(kind,level).catch(err=>{cache.delete(key);throw err;}));
  return cache.get(key);
}
