import { Analysts } from "./analysts";
import { DataHistory } from "./history";
import { Stream } from "./stream";
import { useState, useEffect, useCallback } from "react";
import { createRoot } from "react-dom/client";
import {
  Newspaper,
  Scale,
  ChartNoAxesCombined,
  Wallet,
  BookOpen,
  Settings2,
  ArrowRight,
  ArrowUpRight,
  RefreshCw,
  ShieldCheck,
  FlaskConical,
  History,
  FileText,
  ChevronRight,
  Activity,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "@fontsource/source-serif-4/latin-500.css";
import "./style.css";
import {
  Context,
  useApp,
  useRemote,
  request,
  type Action,
  type Today,
  type S,
  Modal,
  Badge,
  Brief,
  Coverage,
  Finding,
  Figures,
  date,
  signed,
  sourceName,
  Loading,
} from "./shared";
import { Research, Settings, Add } from "./manage";
import { Paper } from "./paper";
import { Review } from "./review";
const pages = [
  "Today",
  "Research",
  "Decisions",
  "Experiments",
  "Portfolio",
  "Settings",
];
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
function Lines() {
  return (
    <svg
      className="lines"
      viewBox="0 0 430 160"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {Array.from({ length: 30 }, (_, i) => (
        <path
          key={i}
          d={`M 0 ${200 - i * 3} C 105 ${190 - i * 6} 117 ${16 - i * 2} 230 ${73 + i * 3} S 355 ${85 - i * 5} 446 ${-53 + i * 5}`}
          fill="none"
          stroke="currentColor"
          strokeWidth=".85"
        />
      ))}
    </svg>
  );
}
function Latest({ id }: { id: string }) {
  const { open, data } = useApp();
  const { data: r, error } = useRemote<S["Report"]>("reports/" + id);
  if (!r) return <Loading error={error} />;
  const a = r.artifact;
  const revised = r.corrections.at(-1);
  const currentRevision = data.claims.find(
    (c) =>
      c.id === revised?.claim &&
      !c.superseded &&
      c.body.main.state === "verified",
  );
  const gaps = a.coverage.filter((h) => !h.healthy);
  return (
    <article className="card brief">
      <div className="cover">
        <Lines />
        <div className="label">
          <Newspaper />
          Private inbox
        </div>
        <h2>Daily brief</h2>
        <div className="line">
          <span>{date(r.cutoff, String(a.run.zone))}</span>
          <Badge warn={a.status !== "complete"}>{a.status}</Badge>
        </div>
      </div>
      <div className="pad">
        {r.corrections.length > 0 && (
          <button
            className="notice row"
            onClick={() =>
              open({ title: "Brief history", content: <Brief id={id} /> })
            }
          >
            <History />
            Corrected since publication
            {currentRevision &&
              a.sections.length === 1 &&
              currentRevision.question === a.sections[0].id &&
              currentRevision.body.delta != null && (
                <b>Now {signed(currentRevision.body.main.change)}%</b>
              )}
            <ArrowUpRight />
          </button>
        )}
        {gaps.length > 0 && (
          <details open>
            <summary>Coverage gaps at cutoff</summary>
            <Coverage items={gaps} />
          </details>
        )}
        {a.sections.length === 0 && <h2>{a.summary}</h2>}
        {a.sections.map((s) => (
          <div key={s.id} className="section">
            <span className="label">
              {s.funds.join(" · ")} {s.funds.length ? " / " : ""}Quarterly
              revenue
            </span>
            <h2>{s.title}</h2>
            <Finding body={s.body} issuer={s.issuer ?? undefined} />
          </div>
        ))}
        <p>{a.note}</p>
        <button
          onClick={() =>
            open({ title: "Daily brief", content: <Brief id={id} /> })
          }
        >
          Read original brief <ArrowRight />
        </button>
      </div>
    </article>
  );
}
function Home() {
  const { data, open, go } = useApp();
  const last = data.reports[0];
  const zone = data.preferences.spec.zone;
  const updates = data.claims.filter(
    (c) =>
      (!last || Date.parse(c.at) > Date.parse(last.known ?? last.cutoff)) &&
      data.questions.some(
        (q) =>
          q.id === c.question &&
          !q.spec.paused &&
          data.watchlists.some(
            (w) => w.id === q.spec.watchlist && !w.spec.paused,
          ),
      ),
  );
  const healthy = data.coverage.filter((h) => h.healthy).length;
  if (!data.questions.length)
    return (
      <article className="card empty">
        <div className="label">
          <BookOpen />
          Private research
        </div>
        <h2>What would you like to follow?</h2>
        <p>
          Choose an issuer and a question. Track quarterly revenue, check what
          peers reported and receive a dated brief on trading days.
        </p>
        <Add first />
      </article>
    );
  return (
    <>
      {healthy < data.coverage.length && (
        <p className="notice" role="status">
          Current coverage · {healthy}/{data.coverage.length} sources current.{" "}
          <a href="#settings">Review gaps</a>
        </p>
      )}
      <div className="layout">
        <div className="stack">
          {last ? (
            <Latest
              key={
                last.id +
                String(last.corrected) +
                data.inbox.filter((n) => n.ref === last.id).length
              }
              id={last.id}
            />
          ) : (
            <div className="card pad">
              <h2>Awaiting the first brief</h2>
              <p>
                Scheduled for {data.preferences.spec.hour} · {zone} on trading
                days. Research appears as evidence arrives.
              </p>
            </div>
          )}
          <div className="card pad">
            <h2>Inbox history</h2>
            {data.inbox.map((n) => (
              <div className="row inbox" key={n.key}>
                <FileText />
                <div>
                  {n.ref ? (
                    <button
                      className="link"
                      onClick={() =>
                        open({
                          title: "Brief history",
                          content: <Brief id={n.ref!} />,
                        })
                      }
                    >
                      {n.message}
                    </button>
                  ) : (
                    n.message
                  )}
                  <small>{date(n.at, zone)}</small>
                </div>
              </div>
            ))}
            {data.reports.length > 1 && (
              <details>
                <summary>All briefs</summary>
                {data.reports.map((r) => (
                  <button
                    key={r.id}
                    onClick={() =>
                      open({
                        title: "Daily brief",
                        content: <Brief id={r.id} />,
                      })
                    }
                  >
                    {r.session} · {r.status}
                    {r.corrected ? " · corrected" : ""}
                  </button>
                ))}
              </details>
            )}
          </div>
        </div>
        <aside className="stack">
          <div className="card pad">
            <div className="row">
              <h2>{last ? "Since the brief" : "Latest research"}</h2>
              <Activity />
            </div>
            {!updates.length && (
              <p>
                {!data.coverage.length
                  ? "All questions are paused."
                  : healthy < data.coverage.length
                    ? "Coverage is incomplete. Review source health below."
                    : "No new findings recorded."}
              </p>
            )}
            {updates.map((c) => {
              const b = c.body,
                m = b.main;
              return (
                <section key={c.id}>
                  <div className="line">
                    <span className="label">
                      {b.delta != null ? "Revision" : m.state}
                    </span>
                    <small>{date(c.at, zone)}</small>
                  </div>
                  <h3>
                    {m.source ? sourceName(m.source, data) : "Research update"}
                  </h3>
                  <small>
                    {
                      data.questions.find((q) => q.id === c.question)?.spec
                        .title
                    }
                  </small>
                  {m.state === "verified" && m.change && (
                    <div className="line">
                      <strong className="number small">
                        {signed(m.change)}%
                      </strong>{" "}
                      Revenue YoY
                    </div>
                  )}
                  {b.delta != null && (
                    <p>Revised by {signed(b.delta)} percentage points</p>
                  )}
                  <Figures r={m} />
                </section>
              );
            })}
            <button className="link more" onClick={() => go("Research")}>
              View research <ArrowRight />
            </button>
          </div>
          <div className="card pad">
            <div className="row">
              <h2>Coverage</h2>
              <Badge
                warn={!data.coverage.length || healthy !== data.coverage.length}
              >
                {data.coverage.length
                  ? healthy + "/" + data.coverage.length + " current"
                  : "Paused"}
              </Badge>
            </div>
            <Coverage items={data.coverage} />
            <button className="link more" onClick={() => go("Settings")}>
              Source health <ChevronRight />
            </button>
          </div>
        </aside>
      </div>
    </>
  );
}
const current = () =>
  pages.find((p) => "#" + p.toLowerCase() === location.hash) ?? pages[0];
function App() {
  const [page, setPage] = useState(current);
  const [data, setData] = useState<Today>();
  const [error, setError] = useState("");
  const [dialogs, setDialogs] = useState<Action[]>([]);
  const reload = useCallback(async () => {
    try {
      const result = await request<Today>("today");
      setData(result);
      setError("");
    } catch (err) {
      setError((err as Error).message);
    }
  }, []);
  useEffect(() => {
    reload();
    const t = setInterval(reload, 30000);
    const navigate = () => {
      setPage(current());
      setDialogs([]);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => {
      clearInterval(t);
      window.removeEventListener("hashchange", navigate);
    };
  }, [reload]);
  if (!data)
    return (
      <main>
        <Brand />
        <Loading error={error} />
        {error && <button onClick={reload}>Retry</button>}
      </main>
    );
  const go = (p: string) => {
    if (p !== page) {
      const url = new URL(location.href);
      url.searchParams.delete("note");
      url.searchParams.delete("explanation");
      history.replaceState(null, "", url);
    }
    location.hash = p.toLowerCase();
  };
  const demo = data.mode !== "connected";
  return (
    <Context.Provider
      value={{
        data,
        reload,
        go,
        open: (action) => setDialogs((s) => [...s, action]),
        close: () => setDialogs((s) => s.slice(0, -1)),
      }}
    >
      <header>
        <div className="nav">
          <Brand />
          <nav>
            {pages.map((p, i) => {
              if (!demo && i >= 2 && i <= 4) return null;
              const Icon = [
                Newspaper,
                BookOpen,
                Scale,
                ChartNoAxesCombined,
                Wallet,
                Settings2,
              ][i];
              return (
                <a
                  href={"#" + p.toLowerCase()}
                  key={p}
                  aria-current={p === page ? "page" : undefined}
                >
                  <Icon />
                  {p}
                </a>
              );
            })}
          </nav>
          <span className={"mode " + (demo ? "demo" : "")}>
            {demo ? <FlaskConical /> : <ShieldCheck />}
            {demo
              ? pages.slice(2, 5).includes(page)
                ? "Local demo"
                : "Synthetic demo"
              : "Connected"}
          </span>
        </div>
      </header>
      <main>
        <div className="row heading">
          <h1>{page}</h1>
          {page === "Research" ? (
            <Add />
          ) : (
            <div className="line muted">
              {!pages.slice(2, 5).includes(page) &&
                date(data.now, data.preferences.spec.zone, true)}
              <button onClick={reload} aria-label="Refresh" className="icon">
                <RefreshCw />
              </button>
            </div>
          )}
        </div>
        {error && <p role="alert">Refresh failed · {error}</p>}
        {!demo &&
          (!data.heartbeat ||
            Date.parse(data.now) - Date.parse(data.heartbeat) > 300000) && (
            <p className="notice">
              Worker heartbeat missing. Research and delivery may be delayed.
            </p>
          )}
        {data.jobs
          .filter((j) => j.kind !== "paper")
          .map((j) => (
            <p key={String(j.key)} className="notice">
              {String(j.key)} · {String(j.state)} ·{" "}
              {String(j.reason ?? "publication pending")}
              {j.state === "ready" &&
                " · retry " + date(String(j.due), data.preferences.spec.zone)}
            </p>
          ))}
        {demo && <Stream page={page} />}
        {demo && <Analysts key={page} page={page} />}
        {demo && page !== "Portfolio" && <Review page={page} />}
        {page === "Today" ? (
          demo ? (
            <Paper page={page}>
              <Home />
            </Paper>
          ) : (
            <Home />
          )
        ) : page === "Research" ? (
          <>
            {demo && <DataHistory />}
            <Research />
          </>
        ) : demo && page !== "Settings" ? (
          <Paper page={page} />
        ) : (
          <Settings />
        )}
        {demo && page === "Portfolio" && <Review page={page} />}
      </main>
      {dialogs.map((action, i) => (
        <Modal key={i} action={action} />
      ))}
    </Context.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
