import { test, expect, vi } from "vitest";
import { stream } from "./api";
test("one request can carry multiple split events", async () => {
  const mock = vi.fn(
    async () =>
      new Response(
        new ReadableStream({
          start(c) {
            for (const s of [
              "event: token\nda",
              'ta: "hi"\n\nevent: done\ndata: {}\n\n',
            ])
              c.enqueue(new TextEncoder().encode(s));
            c.close();
          },
        }),
      ),
  );
  vi.stubGlobal("fetch", mock);
  const emit = vi.fn();
  await stream({}, new AbortController().signal, emit);
  expect(mock).toHaveBeenCalledTimes(1);
  expect(emit.mock.calls).toEqual([
    ["token", "hi"],
    ["done", {}],
  ]);
});

test("truncated stream is reported instead of silent success", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response('event: token\ndata: "partial"\n\n')),
  );
  await expect(
    stream({}, new AbortController().signal, () => {}),
  ).rejects.toThrow("connection ended");
});
