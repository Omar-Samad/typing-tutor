import { $, api, report } from "./site.js";
const form = $("account");
if (location.hash === "#registered") form.before(Object.assign(document.createElement("p"),{textContent:"Account created. Sign in to continue."}));
form.addEventListener("input",()=>form.elements.confirm_password?.setCustomValidity(""));
form.addEventListener("submit",async event=>{
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  if ("confirm_password" in data && data.password !== data.confirm_password) {
    form.elements.confirm_password.setCustomValidity("Passwords must match.");
    form.reportValidity();
    return;
  }
  const submit = form.querySelector("button");
  submit.disabled = true;
  try {
    await api(form.dataset.action,data);
    location.replace(data.identifier ? "/dashboard" : "/login#registered");
  } catch(err) {
    report(err);
    if (err.field) form.elements.namedItem(err.field)?.focus();
    submit.disabled = false;
  }
});
