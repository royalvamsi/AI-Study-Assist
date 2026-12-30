import { useState, useEffect, useRef } from "react";
import { api, type Item } from "./api";
export function Practice({
  data,
  plan,
  refresh,
}: {
  data: Item;
  plan: () => void;
  refresh: () => void;
}) {
  const [index, set] = useState(0),
    [answer, show] = useState<any>(),
    [flip, turn] = useState(false);
  const quiz = data.kind === "quiz";
  const all = data.questions.map((_: unknown, i: number) => i) as number[];
  const [order, reorder] = useState<number[]>(all),
    [missed, mark] = useState<number[]>([]);
  const [timed, time] = useState(false),
    [seconds, tick] = useState(60);
  const current = order[index],
    q = data.questions[current];
  const touch = useRef(0),
    saving = useRef(false);
  function restart(ids: number[]) {
    set(0);
    reorder(ids);
    mark([]);
    show(undefined);
    turn(false);
    tick(60);
  }
  async function submit(value: string) {
    if (saving.current || answer) return;
    saving.current = true;
    try {
      const result = await edit({ answer: value });
      if (!result.correct) mark([...missed, current]);
      show(result);
    } finally {
      saving.current = false;
    }
  }
  useEffect(() => {
    if (!quiz || !timed || !q || answer) return;
    if (seconds === 0) {
      void submit("");
      return;
    }
    const timer = setTimeout(() => tick((v) => v - 1), 1000);
    return () => clearTimeout(timer);
  }, [timed, index, seconds, answer, q]);
  useEffect(() => {
    if (quiz || !q) return;
    function key(e: KeyboardEvent) {
      if (
        (e.target as HTMLElement)?.closest("button,input,textarea,select") ||
        e.repeat
      )
        return;
      if (e.code === "Space") {
        e.preventDefault();
        turn((v) => !v);
      }
      if (flip && /^[1-4]$/.test(e.key))
        void rate(["Again", "Hard", "Good", "Easy"][Number(e.key) - 1]);
    }
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  });
  async function rate(rating: string) {
    if (saving.current) return;
    saving.current = true;
    try {
      await edit({ rating });
      next();
    } finally {
      saving.current = false;
    }
  }
  async function edit(obj: object) {
    const result = await api(
      "/item/" + data.id,
      { index: current, ...obj },
      "PATCH",
    );
    refresh();
    return result;
  }
  function next() {
    turn(false);
    show(undefined);
    set(index + 1);
    tick(60);
  }
  if (!q)
    return (
      <article>
        <img alt="" src="/milo.svg#happy" width="112" />
        <h2>Session complete</h2>
        {quiz && (
          <button className="primary" onClick={plan}>
            Plan revision from results
          </button>
        )}
        {quiz && (
          <p>
            {order.length - missed.length} of {order.length} correct
          </p>
        )}
        {missed.length > 0 && (
          <button onClick={() => restart(missed)}>
            Retry missed questions
          </button>
        )}
        <button onClick={() => restart(all)}>Practice again</button>
      </article>
    );
  return (
    <article>
      <small>
        {index + 1} of {order.length}
      </small>
      <progress value={index + 1} max={order.length} />
      {quiz ? (
        <label>
          <input
            type="checkbox"
            checked={timed}
            onChange={() => {
              time(!timed);
              tick(60);
            }}
          />
          Timed practice{" "}
          {timed ? seconds + "s remaining" : "· 60s per question"}
        </label>
      ) : (
        <div className="row">
          <button
            onClick={() =>
              restart(
                all.filter(
                  (i) =>
                    !data.questions[i].due ||
                    data.questions[i].due <= Date.now() / 1000,
                ),
              )
            }
          >
            Due cards only
          </button>
          <small>Space to flip · 1–4 to rate</small>
        </div>
      )}
      {quiz ? (
        <>
          <h2>{q.front}</h2>
          {answer ? (
            <>
              {answer.assessment === "AI rubric" ? (
                <>
                  <b>AI rubric � {Math.round(answer.score * 100)}%</b>
                  <p>{answer.feedback}</p>
                  <blockquote>{answer.quote}</blockquote>
                  <small>
                    Review this assessment against your course material.
                  </small>
                </>
              ) : answer.coverage != null ? (
                <>
                  <b>
                    Key term coverage · {Math.round(answer.coverage * 100)}%
                  </b>
                  <p>
                    Self-check only. Review against the source below.{" "}
                    {answer.missing.length
                      ? "Missing terms: " + answer.missing.join(", ")
                      : ""}
                  </p>
                </>
              ) : (
                <b>{answer.correct ? "Correct" : "Answer · " + answer.back}</b>
              )}
              <p>{answer.explanation}</p>
              <p>
                {answer.source} · p. {answer.page}
              </p>
              <button className="primary" onClick={next}>
                Continue
              </button>
            </>
          ) : q.options.length ? (
            q.options.map((v: string) => (
              <button key={v} onClick={() => submit(v)}>
                {v}
              </button>
            ))
          ) : (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await submit(
                  String(new FormData(e.currentTarget).get("answer")),
                );
              }}
            >
              <input name="answer" required placeholder="Your answer" />
              <button>Check answer</button>
            </form>
          )}
        </>
      ) : (
        <>
          <button
            className={"flip " + (flip ? "turned" : "")}
            onTouchStart={(e) => {
              touch.current = e.touches[0].clientX;
            }}
            onTouchEnd={(e) => {
              const delta = e.changedTouches[0].clientX - touch.current;
              if (Math.abs(delta) > 65) {
                if (flip) void rate(delta > 0 ? "Good" : "Again");
                else turn(true);
              }
            }}
            onClick={() => turn(!flip)}
          >
            {flip ? q.back : q.front}
          </button>
          <p>
            {q.source}{" "}
            {q.due
              ? " · Review " + new Date(q.due * 1000).toLocaleString()
              : " · Tap to flip"}
          </p>
          <button
            onClick={() => {
              const front = prompt("Front", q.front),
                back = prompt("Back", q.back);
              if (front && back) edit({ front, back });
            }}
          >
            Edit card
          </button>
          {flip && (
            <div className="row">
              {["Again", "Hard", "Good", "Easy"].map((r) => (
                <button key={r} onClick={() => rate(r)}>
                  {r}
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </article>
  );
}
export function Analytics({ rows }: { rows: Item[] }) {
  const attempts = rows.filter((r) => r.kind === "attempt");
  const topics = [...new Set(attempts.map((a) => a.topic))];
  const reviews = rows.filter((r) => r.kind === "review");
  return (
    <>
      <p>
        {attempts.length} answers · {reviews.length} cards reviewed
      </p>
      {!topics.length && (
        <p>Answer a quiz to see your strengths and revision priorities.</p>
      )}
      {topics.map((t) => {
        const a = attempts.filter((v) => v.topic === t),
          n = a.filter((v) => v.correct).length;
        return (
          <article key={t}>
            <h3>{t}</h3>
            {n}/{a.length} correct ·{" "}
            {n / a.length < 0.75 ? "Review next" : "Keep practicing"}
            <progress value={n} max={a.length} />
          </article>
        );
      })}
      {reviews.slice(0, 10).map((r) => (
        <p key={r.id}>
          {new Date(r.created * 1000).toLocaleDateString()} · {r.rating}
        </p>
      ))}
    </>
  );
}
