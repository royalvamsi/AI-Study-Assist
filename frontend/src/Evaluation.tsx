import { useState } from "react";
import { download } from "./api";
type Result = {
  category: string;
  id: string;
  passed: boolean | null;
  prompt: string;
  ms: number;
  expected: unknown;
  actual: unknown;
};
type Report = {
  version: string;
  git: string;
  scope: string;
  cases: Result[];
  p95_ms: number;
};
export default function Evaluation({ report }: { report: Report }) {
  const [filter, set] = useState("");
  if (!report.cases)
    return <p>Run the offline evaluation to generate a report.</p>;
  const group = report.cases.filter((c) => !filter || c.category === filter);
  const count = group.filter((c) => c.passed === true).length;
  return (
    <article>
      <h2>{report.version}</h2>
      <p>
        {report.scope} · {report.git}
      </p>
      <label>
        Task category
        <select onChange={(e) => set(e.target.value)}>
          <option value="">All</option>
          {Array.from(new Set(report.cases.map((c) => c.category))).map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </label>
      <h3>
        {count} of {group.length} passed
      </h3>
      <progress value={count} max={group.length} />
      <p>
        {group.filter((c) => c.passed == null).length} unavailable · Overall p95{" "}
        {report.p95_ms} ms
      </p>
      <button
        onClick={() =>
          download(
            "cases.csv",
            "id,category,passed,ms\n" +
              group
                .map((c) => [c.id, c.category, c.passed, c.ms].join(","))
                .join("\n"),
          )
        }
      >
        Export CSV
      </button>
      {group.map((c) => (
        <details key={c.id}>
          <summary>
            {c.passed ? "✓" : c.passed === false ? "×" : "?"} {c.id} ·{" "}
            {c.prompt}
          </summary>
          <p>Expected {JSON.stringify(c.expected)}</p>
          <p>
            Observed {JSON.stringify(c.actual)} · {c.ms} ms
          </p>
        </details>
      ))}
    </article>
  );
}
