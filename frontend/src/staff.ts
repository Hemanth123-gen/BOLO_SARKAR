/** Staff pages (conversation log, officer view) send the staff PIN when the server has one (OFFICER_PIN).
 *  Without a PIN on the server, nothing is asked. The PIN is kept only for this browser tab. */
const KEY = "bs-staff-pin";
let declined = false;

export function askPinAgain() { declined = false; }

export async function staffFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const go = () => fetch(url, { ...init, headers: { ...(init.headers ?? {}), "X-Officer-Pin": sessionStorage.getItem(KEY) ?? "" } });
  let res = await go();
  for (let i = 0; res.status === 401 && !declined && i < 3; i++) {
    const pin = window.prompt("Staff PIN · సిబ్బంది పిన్ · स्टाफ पिन");
    if (pin === null) { declined = true; break; }
    sessionStorage.setItem(KEY, pin.trim());
    res = await go();
  }
  return res;
}

export async function staffDownload(url: string, filename: string) {
  const res = await staffFetch(url);
  if (!res.ok) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await res.blob());
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
