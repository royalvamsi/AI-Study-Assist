export interface Item {
  id: string;
  kind: string;
  name: string;
  created: number;
  favorite?: boolean;
  [key: string]: any;
}
export type State = { email: string; live: boolean; rows: Item[] };
export async function request(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
  signal?: AbortSignal,
) {
  const file = body instanceof FormData;
  const res = await fetch((import.meta.env.VITE_API_BASE || "/api") + path, {
    method,
    credentials: "include",
    signal,
    headers: file
      ? { "x-study": "1" }
      : { "x-study": "1", "Content-Type": "application/json" },
    body: file ? body : JSON.stringify(body),
  });
  if (!res.ok) {
    const msg = (await res.json().catch(() => ({}))).detail;
    throw Error(
      typeof msg === "string"
        ? msg
        : msg?.[0]?.msg || "Could not complete this request.",
    );
  }
  return res;
}
export async function api(path: string, body?: unknown, method?: string) {
  return (await request(path, body, method)).json();
}
export async function stream(
  body: unknown,
  signal: AbortSignal,
  emit: (type: string, value: any) => void,
) {
  const reader = (await request("/run", body, "POST", signal))
    .body!.pipeThrough(new TextDecoderStream())
    .getReader();
  let raw = "";
  let complete = false;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      raw += value;
      const events = raw.split("\n\n");
      raw = events.pop()!;
      for (const event of events) {
        const [type, data] = event.split("\n");
        if (type === "event: done") complete = true;
        emit(type.slice(7), JSON.parse(data.slice(6)));
      }
    }
    if (!complete)
      throw Error(
        "The connection ended before the task finished. Use Resume task to recover.",
      );
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
export function download(name: string, content: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
export const filters = {
  lowest_price: false,
  budget: 1500,
  days: 30,
  hours: 1,
  certificate: true,
  projects: false,
  beginner: false,
  topic: "Machine learning",
};
