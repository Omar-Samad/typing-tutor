import { $, api, report } from "./site.js";
api("dashboard").then(d=>{
  $("done").textContent = d.completed_count+" / "+d.total;
  $("percent").textContent = Math.floor(100*d.completed_count/d.total)+"%";
  $("tests").textContent = d.practice_count;
  if (d.resume_lesson_id) {
    $("resume").href = "/learning/"+d.resume_lesson_id;
    $("resume").textContent = (d.completed_count ? "Resume lesson " : "Start lesson ")+d.resume_lesson_id;
    $("resume").hidden = false;
  } else $("next").textContent = "Course complete. Revisit any lesson.";
}).catch(report);
