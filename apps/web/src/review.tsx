import { locator } from "./routes";
import { CompanionLink } from "./analysts";
import { useEffect, useState } from "react";
import { ArrowRight, CalendarDays } from "lucide-react";
import {
  Badge,
  Brief,
  date,
  Loading,
  money,
  Proof,
  request,
  signed,
  useApp,
  useRemote,
  type S,
} from "./shared";
import { RecordData, useCommand } from "./paper";
import { Activity, Outcome } from "./activity";
import "./review.css";

type Desk = S["ReviewDesk"];
function Source({ id }: { id: string }) {
  const { data, error } = useRemote<S["Row"]>("review/records/" + id);
  return data ? (
    <div className="paper">
      <p>
        Frozen record · {date(String(data.at))} · revision {String(data.rev)}
      </p>
      <RecordData value={data.body} title="Evidence, rules and inputs" />
    </div>
  ) : (
    <Loading error={error} />
  );
}

function change(value: string | null) {
  return value === null ? "Unverified" : signed(value) + "%";
}

function Finding({ item }: { item: S["Finding"] }) {
  const { open } = useApp();
  return (
    <>
      <div className="line">
        <strong className="number">
          {item.change === null ? "Unverified" : signed(item.change) + "%"}
        </strong>{" "}
        quarterly revenue · year over year
      </div>
      <p>
        {item.declining}/{item.peers.length} reporting peers declined ·{" "}
        {item.peers.length}/{item.eligible} covered.{" "}
        {item.peers
          .map((p) => String(p.name) + " " + signed(String(p.change)) + "%")
          .join(" · ")}
      </p>
      {item.citations
        .filter((c) => c.quote)
        .map((c) => (
          <blockquote key={c.accession}>
            {c.quote}
            <small>
              {c.source.endsWith("05") ? "Customer" : "Supplier"} ·{" "}
              {c.accession} · {c.locator}
            </small>
          </blockquote>
        ))}
      <p>
        <b>Stopped · {item.stop}</b> · Next check {date(item.next_check)}
      </p>
      <p>{item.gaps.join(" ")}</p>
      <details>
        <summary>
          {item.citations.length} citations · {item.families} document families
        </summary>
        {item.citations.map((c, i) => (
          <div key={i} className="sourceRow">
            {c.id ? (
              <Proof id={c.id}>{c.accession}</Proof>
            ) : (
              <strong>{c.accession}</strong>
            )}{" "}
            · {c.value ? money(c.value) : c.quote}
            <small>
              {c.source} · {c.period} · published {date(c.published)}
              <br />
              {c.locator}
            </small>
          </div>
        ))}
      </details>
      <details>
        <summary>Retrieval trail</summary>
        {item.steps.map((step, i) => (
          <p key={i}>
            {String(step.round)} · {String(step.cik)} · {String(step.kind)} ·{" "}
            {String(step.status)}
          </p>
        ))}
      </details>
      {item.previous && (
        <button
          className="link"
          onClick={() =>
            open({
              title: "Previous investigation",
              content: <Source id={item.previous!} />,
            })
          }
        >
          Inspect earlier inputs
        </button>
      )}
    </>
  );
}

function Candidate({
  item,
  run,
  desk,
}: {
  item: S["Candidate"];
  run: S["Record_Screen_"];
  desk: Desk;
}) {
  const choice = desk.choices[item.id];
  const { send, busy, issue } = useCommand();
  const [reason, setReason] = useState("");
  const [accept, setAccept] = useState(false);
  const savedAction = String(choice?.body.action ?? "open");
  const action =
    savedAction === "snooze" &&
    Date.parse(String(choice.body.until)) <= Date.parse(desk.now)
      ? "open"
      : savedAction;
  function choose(action: string) {
    send(
      "screens/" + run.name + "/" + item.id,
      { action, reason },
      () => setAccept(false),
      choice?.rev ?? 0,
    );
  }
  return (
    <details open={action === "add"}>
      <summary>
        {item.symbol} · {item.reasons.join(" / ")}
        {action !== "open" && (
          <small>
            {action === "add"
              ? "On watchlist"
              : action === "dismiss"
                ? "Dismissed"
                : "Snoozed"}
          </small>
        )}
      </summary>
      <p>
        CIK {item.cik} · {run.body.day} ·{" "}
        {item.spread === null ? "Missing price pair" : "Aligned daily closes"} ·{" "}
        {action === "add"
          ? "Added prospectively"
          : action === "snooze"
            ? "Snoozed until " + date(String(choice.body.until))
            : action === "dismiss"
              ? "Dismissed · " + String(choice.body.reason)
              : "Off watchlist"}
      </p>
      {action === "add" && (
        <p>
          Effective {date(choice.at)} · <a href="/#watchlist">Open watchlist</a>
        </p>
      )}
      {action !== "add" && (
        <>
          {accept ? (
            <>
              <p>
                Create a separate watchlist for {item.symbol} and {item.proxy}.
                Attach a question to monitor it. Earlier screens and trial
                membership stay fixed.
              </p>
              <div className="line">
                <button
                  disabled={busy}
                  className="primary"
                  onClick={() => choose("add")}
                >
                  Confirm addition
                </button>
                <button onClick={() => setAccept(false)}>Cancel</button>
              </div>
            </>
          ) : (
            <>
              <div className="line">
                <button onClick={() => setAccept(true)}>
                  Add to watchlist
                </button>
                <button disabled={busy} onClick={() => choose("snooze")}>
                  Snooze 7 days
                </button>
              </div>
              <label>
                Dismissal reason
                <input
                  value={reason}
                  maxLength={240}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
              <button
                disabled={busy || !reason.trim()}
                onClick={() => choose("dismiss")}
              >
                Dismiss
              </button>
            </>
          )}
          {issue}
        </>
      )}
    </details>
  );
}

function Research({ desk, discover }: { desk: Desk; discover: boolean }) {
  const { open } = useApp();
  const [ref, setRef] = useState(locator("investigation") ?? "");
  const run = ref
    ? desk.investigations.find((i) => i.digest === ref)
    : desk.investigations[0];
  if (ref && !run) return <p role="alert">Investigation unavailable</p>;
  const hits = desk.screens.flatMap((r) =>
    r.body.candidates.map((c) => ({ c, r })),
  );
  const active = hits.filter(({ c }) => {
    const status = desk.choices[c.id]?.body;
    return (
      !status ||
      (status.action === "snooze" &&
        Date.parse(String(status.until)) <= Date.parse(desk.now))
    );
  });
  const archived = hits.filter((h) => !active.includes(h));
  return (
    <div className="stack">
      {!discover && run && (
        <article className="card pad">
          <div className="label">Investigation · {date(run.at)}</div>
          <h2>{run.body.title}</h2>
          <label>
            Evidence revision
            <select value={run.digest} onChange={(e) => setRef(e.target.value)}>
              {desk.investigations.map((r) => (
                <option value={r.digest} key={r.digest}>
                  {date(r.at)} · {change(r.body.change)}
                  {r.body.delta !== null
                    ? " (" + signed(r.body.delta) + " pp)"
                    : ""}
                </option>
              ))}
            </select>
          </label>
          <Finding item={run.body} />
          <p>
            <button
              className="link"
              onClick={() =>
                open({
                  title: "Investigation record",
                  content: <Source id={run.digest} />,
                })
              }
            >
              Inspect frozen record
            </button>
          </p>
        </article>
      )}
      {discover && (
        <aside className="card pad">
          <div className="label">Discovery</div>
          <h2>Screen queue</h2>
          <p>For monitoring only. A screen does not recommend an allocation.</p>
          <p>
            Absolute spread ≥ 3 pp or material filing. Ranked by number of hits,
            then spread magnitude.
          </p>
          {!desk.screens.length && <p>No completed screen yet.</p>}
          {active.map(({ r, c }) => (
            <Candidate key={r.digest + c.id} item={c} run={r} desk={desk} />
          ))}
          {desk.screens.length > 0 && !active.length && (
            <p>No open candidates.</p>
          )}
          {archived.length > 0 && (
            <details open>
              <summary>Reviewed and snoozed · {archived.length}</summary>
              {archived.map(({ r, c }) => (
                <Candidate key={r.digest + c.id} item={c} run={r} desk={desk} />
              ))}
            </details>
          )}
          {desk.screens.map((r) => (
            <details key={r.digest}>
              <summary>{r.body.day} · coverage</summary>
              <p>{r.body.basis}</p>
              {Object.entries(r.body.counts).map(([key, n]) => (
                <p key={key}>
                  <b>{key}</b> · {n.searched} searched · {n.eligible} eligible ·{" "}
                  {n.checked} checked · {n.missing} missing · {n.flagged}{" "}
                  flagged
                </p>
              ))}
              <button
                onClick={() =>
                  open({
                    title: "Screen inputs",
                    content: <Source id={r.digest} />,
                  })
                }
              >
                Inspect session
              </button>
            </details>
          ))}
        </aside>
      )}
    </div>
  );
}

function Note({ record, desk }: { record: S["Record_Weekly_"]; desk: Desk }) {
  const saved = desk.notes[record.name];
  const [text, setText] = useState(String(saved?.body.text ?? ""));
  const { send, busy, issue } = useCommand();
  return (
    <div>
      <label>
        Which finding changed a decision?
        <textarea
          maxLength={500}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      </label>
      <button
        disabled={busy || !text.trim() || text === saved?.body.text}
        onClick={() =>
          send(
            "weekly/" + encodeURIComponent(record.name) + "/note",
            { text },
            () => {},
            saved?.rev ?? 0,
          )
        }
      >
        Save private note
      </button>
      {issue}
    </div>
  );
}

function Issue({ desk }: { desk: Desk }) {
  const { open } = useApp();
  const [ref, setRef] = useState(locator("weekly") ?? "");
  const record = ref
    ? desk.issues.find((i) => i.digest === ref)
    : desk.issues[0];
  if (ref && !record) return <p role="alert">Weekly edition unavailable</p>;
  if (!record)
    return (
      <p className="card pad">
        First weekly review due Saturday at 9 am Pacific.
      </p>
    );
  const versions = desk.issues.filter((i) => i.name === record.name);
  const newest = versions[0];
  const original = versions.at(-1)!;
  const w = record.body;
  const last = w.runs.at(-1);
  const a = w.accuracy;
  const quiet = w.status === "quiet";
  const candidates = w.screens.flatMap((r) =>
    r.candidates.map((c) => c.symbol),
  );
  return (
    <article className="card">
      <div className="cover">
        <div className="line">
          <span className="label">
            <CalendarDays /> Weekly review
          </span>
          <Badge warn={w.status === "partial"}>{w.status}</Badge>
        </div>
        <h2>
          {quiet
            ? "No new activity in the review journal"
            : last && last.delta !== null && Number(last.delta) !== 0
              ? "Supplier revenue revised by " +
                signed(last.delta) +
                " percentage points"
              : last
                ? "Supplier evidence updated"
                : "Decisions and coverage"}
        </h2>
        <div className="line">
          {date(w.start)} – {date(w.cutoff)} · published {date(record.at)}
        </div>
      </div>
      <div className="pad">
        {last?.ref && <CompanionLink source={last.ref} />}
        <label>
          Weekly issue
          <select
            value={record.digest}
            onChange={(e) => setRef(e.target.value)}
          >
            {desk.issues.map((r) => (
              <option key={r.digest} value={r.digest}>
                {date(r.body.cutoff)} ·{" "}
                {r.rev === 1 ? "Original" : "Correction " + (r.rev - 1)} ·{" "}
                {r.body.status}
              </option>
            ))}
          </select>
        </label>
        {record.digest !== newest.digest && (
          <div className="notice">
            This issue has a later correction.{" "}
            <button className="link" onClick={() => setRef(newest.digest)}>
              Read latest correction
            </button>
          </div>
        )}
        {w.correction && (
          <div className="notice">
            <b>Later correction · {date(w.correction.at)}</b>
            <br />
            {w.correction.portfolio} v{w.correction.rev} ·{" "}
            {money(w.correction.result.equity)} ·{" "}
            {w.correction.result.gaps.join(" · ") || "Reconciled"}. Original
            cutoff figures follow.{" "}
            <button className="link" onClick={() => setRef(original.digest)}>
              Open original issue
            </button>
          </div>
        )}
        {quiet && (
          <p>
            No journal changes. This does not establish live source coverage.
          </p>
        )}
        {!quiet && (
          <div className="layout">
            <div>
              {last && (
                <>
                  <h3>{last.title}</h3>
                  <p>
                    {w.runs.map((r) => change(r.change)).join(" → ")} ·{" "}
                    {last.declining}/{last.peers.length} reporting peers
                    declined · coverage {last.peers.length}/{last.eligible}
                  </p>
                  <p>
                    {last.gaps.join(" ")} Next check {date(last.next_check)}.
                  </p>
                  {w.runs.map((run, i) => (
                    <details key={i}>
                      <summary>
                        {date(run.known)} · {change(run.change)} · evidence
                      </summary>
                      <Finding item={run} />
                    </details>
                  ))}
                </>
              )}
              {candidates.length > 0 && (
                <p>
                  <b>Flagged</b> · {candidates.join(", ")} ·{" "}
                  <a href="/#discover">Inspect queue</a>
                </p>
              )}
              {w.catalysts.map((c, i) => (
                <p key={i}>
                  Next · {date(String(c.due))} · {String(c.title)}
                </p>
              ))}
              {w.decisions.map((d, i) => (
                <p key={i}>
                  <a href="#decisions">
                    {String(d.session)} · {String(d.choice)}
                  </a>{" "}
                  · proposal {String(d.id).slice(0, 8)}
                  <button
                    className="link"
                    onClick={() =>
                      open({
                        title: "Decision at cutoff",
                        content: (
                          <div className="paper">
                            <RecordData value={d} title="Frozen decision" />
                          </div>
                        ),
                      })
                    }
                  >
                    Inspect
                  </button>
                </p>
              ))}
              {w.trials.map((t, i) => (
                <p key={i}>
                  <a href="#experiments">Study {String(t.trial).slice(0, 8)}</a>{" "}
                  · {String(t.verdict)}
                  {t.verdict === "rejected"
                    ? " · missed registered comparison thresholds"
                    : t.verdict === "insufficient"
                      ? " · insufficient history or coverage"
                      : ""}
                </p>
              ))}
              {w.books.map((b, i) => (
                <details key={i}>
                  <summary>
                    {b.portfolio} v{b.rev} · {money(b.equity)} ·{" "}
                    {b.gaps.length ? "Incomplete" : "Reconciled"}
                  </summary>
                  <Outcome result={b} />
                </details>
              ))}
            </div>
            <aside>
              <h3>Research accuracy</h3>
              <strong className="number">
                {a.resolved ? a.correct + " / " + a.resolved : "Unavailable"}
              </strong>
              <p>
                Correct among resolved claims so far. {a.incorrect} incorrect ·{" "}
                {a.unresolved} pending · {a.abstained} abstained ·{" "}
                {a.unscorable} unscorable · {a.revised} revised (overlap).
              </p>
              <p>Extraction quality and financial results are separate.</p>
              <details>
                <summary>Frozen predictions</summary>
                {w.claims.map((r) => (
                  <p key={String(r.digest)}>
                    <b>{String((r.body as S["Row"]).claim)}</b>
                    <br />
                    {String((r.body as S["Row"]).criterion)} · due{" "}
                    {date(String((r.body as S["Row"]).due))}
                  </p>
                ))}
              </details>
              {w.gaps.length > 0 && (
                <details>
                  <summary>{w.gaps.length} coverage gaps</summary>
                  {w.gaps.map((g) => (
                    <p key={g}>{g}</p>
                  ))}
                </details>
              )}
              {w.reports.map((r) => (
                <p key={String(r.id)}>
                  <button
                    className="link"
                    onClick={() =>
                      open({
                        title: "Daily brief",
                        content: <Brief id={String(r.id)} />,
                      })
                    }
                  >
                    {date(String(r.cutoff))} · {String(r.status)}{" "}
                    <ArrowRight size={15} />
                  </button>
                </p>
              ))}
            </aside>
          </div>
        )}
        <details>
          <summary>Issue history and notes</summary>
          <p>
            Coverage is limited to the fictional schedule. No live monitoring.
          </p>
          <button
            onClick={() =>
              open({
                title: "Weekly manifest",
                content: <Source id={record.digest} />,
              })
            }
          >
            Inspect dated inputs
          </button>
          <Note key={record.name} record={record} desk={desk} />
        </details>
      </div>
    </article>
  );
}

export function Review({ page }: { page: string }) {
  const { data } = useApp();
  const [desk, setDesk] = useState<Desk>();
  const [error, setError] = useState("");
  useEffect(() => {
    let alive = true;
    request<Desk>("review")
      .then((d) => {
        if (alive) {
          setDesk(d);
          setError("");
        }
      })
      .catch((e) => {
        if (alive) setError(e.message);
      });
    return () => {
      alive = false;
    };
  }, [data]);
  if (error) return <p role="alert">{error}</p>;
  if (
    !desk ||
    !["Reports", "Discover", "Research", "Paper trading", "Settings"].includes(
      page,
    )
  )
    return null;
  if (page === "Settings")
    return (
      <div className="paper review card pad">
        <h2>Research costs</h2>
        <p>
          External AI · <b>{String(desk.policy.mode)}</b> · $0 budget ·{" "}
          {String(desk.policy.reservations)} fixture reservations
        </p>
        <p>
          No approved account or plan check. Deterministic reports continue
          without a model. Gemini, cloud inference and broker connections are
          disabled.
        </p>
        {desk.policy.checked ? (
          <RecordData
            title="Last fixture quota check"
            value={desk.policy.checked}
          />
        ) : (
          <small>Last external eligibility check · none</small>
        )}
        <p>{desk.investigations[0]?.body.gaps.join(" ")}</p>
      </div>
    );
  if (!desk.enabled)
    return page === "Research" && !locator("investigation") ? null : (
      <p>Weekly research unavailable. Use the supplier workspace.</p>
    );
  return (
    <div className="paper review">
      {page === "Reports" ? (
        <Issue desk={desk} />
      ) : page === "Research" || page === "Discover" ? (
        <Research desk={desk} discover={page === "Discover"} />
      ) : (
        <section id="activity" aria-label="Fictional activity">
          <Activity desk={desk} />
        </section>
      )}
    </div>
  );
}
