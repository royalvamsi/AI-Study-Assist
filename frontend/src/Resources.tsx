import { useState } from "react";
import { api, filters } from "./api";
export function Matches({ rows }: { rows: any[] }) {
  return (
    <section>
      <p>
        {rows.length === 0
          ? "No matching listings"
          : rows[0].source
            ? "Advertised prices · Confirm fees and availability at checkout"
            : "Sample catalog · Fictional courses, prices in INR. No live offers."}
      </p>
      {rows.length > 0 && !rows.some((r) => !r.reasons.length) && (
        <h3>No matches. Review the exclusions below.</h3>
      )}
      {rows.map((r, i) => (
        <article
          key={r.provider + r.title}
          className={i === 0 && !r.reasons.length ? "winner" : ""}
        >
          <small>
            {r.provider}{" "}
            {r.score != null
              ? (i === 0
                  ? r.lowest_price
                    ? " · Lowest eligible price"
                    : " · Best fit"
                  : "") +
                " · " +
                r.score +
                " points"
              : " · Excluded"}
          </small>
          <h3>{r.title}</h3>
          {r.source && (
            <p>
              <a href={r.source} target="_blank" rel="noreferrer">
                View course · {r.refreshed ? "Provider update" : "Checked"}{" "}
                {r.verified}
              </a>{" "}
              · {r.language} {r.prerequisites}
            </p>
          )}
          <b>
            {r.price == null
              ? "Price unknown"
              : (r.currency || "INR") + " " + r.price}{" "}
            · {r.hours ?? "Unknown"} hours
          </b>
          {r.list_price != null && (r.coupon || r.fees > 0) && (
            <p>
              Listed at {r.currency} {r.list_price} · Fees {r.fees}
              {r.coupon && (
                <>
                  {" "}
                  · Use <strong>{r.coupon}</strong> to save {r.savings}
                </>
              )}{" "}
              · Confirm at checkout
            </p>
          )}
          <p>
            {r.beginner == null
              ? "Level unknown"
              : r.beginner
                ? "Beginner"
                : "Not for beginners"}{" "}
            ·{" "}
            {r.projects == null
              ? "Projects unverified"
              : r.projects
                ? "Includes projects"
                : "No projects"}{" "}
            ·{" "}
            {r.certificate == null
              ? "Certificate unverified"
              : r.certificate
                ? "Certificate"
                : "No certificate"}
          </p>
          {r.reasons.join(" · ") ||
            "₹" + r.remaining + " left · " + r.days + " study days"}
        </article>
      ))}
      <small>
        Score combines remaining budget (50 points), spare time (30),
        certificate (10) and projects (10).
      </small>
    </section>
  );
}
export default function Resources() {
  const [c, set] = useState(filters),
    [rows, show] = useState<any[]>();
  return (
    <>
      <p>
        Compare course prices and study time. Select only the requirements you
        need.
      </p>
      <form
        className="surface"
        onChange={() => show(undefined)}
        onSubmit={async (e) => {
          e.preventDefault();
          show(await api("/compare", c));
        }}
      >
        <label>
          Subject
          <input
            list="subjects"
            required
            value={c.topic}
            onChange={(e) => set({ ...c, topic: e.target.value })}
          />
          <datalist id="subjects">
            {["Machine learning", "SQL", "Python", "DBMS", "Generative AI"].map(
              (v) => (
                <option key={v}>{v}</option>
              ),
            )}
          </datalist>
        </label>
        <div className="grid">
          {(["budget", "days", "hours"] as const).map((k, i) => (
            <label key={k}>
              {["Budget (₹)", "Days", "Hours per day"][i]}
              <input
                type="number"
                min={[0, 1, 0.25][i]}
                max={[1000000, 365, 16][i]}
                step={i === 2 ? 0.25 : 1}
                value={c[k]}
                onChange={(e) => set({ ...c, [k]: +e.target.value })}
              />
            </label>
          ))}
        </div>
        <div className="row">
          {(["certificate", "projects", "beginner"] as const).map((k) => (
            <label key={k}>
              <input
                type="checkbox"
                checked={c[k]}
                onChange={() => set({ ...c, [k]: !c[k] })}
              />
              {k}
            </label>
          ))}
        </div>
        <label>
          <input
            type="checkbox"
            checked={c.lowest_price}
            onChange={(e) => set({ ...c, lowest_price: e.target.checked })}
          />
          Lowest eligible price first
        </label>
        <button className="primary">Compare resources</button>
      </form>
      {rows && <Matches rows={rows} />}
    </>
  );
}
