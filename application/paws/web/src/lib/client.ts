const csrf = () => document.cookie.split("; ").find((c) => c.startsWith("csrftoken="))?.split("=")[1] ?? "";
export async function call<T = any>(path: string, method = "GET", body?: unknown, headers: Record<string, string> = {}) {
  if (method !== "GET" && !csrf()) await fetch("/api/v1/auth/csrf/", { credentials: "same-origin" });
  const r = await fetch(`/api/v1${path}`, { method, credentials: "same-origin",
    headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...(method !== "GET" ? { "X-CSRFToken": csrf() } : {}), ...headers },
    body: body ? JSON.stringify(body) : undefined });
  let data: any = null; try { data = await r.json(); } catch {}
  return { ok: r.ok, status: r.status, data: data as T };
}
export const safeNext = (n: string | null) => (n && n.startsWith("/") && !n.startsWith("//") ? n : "/");
export async function upload<T = any>(path: string, form: FormData) {
  if (!csrf()) await fetch("/api/v1/auth/csrf/", { credentials: "same-origin" });
  const r = await fetch(`/api/v1${path}`, { method: "POST", credentials: "same-origin", headers: { "X-CSRFToken": csrf() }, body: form });
  let data: any = null; try { data = await r.json(); } catch {}
  return { ok: r.ok, status: r.status, data: data as T };
}

/** Upload with a progress callback (fetch cannot report upload progress). */
export function uploadWithProgress<T = any>(path: string, form: FormData, onProgress?: (pct: number) => void, method = "POST"): Promise<{ ok: boolean; status: number; data: T }> {
  return new Promise(async (resolve) => {
    if (!csrf()) await fetch("/api/v1/auth/csrf/", { credentials: "same-origin" });
    const x = new XMLHttpRequest(); x.open(method, `/api/v1${path}`); x.withCredentials = true; x.setRequestHeader("X-CSRFToken", csrf());
    x.upload.onprogress = (e) => { if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100)); };
    x.onload = () => { let data: any = null; try { data = JSON.parse(x.responseText); } catch {} resolve({ ok: x.status >= 200 && x.status < 300, status: x.status, data }); };
    x.onerror = () => resolve({ ok: false, status: 0, data: { message: "The upload could not reach the server. Check your connection and try again." } as T });
    x.send(form);
  });
}
