import { $, api, report } from "./site.js";
api("progress").then(({completed_count,total})=>{
  $("done").textContent = completed_count ? completed_count+" / "+total+" complete" : total+" guided lessons";
}).catch(report);
