// Refresh private pages restored from the back-forward cache.
window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
export const $ = id => document.getElementById(id);
export function el(tag, value, style) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (style) node.className = style;
  return node;
}
export function report(err) {
  const box = $("error");
  box.hidden = !err;
  box.textContent = err?.message || "";
  if (err) box.focus();
}
let session;
export async function api(path, body) {
  const write = body !== undefined;
  if (write && !session) await api("session");
  const headers = write ? {"Content-Type":"application/json","X-CSRF-Token":session.csrf_token} : {};
  const response = await fetch("/api/v1/"+path, {
    method: write ? "POST" : "GET", headers, credentials:"same-origin", cache:"no-store",
    body: write ? JSON.stringify(body) : undefined
  });
  const payload = await response.json().catch(()=>({}));
  if (response.status === 401 && path !== "login") location.replace("/login");
  if (!response.ok) throw Object.assign(new Error(payload.error?.message || "Request failed. Please retry."), payload.error);
  if (payload.data.csrf_token) session = payload.data;
  return payload.data;
}
$("logout")?.addEventListener("click", async () => {
  try { await api("logout",{}); location.replace("/login"); } catch(err) { report(err); }
});
if ($("logout")) api("session").then(data=>{
  if (!data.user || data.user.username !== document.querySelector(".username").textContent) location.reload();
}).catch(report);
