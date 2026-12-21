import { $, api, el, report } from "./site.js";
api("lessons").then(({lessons})=>{
  $("count").textContent = lessons.filter(l=>l.completed).length+" of "+lessons.length+" complete";
  let category;
  for (const lesson of lessons) {
    if(category !== lesson.category){
      category = lesson.category;
      $("catalog").append(el("h3",category,"eyebrow"));
    }
    const link = el("a",null,"lesson");
    link.id = "lesson-"+lesson.id;
    link.href = "/learning/"+lesson.id;
    link.append(el("span",String(lesson.id).padStart(3,"0"),"label"),
      el("strong",lesson.title),el("span",lesson.completed?"✓ Complete":"Open →",lesson.completed?"check":"accent"));
    $("catalog").append(link);
  }
  // The requested row only exists after the lesson list has loaded.
  if(/^#lesson-\d+$/.test(location.hash)){
    const row = $(location.hash.slice(1));
    row?.focus({preventScroll:true});
    row?.scrollIntoView({block:"center"});
  }
}).catch(report);
