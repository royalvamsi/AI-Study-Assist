import { useState } from "react";
import { ArrowRight, ArrowLeft } from "lucide-react";
import { api } from "./api";
export default function Access({ refresh }: { refresh: () => void }) {
  const [mode, set] = useState(""),
    [error, fail] = useState("");
  return (
    <main className="entry">
      <section className="welcome">
        <div className="brand">
          <span>✦</span> AI Study Assist
        </div>
        <img
          className="milo"
          src="/milo.svg"
          alt="Milo, your mint study robot"
        />
        <div className="intro">
          {mode ? (
            <>
              <button
                className="icon"
                aria-label="Back"
                onClick={() => set("")}
              >
                <ArrowLeft />
              </button>
              <h1>{mode}</h1>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await api("/login", {
                      ...Object.fromEntries(new FormData(e.currentTarget)),
                      register: mode === "Create account",
                    });
                    refresh();
                  } catch (e) {
                    fail(String(e));
                  }
                }}
              >
                <label>
                  Email
                  <input
                    required
                    type="email"
                    name="email"
                    autoComplete="email"
                  />
                </label>
                <label>
                  Password
                  <input
                    required
                    minLength={10}
                    type="password"
                    name="password"
                    placeholder="At least 10 characters"
                    autoComplete={
                      mode === "Sign in" ? "current-password" : "new-password"
                    }
                  />
                </label>
                <p role="alert">{error}</p>
                <button className="primary">
                  {mode}
                  <ArrowRight />
                </button>
              </form>
            </>
          ) : (
            <>
              <h1>
                Meet your AI
                <br />
                study companion<span>.</span>
              </h1>
              <p>
                Turn your notes into clear explanations, quick quizzes and a
                study plan that fits your day.
              </p>
              <button
                className="primary"
                onClick={() => {
                  fail("");
                  set("Create account");
                }}
              >
                Get started <ArrowRight />
              </button>
              <button
                className="plain"
                onClick={() => {
                  fail("");
                  set("Sign in");
                }}
              >
                Already have an account? <b>Sign in</b>
              </button>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
