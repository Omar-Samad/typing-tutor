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
const saved=()=>text("#results","Saved to your account.");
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
 await click("form button");await page.waitForURL("**/dashboard");
 await text("#done","/ 120");
}
async function register(name){
 await goto("/register");
 for(const [key,value] of Object.entries({full_name:"Test Learner",username:name,email:name+"@example.test",password:"example pass",confirm_password:"bad"}))
   await on("[name="+key+"]").fill(value);
 await click("form button");
 assert.equal(await on("form").evaluate(f=>f.checkValidity()),false);
 await on("[name=confirm_password]").fill("example pass");
 await click("form button");await page.waitForURL("**/login#registered");
 await login(name);
}
try{
 await goto("/");await layout();await shot("landing");
 await goto("/learning");assert.ok(page.url().endsWith("/login"));
 await on("[name=identifier]").fill("missing");
 await on("[name=password]").fill("no");await click("form button");
 await on("#error").waitFor({state:"visible"});
 await register("learner_a");
 await layout();await shot("dashboard");
 console.log("PASS accounts, validation, protected routes, dashboard");
 await click("nav a[href='/learning']");
 await on(".lesson").first().waitFor();assert.equal(await on(".lesson").count(),120);
 assert.equal(await on(".hands img").count(),1);
 assert.equal(await on(".keyboard,.lit").count(),0);await layout();await shot("learning");
 await click(".lesson:first-of-type");
 await text("#target","ffff");await type("fx");
 assert.equal(await on(".good").count(),1);assert.equal(await on(".bad").count(),1);
 assert.equal(await on(".good").evaluate(n=>getComputedStyle(n).color),"rgb(255, 255, 255)");
 assert.equal(await on(".bad").evaluate(n=>getComputedStyle(n).color),"rgb(255, 100, 100)");
 assert.equal(await on(".current").evaluate(n=>getComputedStyle(n,"::before").backgroundColor),"rgb(233, 185, 73)");
 await page.keyboard.press("Backspace");assert.equal(await on(".bad").count(),0);
 assert.equal(await on("#target").evaluate(n=>n.dispatchEvent(new Event("paste",{cancelable:true}))),false);
 await click("#restart");await type("fffffffffx");await saved();await text("#results","Lesson passed");
 assert.equal(await on("#results button:has-text('Start personalized')").count(),0);
 await click("#results button:has-text('Try again')");
 await type("xxffffffff");await saved();await text("#results","Weak keys");
 await click("button:has-text('Skip')");await click("button:has-text('Try again')");
 await type("xxffffffff");await saved();await click("button:has-text('Start personalized')");
 await type(await on("#target").textContent());await saved();
 assert.equal(await on("#results button:has-text('Start personalized')").count(),0);
 await goto("/learning/71");await on(".current").waitFor();await shot("lesson");await layout();
 console.log("PASS catalog, static guide, feedback, paste, restart, pass/fail, adaptive skip and start");
 await goto("/learning/120");await on("#target .current").waitFor();
 await type("abc");await page.keyboard.press("Tab");assert.equal(await on("#target").evaluate(n=>document.activeElement===n),false);
 await goto("/practice");await text("#title","Practice typing");await on("#target .current").waitFor();
 await layout();await shot("practice");
 await click("[data-mode=words]");await click("#sizes button:has-text('Custom')");
 await on("#amount").fill("1001");assert.equal(await on("#amount").evaluate(n=>n.checkValidity()),false);
 await on("#amount").fill("3");await click("#settings button.primary");
 await on("#numbers").check();await on("#punctuation").check();
 const words=await on("#target").textContent();assert.match(words,/\d/);assert.match(words,/\.$/);
 let attempts=0;let firstId;
 await page.route("**/api/v1/results",async route=>{
   const id=route.request().postDataJSON().result_id;
   if(!attempts++){firstId=id;await route.fetch();return route.fulfill({status:503,json:{error:{message:"Test retry"}}});}
   assert.equal(id,firstId);await route.continue();
 });
 await type(words);await click("button:has-text('Retry save')");await saved();
 assert.equal(attempts,2);await page.unroute("**/api/v1/results");
 await shot("results");
 await goto("/practice");await click("#sizes button:has-text('Custom')");
 await on("#amount").fill("5");await click("#settings button.primary");await type("a");
 assert.equal(await on("#settings").isVisible(),false);
 await saved();
 console.log("PASS Words with flags, invalid limit, lost-response retry and timed expiry");
 await goto("/progress");await text("#summary","1 of 120");await text("#bests","3 words");
 assert.equal(await on("#history tbody tr").count(),6);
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
 await type("a");await click("#restart");await ready();assert.equal(await current(),first);
 assert.equal(await on("#clock").textContent(),"30.0s");
 await type("ab");await click("#advance");await ready();assert.notEqual(await current(),first);
 await click("[data-mode=passage]");await ready();
 assert.equal(await on("#flags").isVisible(),false);
 const sentence=await current();
 await type(sentence.slice(0,4));await click("#restart");await ready();assert.equal(await current(),sentence);
 await type(sentence);await saved();await text("#results","Personal best!");
 await click("#results button:has-text('Next Test')");await ready();assert.notEqual(await current(),sentence);
 await on("#difficulty").selectOption("hard");await ready();
 for(const kind of ["paragraphs","stories"]){
   await on("#content").selectOption(kind);await ready();
   const passage=await current();
   assert.ok(passage.length>100);await layout();await shot(kind);
   await type(passage.slice(0,Math.min(550,passage.length-1)));
   if(kind==="stories") assert.ok(await on("#target").evaluate(n=>n.scrollTop>0));
   await click("#restart");await ready();assert.equal(await current(),passage);
   await type(passage);await saved();await text("#results",kind);
   await click("#results button:has-text('Restart')");await ready();
 }
 await click("[data-mode=time]");await text("#error","Preview only");
 assert.equal(await on(".current").count(),0);
 // A read-only fixture checks the future native timed-text UI, never a score.
 await page.route("**/static/js/core/index.js",route=>route.fulfill({
   contentType:"text/javascript",body:`
   export {generateAdaptiveExercise} from "./adaptive.js";
   import {createEngine as real} from "./engine.js";
   export function createEngine(c){
     if(!c.text || c.practice?.mode!=="time") return real(c);
     const state={text:c.text,cursor:0,typed:"",status:"ready",remaining_ms:c.practice.amount*1000,
       stats:{wpm:0,total_attempts:0}};
     return {getState:()=>state,dispatch:()=>state,dispose(){}};
   }`
 }));
 await goto("/practice");await ready();
 await on("#content").selectOption("stories");await ready();
 await text("#clock","30.0s");assert.ok((await current()).length>100);
 await page.unroute("**/static/js/core/index.js");
 console.log("PASS fixture only: native timed story initial view");
 await goto("/progress");await text("#summary","1 of 120");await text("#history","stories");
 assert.equal(await on("#history tbody tr").count(),9);
 await on("#scope").selectOption("current");await click("[data-mode=passage]");
 await on("#difficulty").selectOption("easy");await text("#history","sentences");
 await goto("/leaderboard");await click("[data-mode=passage]");
 await on("#difficulty").selectOption("easy");await text("#ranking","learner_a");
 console.log("PASS passage saves, levels, long text, filters, skip, restart, timed authored guard");
 await click("#logout");await page.waitForURL("**/login");
 await register("learner_b");await goto("/progress");await text("#history","No saved");
 await click("#logout");await page.waitForURL("**/login");await login("learner_a");
 await text("#done","1 / 120");
 assert.deepEqual(errors,[]);
 console.log("PASS history, bests, leaderboard, sign out, isolation, responsive widths; "+process.env.BROWSER+" "+browser.version());
}catch(err){
 console.log(page.url(),await on("#error").textContent(),(await on("body").innerText()).slice(-350),errors);
 throw err;
}finally{await browser.close();}
