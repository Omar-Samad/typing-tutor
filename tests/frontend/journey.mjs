import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const browser=await chromium.launch({channel:process.env.BROWSER||"chrome",headless:true});
const baseURL=process.argv[2];
const page=await browser.newPage({baseURL,viewport:{width:1366,height:850}});
page.setDefaultTimeout(12000);
await page.route("**/*",r=>r.request().url().startsWith(baseURL+"/")?r.continue():r.abort());
const errors=[];
page.on("pageerror",err=>errors.push(err.message));
page.on("console",msg=>{if(msg.type()==="error") console.log("Console:",msg.text());});
const on=selector=>page.locator(selector);
const click=selector=>on(selector).click();
const goto=path=>page.goto(path);
const text=async(selector,value)=>page.waitForFunction(([s,v])=>document.querySelector(s)?.textContent.includes(v),[selector,value]);
const type=async str=>{await on("#target").focus();await page.keyboard.type(str);};
async function saved(){
 await on('#results:not([hidden]) [role=status][aria-busy=false]').waitFor({state:"attached"});
 const summary=await on("#results").innerText();
 assert.doesNotMatch(summary,/Saved to your account|Not saved/);
 assert.ok(await on("#speed").isVisible());
 assert.ok(await on("#clock").isVisible());
 if(page.url().endsWith("/practice")){
   assert.doesNotMatch(summary,/Practice complete|personal best|personalized|Weak keys|Raw WPM|sentence-/i);
   assert.equal(await on("#title,#results h2,#results details").count(),0);
   assert.equal(await on("#target").isVisible(),false);
   for(const selector of ["#play","#settings","#restart","#advance","#results #metrics"]){
     assert.ok(await on(selector).isVisible(),selector);
   }
   assert.equal(await on("#results button").count(),0);
 }
 if(page.url().includes("/learning/")){
   assert.doesNotMatch(summary,/WPM|correct characters|seconds|errors|All lessons|View progress/);
   const lessonId=new URL(page.url()).pathname.split("/").pop();
   assert.equal(await on("#allLessons").getAttribute("href"),"/learning#lesson-"+lessonId);
   assert.equal(await on("#clockLabel").textContent(),"Elapsed");
 }
}
async function checkLessonView(){
 assert.equal(await on("#speed").isVisible(),false);
 assert.equal(await on("#clock").isVisible(),false);
 assert.equal(await on("#title,#tip,#completion,#liveAccuracy,.finger-cue,#finger").count(),0);
 assert.ok(await on("#instructions").isVisible());
 assert.match(await on("#mode").innerText(),/^lesson \d+ \/ 120$|^personalized exercise$/i);
 assert.doesNotMatch(await on("#exercise").innerText(),/Accuracy|Focus the text|Guided lesson/i);
}
async function checkNavigation(){
 const buttons=await on(".lesson-actions > *").evaluateAll(nodes=>nodes.map(n=>[n.id,n.getBoundingClientRect().x]));
 assert.deepEqual(buttons.map(([id])=>id),["previousLesson","restart","nextLesson"]);
 assert.ok(buttons[0][1]<buttons[1][1] && buttons[1][1]<buttons[2][1]);
 assert.ok((await on("#allLessons").boundingBox()).x < (await on("#mode").boundingBox()).x);
}
const shot=async name=>{if(process.env.SCREEN_DIR) await page.screenshot({path:process.env.SCREEN_DIR+"/"+name+".png"});};
async function layout(){
 for(const width of [375,768,1366]){
   await page.setViewportSize({width,height:850});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),page.url()+" overflow at "+width);
 }
}
async function login(name){
 await on("[name=identifier]").fill(name);
 await on("[name=password]").fill("example pass");
 await click("#account .primary");await page.waitForURL("**/dashboard");
 await text("#done","120");
}
async function register(name){
 await goto("/register");
 for(const [key,value] of Object.entries({full_name:"Test Learner",username:name,email:name+"@example.test",password:"example pass",confirm_password:"bad"}))
   await on("[name="+key+"]").fill(value);
 await text("#matchStatus","Passwords do not match.");
 for(const field of ["password","confirm_password"]){
   const toggle="button[aria-controls="+field+"]";
   await click(toggle);assert.equal(await on("#"+field).getAttribute("type"),"text");
   await click(toggle);assert.equal(await on("#"+field).getAttribute("type"),"password");
 }
 await click("#account .primary");
 assert.equal(await on("form").evaluate(f=>f.checkValidity()),false);
 await on("[name=confirm_password]").fill("example pass");
 await text("#matchStatus","Passwords match.");
 await on("#password").fill("changed password");await text("#matchStatus","do not match");
 await on("#password").fill("example pass");await text("#matchStatus","Passwords match.");
 if(name==="learner_b"){
   const endpoint="**/api/v1/register/availability";
   let release;
   const delay=new Promise(resolve=>{release=resolve;});
   await page.route(endpoint,async route=>{
     if(route.request().postDataJSON().username!=="learner_a") return route.continue();
     const response=await route.fetch();
     await delay;
     await route.fulfill({response});
   });
   const pending=page.waitForRequest(r=>r.url().endsWith("/availability") && r.postDataJSON().username==="learner_a");
   await on("[name=username]").fill("learner_a");await pending;
   await on("[name=username]").fill(name);
   const late=page.waitForResponse(r=>r.url().endsWith("/availability") && r.request().postDataJSON().username==="learner_a");
   release();await late;await page.unroute(endpoint);
   await on("[name=email]").fill("learner_a@example.test");
   await text("#emailStatus","already registered");
   assert.equal(await on("#usernameStatus").textContent(),"");
   await on("[name=username]").fill("LEARNER_A");
   await on("[name=email]").fill("learner_a@example.test");
   await text("#usernameStatus","already taken");await text("#emailStatus","already registered");
   await layout();await shot("conflicts");
   await on("[name=username]").fill(name);await on("[name=email]").fill(name+"@example.test");
   assert.equal(await on("form").evaluate(f=>f.checkValidity()),true);
 }
 await click("#account .primary");await page.waitForURL("**/login#registered");
 await login(name);
}
try{
 await goto("/");await layout();await shot("landing");
 await goto("/learning");assert.ok(page.url().endsWith("/login"));
 await on("[name=identifier]").fill("missing");
 await on("[name=password]").fill("no");await click("#account .primary");
 await on("#error").waitFor({state:"visible"});
 await register("learner_a");
 assert.doesNotMatch(await on("body").innerText(),/Welcome|Dashboard|Practice tests|Set up practice/i);
 assert.deepEqual(await on("main a").evaluateAll(links=>links.map(a=>a.pathname)),["/learning","/practice"]);
 await text("#done","120 guided lessons");
 await page.setViewportSize({width:375,height:812});await shot("home-mobile");
 await layout();await shot("dashboard");
 await click("main a[href='/practice']");await on("#target .current").waitFor();
 await click("nav a[href='/dashboard']");
 console.log("PASS accounts, validation, protected routes, dashboard");
 await on("main a[href='/learning']").press("Enter");
 await on(".lesson").first().waitFor();assert.equal(await on(".lesson").count(),120);
 assert.equal(await on(".hands img").count(),1);
 assert.equal(await on(".keyboard,.lit").count(),0);await layout();await shot("learning");
 await click(".lesson:first-of-type");
 await text("#target","ffff");await checkLessonView();await type("fx");
 await text("#instructions","left index finger");
 assert.doesNotMatch(await on("#instructions").innerText(),/return/i);
 await checkLessonView();await shot("typing-f");
 assert.equal(await on(".good").count(),1);assert.equal(await on(".bad").count(),1);
 assert.equal(await on(".good").evaluate(n=>getComputedStyle(n).color),"rgb(255, 255, 255)");
 assert.equal(await on(".bad").evaluate(n=>getComputedStyle(n).color),"rgb(255, 100, 100)");
 assert.equal(await on(".current").evaluate(n=>getComputedStyle(n,"::before").backgroundColor),"rgb(233, 185, 73)");
 await page.keyboard.press("Backspace");assert.equal(await on(".bad").count(),0);
 assert.equal(await on("#target").evaluate(n=>n.dispatchEvent(new Event("paste",{cancelable:true}))),false);
 await click("#restart");await type("fffffffffx");await saved();await text("#results","Lesson passed");
 await text("#accuracy","90.0%");
 assert.equal(await on("#previousLesson").count(),0);
 assert.equal(await on("#nextLesson").evaluate(n=>getComputedStyle(n).backgroundColor),"rgb(112, 220, 161)");
 assert.equal(await on("#results button:has-text('Start personalized')").count(),0);
 await click("#results #restart");
 await checkLessonView();
 await type("xxffffffff");await saved();await text("#results","Weak keys");
 await shot("retry");await layout();
 await click("#results summary");await click("button:has-text('Skip')");await click("#results #restart");
 await type("xxffffffff");await saved();await click("#results summary");await click("button:has-text('Start personalized')");
 await checkLessonView();
 await type(await on("#target").textContent());await saved();
 assert.equal(await on("#results button:has-text('Start personalized')").count(),0);
 await goto("/learning/71");await on(".current").waitFor();await shot("lesson");await layout();
 await text("#instructions","left pinky");
 await type("A");await checkLessonView();
 await page.keyboard.press("Backspace");await checkLessonView();
 console.log("PASS catalog, static guide, feedback, paste, restart, pass/fail, adaptive skip and start");
 await goto("/learning/120");await on("#target .current").waitFor();
 await type("abc");await page.keyboard.press("Tab");assert.equal(await on("#target").evaluate(n=>document.activeElement===n),false);
 await goto("/practice");await on("#target .current").waitFor();
 assert.equal(await on("#metrics").isVisible(),false);
 assert.equal(await on("#mode").isVisible(),false);
 assert.ok((await on(".modes").boundingBox()).y<(await on("#sizes").boundingBox()).y);
 await layout();await shot("practice");
 await click("[data-mode=words]");await click("#sizes button:has-text('Custom')");
 await on("#amount").fill("1001");assert.equal(await on("#amount").evaluate(n=>n.checkValidity()),false);
 await on("#amount").fill("3");await click("#settings button.primary");
 await on("#numbers").check();await on("#punctuation").check();
 const words=await on("#target").textContent();assert.match(words,/\d/);assert.match(words,/\.$/);
 await text("#practiceProgress","0/3 words");
 const firstWord=words.split(" ")[0];
 await type(firstWord);await text("#practiceProgress","1/3 words");
 await page.keyboard.press("Backspace");await text("#practiceProgress","0/3 words");
 await click("#restart");await text("#practiceProgress","0/3 words");
 const practiceLayout=async area=>Promise.all(["#settings",area,"#restart","#advance"].map(selector=>on(selector).boundingBox()));
 const beforeWords=await practiceLayout("#target");
 let attempts=0;let firstId;
 await page.route("**/api/v1/results",async route=>{
   const id=route.request().postDataJSON().result_id;
   if(!attempts++){firstId=id;await route.fetch();return route.fulfill({status:503,json:{error:{message:"Test retry"}}});}
   assert.equal(id,firstId);await route.continue();
 });
 await type(words);await click("button:has-text('Retry save')");await saved();
 assert.equal(attempts,2);await page.unroute("**/api/v1/results");
 await text("#practiceProgress","3/3 words");
 assert.deepEqual(await practiceLayout("#results"),beforeWords);
 await shot("results");
 await goto("/practice");await click("#sizes button:has-text('Custom')");
 await on("#amount").fill("5");await click("#settings button.primary");
 await on("#target .current").waitFor();
 const beforeTyping=await on("#settings").boundingBox();
 await type("a");
 assert.ok(await on("#settings").isVisible());
 assert.deepEqual(await on("#settings").boundingBox(),beforeTyping);
 assert.equal(await on("#amount").inputValue(),"5");
 await text("#practiceProgress","0:04 left");
 assert.equal(await on("#metrics").isVisible(),false);
 await saved();
 assert.deepEqual(await on("#settings").boundingBox(),beforeTyping);
 await text("#practiceProgress","0:00 left");
 console.log("PASS Words with flags, invalid limit, lost-response retry and timed expiry");
 await goto("/progress");await text("#summary","1 of 120");await text("#bests","3 words");
 assert.equal(await on("#history,#keys,#completed,#scope,#settings").count(),0);
 assert.equal(await on("#bar").evaluate(n=>n.value),1);
 assert.doesNotMatch(await on("main").innerText(),/History|Accuracy by key|Completed lessons:/i);
 await layout();await shot("progress");
 await goto("/leaderboard");await text("#ranking","No qualifying");
 await click("[data-mode=words]");await click("#sizes button:has-text('Custom')");await on("#amount").fill("3");
 await on("#numbers").check();await on("#punctuation").check();await click("#settings button.primary");
 await text("#ranking","learner_a");await layout();await shot("leaderboard");
 await goto("/practice");
 const ready=()=>on("#target .current").waitFor();
 const current=()=>on("#target").textContent();
 await ready();
 assert.equal(await on("#difficulty").inputValue(),"medium");
 await on("#difficulty").selectOption("easy");await ready();
 const first=await current();
 const row=await on("#target").evaluate(n=>{
   const top=n.firstElementChild.getBoundingClientRect().top;
   const length=Array.from(n.children).findIndex(c=>c.getBoundingClientRect().top>top+1);
   return {top,length,line:parseFloat(getComputedStyle(n).lineHeight),bottom:document.querySelector("#play").getBoundingClientRect().bottom};
 });
 assert.ok(row.length>0 && Math.abs(page.viewportSize().height-row.bottom)<row.line+13);
 await type(first.slice(0,row.length));
 assert.ok(Math.abs((await on("#target .current").boundingBox()).y-row.top)<1);
 assert.ok(await on("#target").evaluate(n=>n.scrollTop>0 && n.scrollHeight>n.clientHeight+n.scrollTop));
 await shot("timed-scroll");
 await page.keyboard.press("Backspace");
 assert.equal(await on("#target").evaluate(n=>n.scrollTop),0);
 await click("#restart");await ready();assert.equal(await current(),first);
 assert.equal(await on("#metrics").isVisible(),false);
 await type("ab");await click("#advance");await ready();assert.notEqual(await current(),first);
 assert.equal(await on("[data-mode=passage]").count(),0);
 await click("[data-mode=words]");await ready();
 await type("x ");await text("#practiceProgress","1/30 words");
 assert.equal(await on("#target .current").evaluate(n=>Array.from(n.parentNode.children).indexOf(n)),(await current()).indexOf(" ")+1);
 await page.keyboard.press("Backspace");await text("#practiceProgress","0/30 words");
 const sentenceRequest=page.waitForRequest(r=>r.url().includes("/practice/content/sentence-"));
 await on("#content").selectOption("sentences");await ready();
 const sentenceId=(await sentenceRequest).url().split("/").pop();
 assert.equal(await on("#pick,#item").count(),0);
 assert.equal(await on("#flags").isVisible(),false);
 await text("#practiceProgress","0/30 words");
 const sentence=await current();assert.equal(sentence.split(" ").length,30);
 await type(sentence.slice(0,4));await click("#restart");await ready();assert.equal(await current(),sentence);
 await type(sentence);await saved();
 await click("#advance");await ready();assert.notEqual(await current(),sentence);
 await on("#difficulty").selectOption("hard");await ready();
 for(const kind of ["paragraphs","stories"]){
   await on("#content").selectOption(kind);await ready();
   const passage=await current();
   assert.equal(passage.split(" ").length,30);await layout();await shot(kind);
   await type(passage.slice(0,Math.min(550,passage.length-1)));

   await click("#restart");await ready();assert.equal(await current(),passage);
   await type(passage);await saved();
   await click("#advance");await ready();assert.notEqual(await current(),passage);
 }
 await click("[data-mode=time]");await ready();
 await click("#sizes button:has-text('Custom')");
 await on("#amount").fill("5");await click("#settings button.primary");await ready();
 for(const kind of ["stories","sentences","paragraphs"]){
   await on("#content").selectOption(kind);await ready();
   assert.equal(await on("#error").isVisible(),false);
   const content=await current();
   assert.ok(await on("#target").evaluate(n=>n.scrollHeight>n.clientHeight));
   await type(content.slice(0,kind==="sentences"?160:12));
   assert.equal(await on("#metrics").isVisible(),false);
   await saved();await text("#clock","5.0s");
   await on("#settings").waitFor();
   await click("#advance");await ready();assert.notEqual(await current(),content);
 }
 console.log("PASS native timed stories, repeated sentences and paragraphs");
 await goto("/progress");await text("#summary","1 of 120");await text("#bests","sentences");
 await goto("/leaderboard");await click("[data-mode=words]");await on("#content").selectOption("sentences");
 await on("#difficulty").selectOption("easy");await text("#category","easy");
 await on("#item").selectOption(sentenceId);await text("#ranking","learner_a");
 console.log("PASS authored Words saves, levels, long text, filters, skip, restart, timed authored results");
 await click("#logout");await page.waitForURL("**/login");
 await register("learner_b");await goto("/progress");await text("#summary","0 of 120");
 await text("#bests","No qualifying practice scores yet.");
 await click("#logout");await page.waitForURL("**/login");await login("learner_a");
 await text("#done","1 / 120");
 await shot("resume");
 await click("main a[href='/learning']");
 await text("#lesson-2","Learn j");
 assert.equal(await on("main #resume, main a[href='#lessons']").count(),0);
 await click("#lesson-2");await text("#mode","Lesson 2 /");
 await text("#instructions","right index finger");await checkLessonView();
 await checkNavigation();
 await shot("lesson-j");await type("xxxxxjjjjj");await saved();
 await text("#results","Try again for 90% accuracy");
 assert.equal(await on("#restart").evaluate(n=>getComputedStyle(n).backgroundColor),"rgb(255, 100, 100)");
 assert.equal(await on("#nextLesson").evaluate(n=>getComputedStyle(n).backgroundColor),"rgb(73, 64, 43)");
 assert.equal(await on("#previousLesson").getAttribute("href"),"/learning/1");
 await checkNavigation();
 await page.setViewportSize({width:375,height:812});await checkNavigation();await shot("mobile-buttons");
 await shot("lesson-failed");await layout();
 await click("#nextLesson");await text("#mode","Lesson 3 /");
 await type("fj");await text("#instructions","either thumb");
 await goto("/learning/50");await click("#allLessons");await page.waitForURL("**/learning#lesson-50");
 await page.waitForFunction(()=>{
   const row=document.getElementById("lesson-50");
   return row && row===document.activeElement && row.getBoundingClientRect().top>=0 && row.getBoundingClientRect().bottom<=innerHeight;
 });
 await goto("/learning/2");await text("#target","jjjj");await type("jjjjjjjjjj");await saved();
 await shot("lesson-passed");await click("#previousLesson");await text("#mode","Lesson 1 /");
 await goto("/learning/94");await text("#instructions","left Shift");
 await goto("/learning/120");await ready();await type(await current());await saved();
 assert.equal(await on("#nextLesson").count(),0);
 assert.equal(await on("#previousLesson").getAttribute("href"),"/learning/119");
 // A running Flask process may have cached the previous template and curriculum.
 await page.route("**/learning/1",async route=>{
   const response=await route.fetch();
   const oldFooter='<div class="split"><div class="row"><button id="restart">Restart</button></div><a id="leave" href="/learning">All lessons</a></div>';
   await route.fulfill({response,body:(await response.text()).replace('</section><section id="results"',oldFooter+'</section><section id="results"')});
 });
 await page.route("**/api/v1/lessons/1",async route=>{
   const response=await route.fetch();
   const json=await response.json();
   json.data.lesson.instructions="Locate f on the keyboard. Return to home position after each reach.";
   await route.fulfill({response,json});
 });
 await goto("/learning/1");await ready();await text("#instructions","left index finger");
 assert.doesNotMatch(await on("#instructions").innerText(),/return/i);
 assert.equal(await on("#restart").count(),1);
 await type("fff");await click("#restart");await type("ffffffffff");await saved();
 await click("#nextLesson");await text("#mode","Lesson 2 /");
 assert.equal(await on("#error").isVisible(),false);
 console.log("PASS older lesson page and cached instructions, restart and advance");
 console.log("PASS single instruction, Shift, Space, result colors, failed advance, previous and final lesson");
 assert.deepEqual(errors,[]);
 console.log("PASS progress, bests, leaderboard, sign out, isolation, responsive widths; "+process.env.BROWSER+" "+browser.version());
}catch(err){
 console.log(page.url(),await on("#error").textContent(),(await on("body").innerText()).slice(-350),errors);
 throw err;
}finally{await browser.close();}
