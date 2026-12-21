import { $, api, report } from "./site.js";
const form = $("account");
if (location.hash === "#registered") form.before(Object.assign(document.createElement("p"),{textContent:"Account created. Sign in to continue."}));
for(const toggle of form.querySelectorAll(".reveal")){
  const input=$(toggle.getAttribute("aria-controls"));
  toggle.onclick=()=>{
    const reveal=input.type==="password";
    input.type=reveal?"text":"password";
    toggle.setAttribute("aria-pressed",String(reveal));
    toggle.title=reveal?"Hide password":"Show password";
  };
}
const confirmation=form.elements.confirm_password;
function feedback(input,status,message){
  input.setCustomValidity(message);
  input.setAttribute("aria-invalid",String(Boolean(message)));
  status.textContent=message;
}
function checkMatch(){
  if(!confirmation) return;
  const match=confirmation.value===form.elements.password.value;
  const status=$("matchStatus");
  feedback(confirmation,status,confirmation.value && !match?"Passwords do not match.":"");
  status.classList.toggle("match",Boolean(confirmation.value && match));
  if(confirmation.value && match) status.textContent="Passwords match.";
}
let sessionReady;
function prepareSession(){
  return sessionReady ??= api("session").catch(err=>{sessionReady=null;throw err;});
}
if(confirmation){
  form.elements.password.addEventListener("input",checkMatch);
  confirmation.addEventListener("input",checkMatch);
  for(const name of ["username","email"]){
    const input=form.elements[name],status=$(name+"Status");
    let timer;
    input.addEventListener("input",()=>{
      clearTimeout(timer);
      feedback(input,status,"");
      const value=input.value;
      if(!input.validity.valid || (name==="email" && !value.split("@")[1]?.includes("."))) return;
      timer=setTimeout(async()=>{
        try{
          await prepareSession();
          if(input.value!==value) return;
          const data=await api("register/availability",{[name]:value});
          if(input.value===value) feedback(input,status,data.message);
        }catch{
          // Registration still validates uniqueness if the early check fails.
        }
      },300);
    });
  }
}
form.addEventListener("submit",async event=>{
  event.preventDefault();
  checkMatch();
  if(!form.reportValidity()) return;
  report(null);
  const data = Object.fromEntries(new FormData(form));
  const submit = form.querySelector("button.primary");
  submit.disabled = true;
  try {
    if(confirmation) await prepareSession();
    await api(form.dataset.action,data);
    location.replace(data.identifier ? "/dashboard" : "/login#registered");
  } catch(err) {
    if(err.code==="identifier_taken" && err.fields){
      for(const [name,message] of Object.entries(err.fields)){
        const input=form.elements[name];
        if(input.value===data[name]) feedback(input,$(name+"Status"),message);
      }
    }else report(err);
    if (err.field) form.elements.namedItem(err.field)?.focus();
    submit.disabled = false;
  }
});
