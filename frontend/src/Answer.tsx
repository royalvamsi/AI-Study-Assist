import Markdown from "react-markdown";
import gfm from "remark-gfm";
import math from "remark-math";
import katex from "rehype-katex";
import "katex/dist/katex.min.css";
import { Matches } from "./Resources";
import { download, type Item } from "./api";
export default function Answer({
  turn: t,
  open,
  run,
  change,
  preview,
}: {
  turn: Item;
  open: (kind: string, id: string) => void;
  run: (q: string) => void;
  change: (r: Item, v: object) => void;
  preview: (id: string, page: number) => void;
}) {
  return (
    <section className="answer">
      <h3 className="bubble">{t.question}</h3>
      <details open={!t.id}>
        <summary>✦ Milo · Activity</summary>
        {t.duration_ms != null && (
          <small>
            {t.model} · {t.duration_ms} ms total{" "}
            {t.usage?.requests > 0 && (
              <span>
                {" "}
                · {t.usage.requests} provider calls ·{" "}
                {t.usage.output == null
                  ? "usage unavailable"
                  : t.usage.input + " in / " + t.usage.output + " out"}{" "}
                {t.usage.estimated_usd != null &&
                  " · $" + t.usage.estimated_usd.toFixed(6)}
              </span>
            )}
          </small>
        )}
        {t.trace.map((a: any, i: number) => (
          <p key={i}>
            ✓ {a.label} · {a.elapsed} ms elapsed
          </p>
        ))}
      </details>
      {t.verification &&
        (!t.verification.referenced.length ||
          t.verification.invalid > 0 ||
          t.verification.unmatched_numbers.length > 0) && (
          <article role="status">
            <b>Check the source</b>
            <p>
              {!t.verification.referenced.length
                ? "This response has no valid inline citations. "
                : ""}
              {t.verification.invalid > 0
                ? "At least one source reference was invalid. "
                : ""}
              {t.verification.unmatched_numbers.length > 0
                ? "These numbers were not found verbatim in the cited text: " +
                  t.verification.unmatched_numbers.join(", ")
                : ""}
            </p>
          </article>
        )}
      <Markdown
        remarkPlugins={[gfm, math]}
        rehypePlugins={[katex]}
        components={{
          img: () => null,
          a: ({ children }) => <span>{children}</span>,
        }}
      >
        {t.answer}
      </Markdown>
      <div className="row">
        {t.sources.map((s: any, i: number) => (
          <button key={s.ref} onClick={() => preview(s.doc, s.page)}>
            [{i + 1}] {s.name} · p. {s.page}
          </button>
        ))}
      </div>
      {t.results.map((r: any, i: number) =>
        r.kind === "comparison" ? (
          <Matches key={i} rows={r.rows} />
        ) : (
          <button
            className="primary"
            key={i}
            onClick={() => open(r.kind, r.id)}
          >
            Open {r.kind === "deck" ? "flashcards" : r.kind}
          </button>
        ),
      )}
      {t.id && (
        <div className="row">
          <button onClick={() => navigator.clipboard.writeText(t.answer)}>
            Copy
          </button>
          <button onClick={() => change(t, { favorite: !t.favorite })}>
            {t.favorite ? "Unsave" : "Save"}
          </button>
          <button
            onClick={() => download("study.md", t.question + "\n\n" + t.answer)}
          >
            Export
          </button>
          <button
            onClick={() => {
              const q = prompt("Ask again", t.question);
              if (q) run(q);
            }}
          >
            Edit & retry
          </button>
          {["helpful", "unhelpful"].map((v) => (
            <button
              key={v}
              className={t.feedback === v ? "active" : ""}
              onClick={() => change(t, { feedback: v })}
            >
              {v}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
