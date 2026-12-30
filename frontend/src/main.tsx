import Evaluation from "./Evaluation";
import { Calendar, Insights } from "./Learning";
import { createRoot } from "react-dom/client";
import { useEffect, useState, useRef, lazy, Suspense } from "react";
import {
  House,
  MessagesSquare,
  LibraryBig,
  Brain,
  Layers,
  CalendarDays,
  Compass,
  ChartNoAxesColumn,
  Settings,
  ArrowUp,
  Plus,
  Menu,
  Sun,
  Moon,
  Trash2,
  PanelLeft,
  ArrowUpRight,
} from "lucide-react";
import "@fontsource-variable/manrope";
import "./studio.css";
import { api, download, filters, stream, type Item, type State } from "./api";
import Access from "./Access";
import Resources from "./Resources";
import { Practice, Analytics } from "./Practice";
const Answer = lazy(() => import("./Answer"));
const pages = [
  "Home",
  "Ask Milo",
  "Library",
  "Quizzes",
  "Flashcards",
  "Planner",
  "Resource Explorer",
  "Progress",
  "Settings",
];
const icons = [
  House,
  MessagesSquare,
  LibraryBig,
  Brain,
  Layers,
  CalendarDays,
  Compass,
  ChartNoAxesColumn,
  Settings,
];
const kinds = ["", "turn", "document", "quiz", "deck", "plan"];
const modes = [
  "Auto",
  "Ask",
  "Explain",
  "Summarize",
  "Compare",
  "Quiz",
  "Flashcards",
  "Plan",
  "Explore",
];
function App() {
  const [state, load] = useState<State | null>(),
    [error, fail] = useState("");
  const [dark, theme] = useState(localStorage.theme === "dark");
  async function refresh() {
    try {
      load(await api("/state"));
    } catch (e) {
      if (String(e).includes("sign in")) load(null);
      else fail(String(e));
    }
  }
  useEffect(() => {
    refresh();
    function rejected(e: PromiseRejectionEvent) {
      fail(String(e.reason));
    }
    window.addEventListener("unhandledrejection", rejected);
    return () => window.removeEventListener("unhandledrejection", rejected);
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  return (
    <>
      {error && (
        <button className="toast" role="alert" onClick={() => fail("")}>
          {error} ×
        </button>
      )}
      {state === undefined ? (
        <main>Opening workspace…</main>
      ) : state ? (
        <Workspace
          key={state.email}
          state={state}
          refresh={refresh}
          fail={fail}
          toggle={() => theme(!dark)}
          dark={dark}
        />
      ) : (
        <Access refresh={refresh} />
      )}
    </>
  );
}
function Workspace({
  state,
  refresh,
  fail,
  toggle,
  dark,
}: {
  state: State;
  refresh: () => Promise<void>;
  fail: (e: string) => void;
  toggle: () => void;
  dark: boolean;
}) {
  const [page, setPage] = useState(0),
    [id, select] = useState(""),
    [menu, expand] = useState(false),
    [small, collapse] = useState(false);
  const [scope, scopeTo] = useState<string[]>([]),
    [q, ask] = useState(""),
    [mode, using] = useState("Auto"),
    [thread, chat] = useState<string>(crypto.randomUUID());
  const [pending, update] = useState<Item>(),
    [filter, find] = useState(""),
    [preview, view] = useState<Item>(),
    [busy, uploading] = useState(false);
  const [criteria, limit] = useState(filters),
    [difficulty, level] = useState("Medium"),
    [format, choose] = useState("Choice"),
    [count, amount] = useState(5),
    [blocked, exclude] = useState("");
  const [report, display] = useState<any>();
  const abort = useRef<AbortController | null>(null);
  const rows = state.rows,
    of = (kind: string) => rows.filter((x) => x.kind === kind),
    docs = of("document"),
    profile = of("profile")[0],
    selected = rows.find((x) => x.id === id);
  const active = docs.some((d) =>
    ["Uploaded", "Extracting"].includes(d.status),
  );
  useEffect(() => {
    if (active) {
      const timer = setTimeout(refresh, 1400);
      return () => clearTimeout(timer);
    }
  }, [active, rows]);
  function go(p: number, key = "") {
    setPage(p);
    expand(false);
    select(key);
    find("");
    window.scrollTo(0, 0);
  }
  function open(kind: string, key: string) {
    go(kinds.indexOf(kind), key);
  }
  async function change(r: Item, v: object) {
    await api("/item/" + r.id, v, "PATCH");
    await refresh();
  }
  async function del(r: Item) {
    if (
      confirm(
        "Delete this item? Saved chat excerpts remain until deleted separately.",
      )
    ) {
      await api("/item/" + r.id, undefined, "DELETE");
      scopeTo(scope.filter((x) => x !== r.id));
      select("");
      await refresh();
    }
  }
  async function files(list: FileList | null) {
    uploading(true);
    try {
      for (const file of Array.from(list || [])) {
        const form = new FormData();
        form.set("file", file);
        await api("/upload", form);
        await refresh();
      }
    } finally {
      uploading(false);
    }
  }
  async function show(key: string, n = 0) {
    const r = await api("/document/" + key);
    view({ ...r, chunks: r.chunks?.filter((c: any) => !n || c.page === n) });
  }
  async function run(question: string, action = mode, saved?: any) {
    if (!question.trim()) return;
    if (abort.current) {
      fail("Wait for the current answer to finish or stop it in Ask Milo.");
      return;
    }
    go(1);
    if (saved) {
      chat(saved.thread);
      scopeTo(saved.documents);
    }
    ask("");
    const c = new AbortController();
    abort.current = c;
    const t = {
      question,
      answer: "",
      sources: [],
      trace: [],
      results: [],
    } as unknown as Item;
    update(t);
    try {
      await stream(
        {
          question,
          request_id: crypto.randomUUID(),
          thread,
          mode: action,
          documents: scope,
          criteria,
          count,
          format,
          difficulty,
          blocked: blocked
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
          ...saved,
        },
        c.signal,
        (type, data) => {
          if (type === "error") throw Error(data);
          if (type === "token") t.answer += data;
          if (type === "sources") t.sources = data;
          if (type === "progress") t.trace.push(data);
          update({ ...t });
        },
      );
    } catch (e) {
      fail(c.signal.aborted ? "Stopped generation" : String(e));
    } finally {
      try {
        await refresh();
      } finally {
        abort.current = null;
        update(undefined);
      }
    }
  }
  const composer = (
    <form
      className="composer"
      onSubmit={(e) => {
        e.preventDefault();
        run(q);
      }}
    >
      <textarea
        aria-label="Question"
        placeholder="What would you like to learn?"
        rows={2}
        value={q}
        onChange={(e) => ask(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            run(q);
          }
        }}
      />
      <div className="row">
        <button
          type="button"
          className="icon"
          aria-label="Choose notes"
          onClick={() => go(2)}
        >
          <Plus />
        </button>
        <select
          aria-label="Learning mode"
          value={mode}
          onChange={(e) => using(e.target.value)}
        >
          {modes.map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        <small>{scope.length ? scope.length + " selected" : "All notes"}</small>
        {pending ? (
          <button
            type="button"
            className="send"
            onClick={() => abort.current?.abort()}
          >
            Stop
          </button>
        ) : (
          <button className="send" aria-label="Send">
            <ArrowUp />
          </button>
        )}
      </div>
    </form>
  );
  function list(data: Item[]) {
    return data.map((r) => (
      <article className="line" key={r.id}>
        {r.kind === "document" && (
          <input
            aria-label={"Select " + r.name}
            type="checkbox"
            checked={scope.includes(r.id)}
            onChange={() =>
              scopeTo(
                scope.includes(r.id)
                  ? scope.filter((x) => x !== r.id)
                  : [...scope, r.id],
              )
            }
          />
        )}
        <button
          className="plain"
          onClick={() => {
            if (r.kind === "document") show(r.id);
            else if (r.kind === "turn") {
              chat(r.thread);
              scopeTo(
                r.documents.filter((d: string) => docs.some((x) => x.id === d)),
              );
              go(1);
            } else open(r.kind, r.id);
          }}
        >
          <b>{r.name || r.question}</b>
          <small>
            {r.status || r.kind} ·{" "}
            {new Date(r.created * 1000).toLocaleDateString()}
          </small>
        </button>
        <button
          aria-label="Rename"
          onClick={() => {
            const name = prompt("Rename", r.name || r.question);
            if (name) change(r, { name });
          }}
        >
          Edit
        </button>
        <button className="icon" aria-label="Delete" onClick={() => del(r)}>
          <Trash2 />
        </button>
      </article>
    ));
  }
  const search = (
    <input
      type="search"
      placeholder="Search"
      value={filter}
      onChange={(e) => find(e.target.value)}
    />
  );
  const filtered = (kind: string) =>
    of(kind).filter((r) =>
      [r.name, r.question, r.answer]
        .join(" ")
        .toLowerCase()
        .includes(filter.toLowerCase()),
    );
  const tools = [2, 3, 4, 5];
  return (
    <div
      className={"shell " + (menu ? "shown " : "") + (small ? "compact" : "")}
    >
      <aside>
        <div className="brand">
          <span>✦</span>
          <strong>AI Study Assist</strong>
        </div>
        {pages.map((p, i) => {
          const Icon = icons[i];
          return (
            <button
              key={p}
              aria-label={p}
              className={page === i ? "active" : ""}
              onClick={() => go(i)}
            >
              <Icon />
              <strong>{p}</strong>
            </button>
          );
        })}
        <button className="account" onClick={() => go(8)}>
          <b>{state.email[0].toUpperCase()}</b>
          <strong>{profile?.name || state.email.split("@")[0]}</strong>
        </button>
      </aside>
      {menu && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => expand(false)}
        />
      )}
      <main>
        <header>
          <button
            className="icon mobile"
            aria-label="Menu"
            onClick={() => expand(true)}
          >
            <Menu />
          </button>
          <button
            className="icon desktop"
            aria-label="Collapse sidebar"
            onClick={() => collapse(!small)}
          >
            <PanelLeft />
          </button>
          <b>{pages[page]}</b>
          <small>{state.live ? "Groq configured" : "Local excerpts"}</small>
          <button className="icon" aria-label="Theme" onClick={toggle}>
            {dark ? <Sun /> : <Moon />}
          </button>
        </header>
        <div className="content">
          {page === 0 ? (
            <>
              <section className="hero">
                <div>
                  <small>✦ STUDY WITH MILO</small>
                  <h1>
                    Hi,{" "}
                    {profile?.name?.split(" ")[0]?.slice(0, 12) ||
                      state.email
                        .split("@")[0]
                        .replace(/\d+$/, "")
                        .slice(0, 10)
                        .replace(/^./, (s) => s.toUpperCase()) ||
                      "there"}
                    !<br />
                    Let’s learn<span>.</span>
                  </h1>
                </div>
                <img
                  className="milo"
                  src={pending ? "/milo.svg#thinking" : "/milo.svg"}
                  alt="Milo"
                />
              </section>
              {composer}
              <h2>Study tools</h2>
              <div className="tools">
                {tools.map((n, i) => {
                  const Icon = icons[n];
                  return (
                    <button key={n} onClick={() => go(n)}>
                      <Icon />
                      <ArrowUpRight />
                      <b>
                        {
                          [
                            "Upload notes",
                            "Take a quiz",
                            "Flashcards",
                            "Study plan",
                          ][i]
                        }
                      </b>
                    </button>
                  );
                })}
              </div>
              <h2>Continue studying</h2>
              {of("deck")
                .filter((d) =>
                  d.questions.some(
                    (q: any) => q.due && q.due <= Date.now() / 1000,
                  ),
                )
                .map((d) => (
                  <button key={d.id} onClick={() => open("deck", d.id)}>
                    Due now · {d.name}
                  </button>
                ))}
              {profile?.exam && <p>Next exam · {profile.exam}</p>}
              {of("plan")
                .slice(0, 1)
                .map((p) => (
                  <button key={p.id} onClick={() => open("plan", p.id)}>
                    {p.tasks.find((a: any) => !a.done)?.topic ||
                      "Plan completed"}{" "}
                    →
                  </button>
                ))}
              {list(rows.filter((r) => kinds.includes(r.kind)).slice(0, 3))}
              {!docs.length && (
                <article>
                  <h3>Start with your notes</h3>
                  <p>Upload a chapter and ask Milo to make a practice quiz.</p>
                  <button onClick={() => go(2)}>Open library →</button>
                </article>
              )}
            </>
          ) : (
            <h1>{pages[page]}</h1>
          )}
          {page === 1 && (
            <>
              {of("run")
                .filter((r) => r.status !== "complete")
                .map((r) => (
                  <article key={r.id}>
                    <b>{r.goal.question}</b>
                    <p>{r.status}</p>
                    <button
                      disabled={!!pending}
                      onClick={() => run(r.goal.question, r.goal.mode, r.goal)}
                    >
                      Resume task
                    </button>
                    <button onClick={() => del(r)}>Dismiss</button>
                  </article>
                ))}

              <div className="row">
                <button onClick={() => chat(crypto.randomUUID())}>
                  + New chat
                </button>
                <details>
                  <summary>History & saved</summary>
                  {search}
                  {list(
                    filtered("turn").sort(
                      (a, b) => Number(!!b.favorite) - Number(!!a.favorite),
                    ),
                  )}
                </details>
              </div>
              {!of("turn").some((t) => t.thread === thread) && !pending && (
                <div className="empty">
                  <img
                    className="milo"
                    src={
                      pending
                        ? "/milo.svg#thinking"
                        : page === 1
                          ? "/milo.svg#reading"
                          : "/milo.svg"
                    }
                    alt="Milo"
                  />
                  <h2>What’s on your mind?</h2>
                  <p>
                    {state.live
                      ? "Selected notes and recent messages may be sent to Groq."
                      : "Local mode finds passages in your notes. Generated explanations need a Groq key."}
                  </p>
                </div>
              )}
              <Suspense fallback="Loading answers…">
                {[
                  ...of("turn")
                    .filter((t) => t.thread === thread)
                    .reverse(),
                  ...(pending ? [pending] : []),
                ].map((t) => (
                  <Answer
                    turn={t}
                    key={t.id || "pending"}
                    run={run}
                    open={open}
                    change={change}
                    preview={show}
                  />
                ))}
              </Suspense>
              {composer}
            </>
          )}
          {page === 2 && (
            <>
              <label
                className="drop"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  files(e.dataTransfer.files);
                }}
              >
                <LibraryBig />
                <h3>
                  {busy ? "Uploading…" : "Drop notes here or choose files"}
                </h3>
                PDF, DOCX, PPTX, TXT, MD or images · 10 MB each
                <input
                  type="file"
                  multiple
                  onChange={(e) => files(e.target.files)}
                />
              </label>
              {search}
              {list(filtered("document"))}
              <button className="primary" onClick={() => go(1)}>
                Ask Milo · {scope.length || "All"} notes
              </button>
            </>
          )}
          {[3, 4, 5].includes(page) &&
            (!selected ? (
              <>
                <form
                  className="surface"
                  onSubmit={(e) => {
                    e.preventDefault();
                    run(
                      q ||
                        [
                          "",
                          "",
                          "",
                          "Quiz me on my notes",
                          "Make flashcards",
                          "Plan my revision",
                        ][page],
                      modes[page + 2],
                    );
                  }}
                >
                  <label>
                    Topic or goal
                    <input
                      value={q}
                      placeholder="Use my selected notes"
                      onChange={(e) => ask(e.target.value)}
                    />
                  </label>
                  {page === 5 ? (
                    <>
                      <div className="grid">
                        {(["days", "hours"] as const).map((k) => (
                          <label key={k}>
                            {k === "days" ? "Days" : "Hours per day"}
                            <input
                              type="number"
                              required
                              min={k === "days" ? 1 : 0.25}
                              max={k === "days" ? 365 : 16}
                              step={k === "days" ? 1 : 0.25}
                              value={criteria[k]}
                              onChange={(e) =>
                                limit({ ...criteria, [k]: +e.target.value })
                              }
                            />
                          </label>
                        ))}
                      </div>
                      <label>
                        Skip dates
                        <input
                          placeholder="YYYY-MM-DD, YYYY-MM-DD"
                          value={blocked}
                          onChange={(e) => exclude(e.target.value)}
                        />
                      </label>
                    </>
                  ) : (
                    <div className="grid">
                      {page === 3 && (
                        <label>
                          Difficulty
                          <select
                            value={difficulty}
                            onChange={(e) => level(e.target.value)}
                          >
                            <option>Adaptive</option>
                            <option>Easy</option>
                            <option>Medium</option>
                            <option>Hard</option>
                          </select>
                        </label>
                      )}
                      <label>
                        Items
                        <input
                          type="number"
                          min={1}
                          max={20}
                          value={count}
                          onChange={(e) => amount(+e.target.value)}
                        />
                      </label>
                      {page === 3 && (
                        <label>
                          Question type
                          <select
                            value={format}
                            onChange={(e) => choose(e.target.value)}
                          >
                            <option>Choice</option>
                            <option>True/false</option>
                            <option>Fill blank</option>
                            <option>Short answer</option>
                          </select>
                        </label>
                      )}
                    </div>
                  )}
                  {pending && (
                    <p role="status">
                      Waiting for Milo to finish your current request…
                    </p>
                  )}
                  <button className="primary" disabled={!!pending}>
                    Create {["", "", "", "quiz", "flashcards", "plan"][page]}
                  </button>
                </form>
                {page === 4 && (
                  <button
                    onClick={async () => {
                      const front = prompt("Question"),
                        back = prompt("Answer");
                      if (front && back) {
                        await api("/card", { front, back });
                        refresh();
                      }
                    }}
                  >
                    + Manual card
                  </button>
                )}
                {search}
                {list(filtered(kinds[page]))}
              </>
            ) : (
              <>
                <button onClick={() => select("")}>← All {pages[page]}</button>
                <h2>{selected.name}</h2>
                {page === 5 && (
                  <Calendar
                    key={id}
                    plan={selected}
                    reminders={profile?.reminders}
                  />
                )}
                {page === 5 ? (
                  selected.tasks.map((t: any, i: number) => (
                    <article id={"session-" + i} key={i} className="row">
                      <label>
                        <input
                          type="checkbox"
                          checked={t.done}
                          onChange={() => change(selected, { index: i })}
                        />
                        {t.topic} · {t.minutes} min
                      </label>
                      <input
                        type="date"
                        aria-label={"Reschedule " + t.topic}
                        value={t.date}
                        onChange={(e) =>
                          change(selected, { index: i, date: e.target.value })
                        }
                      />
                    </article>
                  ))
                ) : (
                  <Practice
                    key={id}
                    data={selected}
                    refresh={refresh}
                    plan={() =>
                      run("Plan revision using my quiz mistakes", "Plan")
                    }
                  />
                )}
              </>
            ))}
          {page === 6 && <Resources />}
          {page === 7 && (
            <>
              <Insights rows={rows} />
              <Analytics rows={rows} />
            </>
          )}
          {page === 8 && (
            <>
              <form
                className="surface"
                onSubmit={async (e) => {
                  e.preventDefault();
                  await api("/profile", {
                    ...Object.fromEntries(new FormData(e.currentTarget)),
                    personalize: new FormData(e.currentTarget).has(
                      "personalize",
                    ),
                    reminders: new FormData(e.currentTarget).has("reminders"),
                  });
                  await refresh();
                  go(0);
                }}
              >
                {["name", "goals", "style", "exam"].map((k, i) => (
                  <label key={k}>
                    {
                      [
                        "Preferred name",
                        "Learning goals",
                        "Explanation style",
                        "Exam date",
                      ][i]
                    }
                    <input
                      type={i === 3 ? "date" : "text"}
                      name={k}
                      defaultValue={profile?.[k]}
                    />
                  </label>
                ))}
                <label>
                  <input
                    type="checkbox"
                    name="personalize"
                    defaultChecked={profile?.personalize ?? true}
                  />
                  Use previous messages, goals and results to personalize
                  answers and plans
                </label>
                <p>
                  <label>
                    <input
                      type="checkbox"
                      name="reminders"
                      defaultChecked={profile?.reminders}
                    />
                    Add reminders to exported calendar events
                  </label>
                </p>
                <button className="primary">Save preferences</button>
              </form>
              <details>
                <summary>Manage saved history</summary>
                {["turn", "attempt", "review", "profile"].map((k, i) => (
                  <button
                    key={k}
                    onClick={async () => {
                      if (confirm("Permanently clear these records?")) {
                        await api("/history/" + k, undefined, "DELETE");
                        await refresh();
                        go(0);
                      }
                    }}
                  >
                    Clear{" "}
                    {["chats", "quiz history", "review log", "profile"][i]}
                  </button>
                ))}
              </details>
              <div className="row">
                <button onClick={toggle}>Switch theme</button>
                <button
                  onClick={async () =>
                    download("study.json", JSON.stringify(await api("/export")))
                  }
                >
                  Export data
                </button>
                <button
                  onClick={async () => {
                    await api("/logout", {});
                    refresh();
                  }}
                >
                  Sign out
                </button>
                <button
                  onClick={async () => {
                    if (
                      confirm(
                        "Permanently delete your account and all study data?",
                      )
                    ) {
                      await api("/account", undefined, "DELETE");
                      refresh();
                    }
                  }}
                >
                  Delete account
                </button>
              </div>
              <details>
                <summary>Developer evaluation</summary>
                <button
                  onClick={async () => {
                    const token = prompt("Admin token");
                    if (token) {
                      const res = await fetch("/api/evaluation", {
                        headers: { "x-admin": token },
                      });
                      if (!res.ok) throw Error("Admin access required");
                      display(await res.json());
                    }
                  }}
                >
                  Load admin report
                </button>
                {report && (
                  <>
                    <button
                      onClick={() =>
                        download("results.json", JSON.stringify(report))
                      }
                    >
                      Export JSON
                    </button>
                    <Evaluation report={report} />
                  </>
                )}
              </details>
            </>
          )}
        </div>
      </main>
      <nav>
        {[0, 1, 2, 5].map((n) => {
          const Icon = icons[n];
          return (
            <button
              key={n}
              className={n === page ? "active" : ""}
              onClick={() => go(n)}
            >
              <Icon />
              {pages[n]}
            </button>
          );
        })}
      </nav>
      {preview && (
        <dialog
          ref={(d) => {
            if (d && !d.open) d.showModal();
          }}
          onClose={() => view(undefined)}
        >
          <button onClick={() => view(undefined)}>Close</button>
          <h2>{preview.name}</h2>
          {preview.chunks?.map((c: any) => (
            <section key={c.ref}>
              <b>
                Page {c.page} {c.ocr ? "· OCR" : ""}
              </b>
              <p>{c.text}</p>
            </section>
          ))}
        </dialog>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
