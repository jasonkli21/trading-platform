import { useState } from "react";
import {
  Newspaper,
  History,
  ArrowUpRight,
  ArrowRight,
  ShieldCheck,
} from "lucide-react";
import {
  useApp,
  useRemote,
  request,
  type S,
  Brief,
  Finding,
  Loading,
  Badge,
  Coverage,
  date,
  signed,
  Figures,
  money,
  sourceName,
} from "./shared";
import { href, locator } from "./routes";
import { Add } from "./manage";
import { Review } from "./review";
export function Lines() {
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
export function Latest({ id }: { id: string }) {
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
export function prioritize(items: S["Opportunity"][]) {
  const priority = (i: S["Opportunity"]) =>
    i.status === "action" && !i.ready
      ? 0
      : i.ready
        ? 1
        : i.status === "blocked" || i.status === "superseded"
          ? 2
          : i.status === "hold" || i.status === "expired"
            ? 3
            : i.status === "pending"
              ? 5
              : 4;
  return [...items].sort(
    (a, b) =>
      priority(a) - priority(b) ||
      Date.parse(a.expires) - Date.parse(b.expires),
  );
}
const percent = (n: string) => Number((Number(n) * 100).toFixed(2)) + "%";
export function Home() {
  const { data, dashboard: d, open } = useApp();
  const zone = data.preferences.spec.zone,
    last = data.reports[0];
  const active = data.questions.filter(
    (q) =>
      !q.spec.paused &&
      data.watchlists.some((w) => w.id === q.spec.watchlist && !w.spec.paused),
  );
  const changes = data.claims
    .filter(
      (c) =>
        active.some((q) => q.id === c.question) &&
        (!last || Date.parse(c.at) > Date.parse(last.known ?? last.cutoff)),
    )
    .sort(
      (a, b) =>
        Number(b.body.delta != null) - Number(a.body.delta != null) ||
        Date.parse(b.at) - Date.parse(a.at),
    );
  const n = data.coverage.filter((h) => h.healthy).length,
    total = data.coverage.length;
  const gap = n < total || (!!active.length && !total);
  const task = prioritize(d?.items ?? [])[0];
  const proposal = task?.explanation;
  const change = changes[0],
    m = change?.body.main;
  const reportFailure = data.jobs.some(
    (j) =>
      j.kind === "report" && ["uncertain", "failed"].includes(String(j.state)),
  );
  const issue =
    task &&
    (task.ready ||
      ["blocked", "action", "superseded", "hold", "expired"].includes(
        task.status,
      ));
  const research = change
    ? href("Research", "question", change.question)
    : href("Research");
  const coverage = total
    ? n + "/" + total + " current"
    : data.questions.length
      ? active.length
        ? "No coverage verified"
        : "Monitoring is paused"
      : "No monitored sources";
  const next = d?.items.filter((i) => i.ready).length ?? 0;
  const title = reportFailure
    ? "Brief publication needs attention"
    : gap
      ? "Coverage is incomplete"
      : change
        ? m.state === "verified"
          ? sourceName(m.source ?? "", data) +
            " · " +
            signed(m.change) +
            "% sales growth"
          : "Check the latest filing"
        : d?.investigation
          ? "Review the supplier investigation"
          : d?.history
            ? "Explore the historical studies"
            : !data.questions.length
              ? "What would you like to follow?"
              : !active.length
                ? "Monitoring is paused"
                : !last
                  ? "Awaiting the first brief"
                  : last.status !== "complete"
                    ? "Check the latest brief"
                    : "No material research changes since the brief";
  return (
    <div className="daily">
      <aside className="context card pad">
        <h2>
          <ShieldCheck /> Coverage
        </h2>
        <strong>{coverage}</strong>
        <small>Research · {date(data.now, zone)}</small>
        <a href={href("Settings")}>{gap ? "Review gaps" : "Source health"}</a>
        {task && (
          <>
            <hr />
            <strong>
              {next} ready for review{d?.more ? " in this page" : ""}
            </strong>
            <small>Paper clock · {date(d?.paper, zone)}</small>
            <a href={href("Decisions")}>All recommendations</a>
          </>
        )}
      </aside>
      <article className="lead card">
        <div className="cover">
          <Lines />
          {issue && task ? (
            <>
              <span className="label">
                Paper only · {task.status} ·{" "}
                {proposal ? "Practice" : "Monthly review"}
              </span>
              <h2>
                {!d?.enabled
                  ? "Paper work paused"
                  : task.ready && proposal
                    ? "Review the proposed CHIPS reduction"
                    : task.ready
                      ? "Review the monthly proposal"
                      : task.status === "hold" && task.target
                        ? "Hold CHIPS at " + percent(task.target)
                        : task.status === "expired"
                          ? "The review deadline passed"
                          : "Check the proposal before responding"}
              </h2>
              {task.direct && task.target && (
                <div className="weights">
                  <div>
                    Direct CHIPS
                    <strong>
                      {percent(task.direct)} → {percent(task.target)}
                    </strong>
                  </div>
                  <div>
                    Sector before fees
                    <strong>
                      {task.exposure && task.alternative
                        ? percent(task.exposure) +
                          " → " +
                          percent(task.alternative)
                        : "Partial"}
                    </strong>
                  </div>
                </div>
              )}
              {proposal && (
                <p>
                  Insufficient strategy evidence
                  {task.fees ? " · estimated fees " + money(task.fees) : ""}
                </p>
              )}
              {!task.ready && (
                <p>
                  {task.reason}{" "}
                  {task.status === "expired" &&
                    "Expiry alone says nothing about attention."}
                </p>
              )}
              <strong>
                Deadline · {date(task.expires, zone, false, true)}
              </strong>
              <p>
                <a
                  className="cta"
                  href={
                    proposal
                      ? href("Decisions", "explanation", proposal)
                      : href("Decisions", "proposal", task.proposal)
                  }
                >
                  {task.ready ? "Compare options" : "Inspect decision"}{" "}
                  <ArrowRight />
                </a>
              </p>
            </>
          ) : (
            <>
              <span className="label">
                {d?.history ? "Historical workspace" : "Research desk"}
              </span>
              <h2>{title}</h2>
              {gap || reportFailure ? (
                <a className="cta" href={href("Settings")}>
                  Review gaps
                </a>
              ) : change ? (
                <a className="cta" href={research}>
                  Check evidence
                </a>
              ) : d?.investigation ? (
                <a
                  className="cta"
                  href={href("Research", "investigation", d.investigation)}
                >
                  Inspect accounts
                </a>
              ) : d?.history ? (
                <a className="cta" href={href("Experiments")}>
                  Inspect studies
                </a>
              ) : !data.questions.length ? (
                <Add first />
              ) : !active.length ? (
                <a className="cta" href={href("Watchlist")}>
                  Review monitoring
                </a>
              ) : last ? (
                <a className="cta" href={href("Reports", "report", last.id)}>
                  Read the brief
                </a>
              ) : (
                <p>
                  Trading days at {data.preferences.spec.hour} · {zone}
                </p>
              )}
            </>
          )}
        </div>
      </article>
      <section className="changes card pad">
        <h2>{last ? "Since the brief" : "Latest research"}</h2>
        {reportFailure && (
          <p role="status">
            Brief publication needs attention. Research changes may be
            missing. <a href={href("Reports")}>Check reports</a>
          </p>
        )}
        {changes.map((c) => (
          <section key={c.id}>
            <small>{date(c.at, zone)} · quarterly revenue</small>
            <a href={href("Research", "question", c.question)}>
              {data.questions.find((q) => q.id === c.question)?.spec.title}
            </a>
            <p>
              {c.body.main.state === "verified" ? (
                <strong>{signed(c.body.main.change)}%</strong>
              ) : (
                c.body.main.state
              )}{" "}
              {c.body.delta != null &&
                " · Revised by " + signed(c.body.delta) + " percentage points"}
            </p>
            <Figures r={c.body.main} />
          </section>
        ))}
        {!changes.length && !reportFailure && (
          <p>
            {!active.length
              ? coverage
              : gap
                ? "A source is unavailable. Changes may be missing."
                : "No new findings recorded."}
          </p>
        )}
        {d?.investigation && (
          <p>
            <a href={href("Research", "investigation", d.investigation)}>
              Supplier investigation · compare both accounts
            </a>
          </p>
        )}
        {task && !issue && (
          <a
            href={
              proposal
                ? href("Decisions", "explanation", proposal)
                : href("Decisions", "proposal", task.proposal)
            }
          >
            Paper journal · {task.status}
          </a>
        )}
        {data.inbox.slice(0, 3).map((n) => (
          <small key={n.key}>{n.message}</small>
        ))}
      </section>
      <section className="reading card pad">
        <h2>Reading list</h2>
        {last ? (
          <>
            <a href={href("Reports", "report", last.id)}>
              {last.session} · {last.status}{" "}
              {last.corrected && "· corrected later"}
            </a>
            <p>
              <button
                onClick={() =>
                  open({
                    title: "Daily brief",
                    content: <Brief id={last.id} />,
                  })
                }
              >
                Read original brief <ArrowRight />
              </button>
            </p>
            {last.status !== "complete" && <p>Coverage gaps at cutoff</p>}
          </>
        ) : (
          <p>
            {reportFailure
              ? "Publication failed or uncertain"
              : "Awaiting the first brief"}
          </p>
        )}
        {d?.weekly && (
          <a href={href("Reports", "weekly", d.weekly)}>Weekly review</a>
        )}
        <p>
          <a href={href("Reports")}>All reports and inbox</a>
        </p>
      </section>
    </div>
  );
}
export function Reports() {
  const { data, dashboard: d } = useApp();
  const [older, set] = useState<S["ReportLine"][]>([]);
  const [busy, wait] = useState(false),
    [error, fail] = useState("");
  const lines = [
    ...data.reports,
    ...older.filter((o) => !data.reports.some((r) => r.id === o.id)),
  ];
  const id = locator("report"),
    weekly = locator("weekly");
  const last = lines.at(-1);
  const [done, end] = useState(false);
  return (
    <div className="layout">
      <div className="stack">
        {weekly || (!id && d?.weekly) ? (
          <Review page="Reports" />
        ) : id || lines.length ? (
          <Latest id={id ?? lines[0].id} />
        ) : (
          <p>No daily edition yet.</p>
        )}
        {data.jobs
          .filter((j) => j.kind === "report")
          .map((j) => (
            <p className="notice" key={String(j.key)}>
              Brief publication · {String(j.state)} {String(j.reason ?? "")}
            </p>
          ))}
      </div>
      <aside className="stack">
        <section className="card pad">
          <h2>Editions</h2>
          {d?.weekly && (
            <a href={href("Reports", "weekly", d.weekly)}>Weekly review</a>
          )}
          {lines.map((r) => (
            <p key={r.id}>
              <a href={href("Reports", "report", r.id)}>
                {r.session} · {r.status}
                {r.corrected ? " · corrected" : ""}
              </a>
            </p>
          ))}
          {last && lines.length >= 365 && !done && (
            <button
              disabled={busy}
              onClick={async () => {
                wait(true);
                fail("");
                try {
                  const result = await request<S["ReportLine"][]>(
                    "reports?before=" + encodeURIComponent(last.cutoff),
                  );
                  set([...older, ...result]);
                  end(result.length < 100);
                } catch {
                  fail("Earlier editions unavailable. Retry.");
                } finally {
                  wait(false);
                }
              }}
            >
              Earlier editions
            </button>
          )}
          {error && <p role="alert">{error}</p>}
        </section>
        <section className="card pad">
          <h2>Inbox history</h2>
          {data.inbox.map((n) => (
            <p key={n.key}>
              {n.ref ? (
                <a href={href("Reports", "report", n.ref)}>{n.message}</a>
              ) : (
                n.message
              )}
              <small>{date(n.at, data.preferences.spec.zone)}</small>
            </p>
          ))}
        </section>
      </aside>
    </div>
  );
}
