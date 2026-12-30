import { useState } from "react";
import { type Item, download } from "./api";

type Task = { topic: string; done: boolean; minutes: number; date: string };
const stamp = (d: Date) => d.toISOString().replace(/[-:]/g, "").split(".")[0];
export function calendarFile(id: string, tasks: Task[], reminders: boolean) {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//AI Study Assist//Milo//EN",
  ];
  const now = stamp(new Date()) + "Z";
  tasks.forEach((t, i) => {
    if (t.done) return;
    const title = t.topic.replace(/[\r\n]/g, " ").replace(/([\\;,])/g, "\\$1");
    lines.push(
      "BEGIN:VEVENT",
      "UID:" + id + "-" + i + "@study.local",
      "DTSTAMP:" + now,
      "DTSTART;VALUE=DATE:" + t.date.replaceAll("-", ""),
      "SUMMARY:" + title + " (" + t.minutes + " min)",
    );
    if (reminders)
      lines.push(
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        "TRIGGER:-PT6H",
        "DESCRIPTION:Study session tomorrow",
        "END:VALARM",
      );
    lines.push("END:VEVENT");
  });
  return [...lines, "END:VCALENDAR", ""].join("\r\n");
}

export function Calendar({
  plan,
  reminders,
}: {
  plan: Item;
  reminders: boolean;
}) {
  const tasks: Task[] = plan.tasks;
  const dates = [...new Set(tasks.map((t) => t.date))].sort();
  const [week, setWeek] = useState(0);
  const days = dates.slice(week * 7, week * 7 + 7);
  const done = tasks.filter((t) => t.done).length;
  return (
    <section className="surface">
      <h3>
        {done} of {tasks.length} sessions complete
      </h3>
      <progress value={done} max={tasks.length} />
      <div className="row">
        <button disabled={!week} onClick={() => setWeek(week - 1)}>
          Previous
        </button>
        <b>
          Study days {week * 7 + 1}–{week * 7 + days.length}
        </b>
        <button
          disabled={week * 7 + 7 >= dates.length}
          onClick={() => setWeek(week + 1)}
        >
          Next
        </button>
      </div>
      <div className="days">
        {days.map((day) => {
          const group = tasks.filter((t) => t.date === day),
            d = new Date(day + "T12:00:00");
          return (
            <button
              key={day}
              className={group.every((t) => t.done) ? "active" : ""}
              onClick={() =>
                document
                  .getElementById("session-" + tasks.indexOf(group[0]))
                  ?.scrollIntoView({ block: "center" })
              }
            >
              <small>
                {d.toLocaleDateString(undefined, { weekday: "short" })}
              </small>
              <b>
                {d.toLocaleDateString(undefined, {
                  month: "short",
                  day: "numeric",
                })}
              </b>
              {group.reduce((a, t) => a + t.minutes, 0)}m
            </button>
          );
        })}
      </div>
      <button
        disabled={done === tasks.length}
        onClick={() =>
          download("revision.ics", calendarFile(plan.id, tasks, reminders))
        }
      >
        Export pending sessions {reminders ? "with reminders" : ""}
      </button>
      <p>
        Import into your calendar.{" "}
        {reminders ? "Reminders are set for 6 pm the evening before." : ""}{" "}
        Moving a session to a full day swaps equal-length unfinished sessions.
      </p>
    </section>
  );
}

export function Insights({ rows }: { rows: Item[] }) {
  const tasks: Task[] = rows
    .filter((r) => r.kind === "plan")
    .flatMap((r) => r.tasks);
  const reviews = rows.filter((r) => r.kind === "review");
  const answers = rows.filter((r) => r.kind === "attempt");
  const days = [
    ...new Set(
      answers.map((r) => new Date(r.created * 1000).toLocaleDateString()),
    ),
  ]
    .slice(0, 7)
    .reverse();
  return (
    <>
      <div className="grid">
        <article>
          <small>Completed plan minutes</small>
          <h2>{tasks.reduce((v, t) => v + (t.done ? t.minutes : 0), 0)}</h2>
        </article>
        <article>
          <small>Review days</small>
          <h2>
            {
              new Set(
                reviews.map((r) => new Date(r.created * 1000).toDateString()),
              ).size
            }
          </h2>
        </article>
        <article>
          <small>Good or easy ratings</small>
          <h2>
            {reviews.length
              ? Math.round(
                  (100 *
                    reviews.filter((r) => ["Good", "Easy"].includes(r.rating))
                      .length) /
                    reviews.length,
                ) + "%"
              : "—"}
          </h2>
        </article>
      </div>
      {days.length > 0 && (
        <section className="surface">
          <h3>Recent quiz accuracy</h3>
          {days.map((d) => {
            const a = answers.filter(
              (r) => new Date(r.created * 1000).toLocaleDateString() === d,
            );
            const n = a.filter((t) => t.correct).length;
            return (
              <label key={d}>
                {d} · {n}/{a.length} correct
                <progress max={a.length} value={n} />
              </label>
            );
          })}
        </section>
      )}
    </>
  );
}
