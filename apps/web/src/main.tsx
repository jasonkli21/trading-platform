import { Ask } from "./ask";
import { forget } from "./comparison";
import { useState, useEffect, useCallback, useRef } from "react";
import { createRoot } from "react-dom/client";
import { RefreshCw } from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "@fontsource/source-serif-4/latin-500.css";
import "./style.css";
import {
  Context,
  request,
  invalidate,
  type S,
  type Today,
  type Action,
  Modal,
  date,
} from "./shared";
import { Navigation, useNavigation } from "./navigation";
import { href, resolve, workspace, bind } from "./routes";
import { Home, Reports } from "./daily";
import { Stream } from "./stream";
import { Research, Settings } from "./manage";
import { Review } from "./review";
import { Paper } from "./paper";
import { Analysts } from "./analysts";
import { DataHistory } from "./history";
import "./dashboard.css";
function Brand() {
  return (
    <div className="brand">
      <svg
        width="32"
        height="32"
        viewBox="0 0 32 32"
        fill="none"
        aria-hidden="true"
      >
        <rect x="1" y="1" width="30" height="30" rx="8" fill="#164E46" />
        <path
          d="M8 23V12l8-4 8 4v11m-12 0V14l4-2 4 2v9m-4-7v7"
          stroke="#f3f5de"
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      Trading Research
    </div>
  );
}
function App() {
  const [dialogs, setDialogs] = useState<Action[]>([]);
  const clear = useCallback(() => setDialogs([]), []);
  const url = useNavigation(clear);
  const [data, set] = useState<Today>(),
    [dashboard, desk] = useState<S["Dashboard"]>();
  const [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [summaryFailed, failSummary] = useState(false),
    [epoch, bump] = useState(0);
  const turn = useRef(0);
  const reload = useCallback(async () => {
    const seq = ++turn.current;
    wait(true);
    try {
      const result = await request<Today>("today");
      if (turn.current !== seq) return;
      let summary: S["Dashboard"] | undefined;
      if (result.mode !== "connected") {
        try {
          summary = await request<S["Dashboard"]>("dashboard");
        } catch {
          if (turn.current !== seq) return;
        }
      }
      if (turn.current !== seq) return;
      set(result);
      desk(summary);
      failSummary(result.mode !== "connected" && !summary);
      fail("");
      bump((n) => n + 1);
    } catch {
      if (turn.current === seq)
        fail(
          "Can’t reach the local service. Showing the last successful check.",
        );
    } finally {
      if (turn.current === seq) wait(false);
    }
  }, []);
  useEffect(() => {
    const lost = () => {
      turn.current++;
      invalidate();
      forget();
      bind("");
      set(undefined);
      desk(undefined);
      failSummary(false);
      clear();
      fail("Owner access or workspace changed. Reopen the workspace.");
      wait(false);
    };
    const offline = () => {
      turn.current++;
      wait(false);
      fail("Can’t reach the local service. Actions paused.");
    };
    const check = () => {
      if (!document.hidden) void reload();
    };
    window.addEventListener("accesslost", lost);
    window.addEventListener("offline", offline);
    window.addEventListener("online", check);
    window.addEventListener("focus", check);
    const restore = (e: PageTransitionEvent) => {
      if (e.persisted) check();
    };
    window.addEventListener("pageshow", restore);
    document.addEventListener("visibilitychange", check);
    void reload();
    const timer = setInterval(check, 30000);
    return () => {
      clearInterval(timer);
      window.removeEventListener("accesslost", lost);
      window.removeEventListener("offline", offline);
      window.removeEventListener("online", check);
      window.removeEventListener("focus", check);
      window.removeEventListener("pageshow", restore);
      document.removeEventListener("visibilitychange", check);
    };
  }, [reload, clear]);
  const local = data?.mode !== "connected";
  const route = resolve(!local);
  const page = route?.page;
  useEffect(() => {
    document.title = (page ?? "Unavailable") + " · Trading Research";
  }, [page]);
  if (!data)
    return (
      <main>
        <Brand />
        {error ? (
          <p role="alert">
            {error} <button onClick={reload}>Retry connection</button>
          </p>
        ) : (
          <p role="status">Checking workspace…</p>
        )}
      </main>
    );
  function go(name: string) {
    history.pushState(
      { entry: crypto.randomUUID() },
      "",
      "/#" + name.toLowerCase(),
    );
    window.dispatchEvent(new PopStateEvent("popstate"));
  }
  const review = dashboard?.items.some((x) => x.explanation);
  const more = dashboard?.history;
  const paper = [
    "Decisions",
    "Portfolio",
    "Paper trading",
    "Experiments",
    "Strategies",
  ].includes(page ?? "");
  const paperClock =
    dashboard && ((paper && !more) || (page === "Today" && review));
  const clock = paperClock ? dashboard.paper : data.now;
  const action = dialogs.at(-1);
  return (
    <Context.Provider
      value={{
        data,
        dashboard,
        epoch,
        offline: !!error,
        reload,
        go,
        open: (a) => setDialogs((s) => [...s, a]),
        close: () => setDialogs((s) => s.slice(0, -1)),
      }}
    >
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault();
          document.querySelector("h1")?.focus();
        }}
      >
        Skip to content
      </a>
      <Navigation page={page} brand={<Brand />} />
      <main id="content">
        <div className="heading row">
          <div>
            <h1 tabIndex={-1}>{page ?? "Unavailable"}</h1>
            <small>
              {local ? "Synthetic demo" : "Connected"}
              {review ? " · Practice" : more ? " · Historical" : ""}{" "}
              {workspace() && "· " + workspace().slice(0, 6)}
              <br />
              {paperClock ? "Paper" : more ? "Checked" : "Research"} ·{" "}
              {date(clock, data.preferences.spec.zone)}
            </small>
          </div>
          <div className="line">
            {local && page && dashboard && !error && (
              <button
                onClick={() => setDialogs([{ title: "Ask", content: <Ask /> }])}
              >
                Ask
              </button>
            )}
            <button
              aria-busy={busy}
              disabled={busy}
              onClick={reload}
              aria-label="Refresh"
              className="icon"
            >
              <RefreshCw />
            </button>
          </div>
        </div>
        {error && (
          <p role="alert">
            {error} <button onClick={reload}>Retry connection</button>
          </p>
        )}
        {summaryFailed && !error && (
          <p role="alert">
            The workspace summary is unavailable. Paper deadlines are
            unverified. Reports and source records are still available.{" "}
            <button onClick={reload}>Retry summary</button>
          </p>
        )}
        {!local &&
          (!data.heartbeat ||
            Date.parse(data.now) - Date.parse(data.heartbeat) > 300000) && (
            <p className="notice">
              Worker heartbeat missing. Research and delivery may be delayed.
            </p>
          )}
        <div className={error ? "disconnected" : ""}>
          {local && <Stream page={page ?? ""} />}
          <div key={url} className="stack">
            {!page ? (
              <p role="alert">
                Resource unavailable in this workspace.{" "}
                <a href="/#today">Return to Today</a>
              </p>
            ) : (
              <>
                {route?.key && (
                  <a className="parent" href={href(page)}>
                    ← All {page.toLowerCase()}
                  </a>
                )}
                {page === "Today" && <Home />}
                {page === "Reports" && <Reports />}
                {page === "Markets" &&
                  (more ? (
                    <DataHistory />
                  ) : (
                    <p>
                      Open the isolated history workspace for historical
                      sessions and filings.
                    </p>
                  ))}
                {page === "Watchlist" && <Research watch />}
                {page === "Research" && (
                  <>
                    {local &&
                      (dashboard?.analysts || route?.key === "note") && (
                        <Analysts page={page} />
                      )}
                    {local && <Review page={page} />}
                    <Research />
                  </>
                )}
                {page === "Discover" && <Review page={page} />}
                {page === "Experiments" &&
                  route.key !== "study" &&
                  (dashboard?.analysts || route?.key === "note") && (
                    <Analysts page={page} />
                  )}
                {paper && <Paper page={page} />}
                {page === "Paper trading" && <Review page={page} />}
                {page === "Settings" && (
                  <>
                    {local && (
                      <>
                        <Review page={page} />
                        {dashboard?.analysts && <Analysts page={page} />}
                      </>
                    )}
                    <Settings />
                    {data.jobs.map((j) => (
                      <p key={String(j.key)}>
                        {String(j.kind)} · {String(j.state)} ·{" "}
                        {String(j.reason ?? "publication pending")}
                      </p>
                    ))}
                  </>
                )}
              </>
            )}
          </div>
        </div>
      </main>
      {action && <Modal key={dialogs.length} action={action} />}
    </Context.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
