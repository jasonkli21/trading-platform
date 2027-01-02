import { href } from "./routes";
import { useState } from "react";
import { useRemote, useApp, request, Loading, date, type S } from "./shared";
import "./analysts.css";

function Weekly({ id }: { id: number }) {
  const { data: n, error } = useRemote<S["NoteView"]>("analysts/" + id);
  const { open } = useApp();
  if (!n)
    return (
      <Loading
        error={
          error ? "Unknown analysis or display rights unavailable." : undefined
        }
      />
    );
  function cite(x: S["EvidenceField"]) {
    open({
      title: x.issuer + " · " + x.period,
      content: <Citation id={id} reference={x.ref} />,
    });
  }
  return (
    <>
      <h2>{n.cards[0].text}</h2>
      <p>{n.status}</p>
      <div className="observations">
        {n.cards.map((c) => (
          <div key={c.analyst}>
            <strong>{c.analyst}</strong>
            {c !== n.cards[0] && <p>{c.text}</p>}
            <div className="controls">
              {c.refs.map((ref) => {
                const x = n.items.find((r) => r.ref === ref)!;
                return (
                  <button className="link" key={ref} onClick={() => cite(x)}>
                    {x.quote ? x.role : x.issuer + " · " + x.period.slice(0, 4)}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <p>
        <b>What changed</b> · {n.change}
      </p>
      <details>
        <summary>Follow-up record</summary>
        {[...n.checks, ...n.gaps].map((g) => (
          <p key={g}>{g}</p>
        ))}
      </details>
      <p>
        <b>Next review</b> · {date(n.due)} · Look for an independent shipment
        disclosure and missing peer results.
      </p>
      <small>
        Evidence through {date(n.cutoff)} · Written {date(n.generated)} ·{" "}
        {n.decision}
      </small>
    </>
  );
}

function Historical({ id }: { id: number }) {
  const { data: n, error } = useRemote<S["StudyNote"]>(
    "analysts/" + id + "/study",
  );
  const { open } = useApp();
  if (!n)
    return (
      <Loading
        error={
          error ? "Unknown analysis or display rights unavailable." : undefined
        }
      />
    );
  return (
    <>
      <h2>
        Rotation beat{" "}
        {n.controls
          .filter((x) => Number(x.pp) > 0)
          .map(
            (x) =>
              ({
                equal: "equal sectors",
                lower: "lower exposure",
                higher: "higher exposure",
                trend: "trend",
              })[x.path] ?? x.path,
          )
          .join(" and ")}{" "}
        and trailed{" "}
        {n.controls
          .filter((x) => Number(x.pp) < 0)
          .map(
            (x) =>
              ({
                equal: "equal sectors",
                lower: "lower exposure",
                higher: "higher exposure",
                trend: "trend",
              })[x.path] ?? x.path,
          )
          .join(" and ")}
        .
      </h2>
      <p>
        <b>Insufficient evidence</b> · Reconstructed with a 60-session ranking
        window. Observed paired fills unavailable. The separate search
        selected no window and its 2025 test stays sealed.
      </p>
      <p>
        Rotation net{" "}
        {Number(n.net) * 100 === 0 ? "0" : (Number(n.net) * 100).toFixed(2)}% ·{" "}
        {n.controls
          .map((x) => x.path + " " + (Number(x.net) * 100).toFixed(2) + "%")
          .join(" · ")}
      </p>
      <div className="controls">
        {n.controls.map((x) => (
          <button
            key={x.path}
            onClick={() =>
              open({
                title: "Rotation vs " + x.path,
                content: <BenchmarkEvidence note={id} path={x.path} />,
              })
            }
          >
            {x.path} · {Number(x.pp) > 0 ? "+" : ""}
            {Number(x.pp).toFixed(3)} pp
          </button>
        ))}
      </div>
      <p>
        {n.paired} paired decisions · {n.changes} target changes including
        entry. {n.coverage}
      </p>
      <details>
        <summary>Blocked decision · {n.blocked.day}</summary>
        <p>
          {n.blocked.reason} · rotation · {date(n.blocked.cutoff)}
        </p>
        <button
          onClick={() =>
            open({
              title: "Frozen decision",
              content: <BlockedEvidence note={id} />,
            })
          }
        >
          Inspect coverage
        </button>
      </details>
      <details>
        <summary>Study pins and limitations</summary>
        {n.proofs.map((x) => (
          <p key={x.id}>
            <a href={href("Experiments", "study", x.id)}>
              {x.name} · {x.test}
            </a>{" "}
            · {x.reason}
            <br />
            Study {x.id}
            <br />
            Economic digest {x.economic}
            <br />
            Artifact {x.artifact}
          </p>
        ))}
        Snapshot {n.snapshot}
      </details>
      <h3>Separate reconstructed history</h3>
      {n.history.map((x) => (
        <details key={x.cutoff}>
          <summary>
            {x.cutoff.slice(0, 16)} UTC · {x.text}
          </summary>
          <p>{x.field}</p>
          {x.refs.map((r) => (
            <p key={r.digest}>
              {r.source} · {r.revision} · released {date(r.published)} · locally
              visible {date(r.visible)}
              <br />
              {r.digest}
            </p>
          ))}
        </details>
      ))}
      <small>Retrospective · {date(n.generated)}</small>
    </>
  );
}

function BenchmarkEvidence({ note, path }: { note: number; path: string }) {
  const { data, error } = useRemote<S["StudyNote"]>(
    "analysts/" + note + "/study",
  );
  if (!data) return <Loading error={error} />;
  const control = data.controls.find((row) => row.path === path);
  const fixed = data.proofs.find((row) => row.name === "fixed");
  if (!control || !fixed)
    return <Loading error="Benchmark evidence unavailable." />;
  return (
    <div className="analyst">
      <p>
        Net return fractions · rotation {data.net} · {path} {control.net}
      </p>
      <p>
        Difference {control.pp} percentage points · {control.blocks} blocked
      </p>
      <p>
        {data.bp} bp · delay {data.delay} · summary.cells[0].paths
      </p>
      Study {fixed.id}
      <p>Artifact {fixed.artifact}</p>
    </div>
  );
}

function BlockedEvidence({ note }: { note: number }) {
  const { data, error } = useRemote<S["StudyNote"]>(
    "analysts/" + note + "/study",
  );
  if (!data) return <Loading error={error} />;
  const fixed = data.proofs.find((row) => row.name === "fixed");
  return fixed ? (
    <Trace id={fixed.id} day={data.blocked.day} />
  ) : (
    <Loading error="Decision evidence unavailable." />
  );
}

function Trace({ id, day }: { id: string; day: string }) {
  const { data, error } = useRemote<{
    evidence: {
      view: string;
      members: Record<
        string,
        { valid: number; expected: number; status: string; reasons: string[] }
      >;
    };
  }>("strategies/" + id + "/evidence?path=rotation&day=" + day);
  return data ? (
    <div className="analyst">
      Rotation · {day} · verified decision view {data.evidence.view}
      {Object.entries(data.evidence.members).map(([name, m]) => (
        <p key={name}>
          {name} · {m.status} · {m.valid}/{m.expected} sessions ·{" "}
          {m.reasons.join(" ")}
        </p>
      ))}
    </div>
  ) : (
    <Loading error={error} />
  );
}

type Mode = S["AnalysisAction"]["mode"];
export function Analysts({ page }: { page: string }) {
  const useSupported = useApp().dashboard?.analysts;
  const [seq, refresh] = useState(0);
  const { data: d, error } = useRemote<S["AnalystStatus"]>(
    "analysts?offset=0&refresh=" + seq,
  );
  const [rev, choose] = useState(0);
  const [mode, setMode] = useState<Mode>("off");
  const [busy, setBusy] = useState(false);
  const [message, notify] = useState("");
  const [selected, select] = useState(
    Number(new URLSearchParams(location.search).get("note")),
  );
  function show(id: number) {
    select(id);
    const target = href("Research", "note", id);
    if (location.pathname + location.search + location.hash !== target) {
      history.pushState({ entry: crypto.randomUUID() }, "", target);
      window.dispatchEvent(new PopStateEvent("popstate"));
    }
  }
  async function act(
    action: S["AnalysisAction"]["action"],
    id: number,
    token: string,
  ) {
    setBusy(true);
    notify("");
    try {
      const result = await request<number>(
        "analysts",
        "POST",
        { id, action, mode },
        token,
      );
      if (action === "run") {
        select(result);
        history.replaceState(
          history.state,
          "",
          href("Research", "note", result),
        );
      }
      notify(
        action === "queue"
          ? "Queued for local analysis"
          : action === "run"
            ? "Published"
            : "Cancelled",
      );
    } catch (e) {
      notify((e as Error).message);
    } finally {
      refresh((v) => v + 1);
      setBusy(false);
    }
  }
  if (!d && error && !selected && !useSupported) return null;
  if (!d)
    return error ? (
      <Loading error={error} />
    ) : page === "Experiments" ? (
      <div className="card pad study-loading" role="status">
        Checking the study catalog…
      </div>
    ) : null;
  const notes = d.runs.filter((j) => j.state === "published" && j.revision);
  const active = d.runs.find((j) => ["queued", "running"].includes(j.state));
  const h = d.runs.find((j) => j.state === "published" && !j.revision);
  const historicalId = page === "Experiments" ? selected || h?.id : undefined;
  const n =
    notes.find((j) => j.id === selected) ?? (selected ? undefined : notes[0]);
  const weeklyId = selected || n?.id;
  const latestBoundary = d.boundaries.at(-1);
  const cut = d.boundaries.find((x) => x.revision === rev) ?? latestBoundary;
  if (page === "Settings")
    return (
      <details className="card pad analyst">
        <summary>
          Analysis · inference off · {d.external} external calls
        </summary>
        <p>
          {d.profile} · {d.reserved}/10 simulated attempts in 24 hours across
          the workspace. Two per investigation. Deterministic analysis remains
          available unless paused.
        </p>
        {d.routes?.map((line) => (
          <p key={line}>{line}</p>
        ))}
        {Object.entries(d.gates).map(([name, g]) => (
          <p key={name}>
            {name} · {g}
          </p>
        ))}
      </details>
    );
  if (!historicalId && !cut && !weeklyId) return null;
  if (page === "Today" && !h)
    return (
      <p>
        <a href="#research">
          Research companion · {date(cut?.cutoff)} · {notes.length} separate
          notes
        </a>
      </p>
    );
  if (!historicalId && page !== "Research") return null;
  if (!historicalId && !cut && !weeklyId) return null;
  return (
    <section
      id="analysis"
      className="card pad analyst"
      aria-label="Research companion"
    >
      <div className="label">
        Fictional research ·{" "}
        {historicalId ? "Benchmark review" : "Supplier sales"}
      </div>
      {historicalId ? (
        <div className="study-summary">
          <Historical key={historicalId} id={historicalId} />
        </div>
      ) : (
        <>
          <div className="controls">
            {notes
              .slice()
              .reverse()
              .map((r) => (
                <button
                  key={r.id}
                  aria-pressed={r === n}
                  onClick={() => show(r.id)}
                >
                  #{r.id} ·{" "}
                  {r.revision === 1 ? "Original" : "Revision " + r.revision} ·{" "}
                  {r.mode === "off"
                    ? "local"
                    : r.mode === "reject"
                      ? "fallback"
                      : "simulation"}
                </button>
              ))}
          </div>
          {n && latestBoundary && n.revision < latestBoundary.revision && (
            <p>Earlier evidence · a later finding is available.</p>
          )}
          {weeklyId ? (
            <Weekly key={weeklyId} id={weeklyId} />
          ) : (
            <p>No notes yet. Preview the confirmed evidence below.</p>
          )}
          <hr />
          {d.paused ? (
            <p>Analysis paused</p>
          ) : active ? (
            <div className="controls">
              Run #{active.id} · {active.state}
              <button
                disabled={
                  busy || (active.state === "running" && !active.expired)
                }
                onClick={() => act("run", active.id, active.preview)}
              >
                Run analysis
              </button>
              <button
                disabled={busy}
                onClick={() => act("cancel", active.id, active.preview)}
              >
                Cancel analysis
              </button>
              {active.state === "running" && !active.expired && (
                <button disabled={busy} onClick={() => refresh((v) => v + 1)}>
                  Refresh run status
                </button>
              )}
            </div>
          ) : (
            cut && (
              <>
                <h3>Preview a local analysis</h3>
                <div className="controls">
                  <select
                    aria-label="Evidence cutoff"
                    value={cut.revision}
                    onChange={(e) => choose(Number(e.target.value))}
                  >
                    {d.boundaries.map((x) => (
                      <option key={x.revision} value={x.revision}>
                        {date(x.cutoff)}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label="Analysis mode"
                    value={mode}
                    onChange={(e) => setMode(e.target.value as Mode)}
                  >
                    <option value="off">Deterministic</option>
                    <option value="recorded">Recorded simulation</option>
                    <option value="reject">Simulate a wrong answer</option>
                  </select>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => act("queue", cut.revision, cut.preview)}
                  >
                    Confirm analysis
                  </button>
                </div>
                <p>
                  {cut.summary} Question v{cut.question} · {cut.documents}/8
                  documents · two rounds · {cut.remaining}/2 attempts left ·{" "}
                  {d.reserved}/10 used in 24 hours · no external calls
                </p>
              </>
            )
          )}
          <span role="status">
            {message || (d.runs[0]?.state === "cancelled" ? "Cancelled" : "")}
          </span>
        </>
      )}
    </section>
  );
}

function Citation({ id, reference }: { id: number; reference: string }) {
  const { data, error } = useRemote<S["NoteView"]>("analysts/" + id);
  const x = data?.items.find((item) => item.ref === reference);
  if (!x) return <Loading error={error} />;
  return (
    <div className="analyst">
      <h2>
        {x.quote ??
          (x.value
            ? Number(x.value).toLocaleString("en-US") + " USD"
            : "Pending")}
      </h2>
      <p>
        {x.quote
          ? "Exact passage · end excluded"
          : "Consolidated US GAAP · units"}{" "}
        · {x.locator}
      </p>
      <p>
        {x.source} · {x.accession}
      </p>
      <p>
        Released {date(x.published)}
        <br />
        Finding confirmed {date(x.visible)}
      </p>
      <small>{x.hash}</small>
    </div>
  );
}

export function CompanionLink({
  source,
  study = false,
}: {
  source: string;
  study?: boolean;
}) {
  const { data } = useRemote<number | null>("analysts/link/" + source);
  return data ? (
    <p>
      <a href={href(study ? "Experiments" : "Research", "note", data)}>
        {study
          ? "Open benchmark interpretation"
          : "Open separately dated research note"}
      </a>
    </p>
  ) : null;
}
