import { href, locator } from "./routes";
import { useState, type FormEvent } from "react";
import { Plus, Pause, Play, Pencil, History, Trash2, Mail } from "lucide-react";
import {
  type Watch,
  type Question,
  type S,
  useApp,
  date,
  request,
  useRemote,
  Loading,
  Finding,
  Coverage,
  Badge,
} from "./shared";

const blank = { name: "", cik: "" };
const defaults: S["Watchlist"] = {
  title: "",
  issuer: blank,
  peers: [],
  funds: [],
  paused: false,
};
function Editor({
  list,
  question,
  onlyList = false,
}: {
  list?: Watch;
  question?: Question;
  onlyList?: boolean;
}) {
  const { data, close, reload } = useApp();
  const [w, setW] = useState(list?.spec ?? defaults);
  const [q, setQ] = useState<S["Question"]>(
    question?.spec ?? {
      title: "",
      method: "quarterly-revenue",
      supports: "decline",
      watchlist: onlyList ? "" : (data.watchlists[0]?.id ?? ""),
      cadence: 10,
      horizon: 60,
      expiry: 120,
      paused: false,
    },
  );
  const [funds, setFunds] = useState(w.funds.join(", "));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [keys] = useState(() => new Map<string, string>());
  const [partial, savedList] = useState<Watch>();
  function keyFor(path: string, body: unknown) {
    const signature = JSON.stringify([path, body]);
    const key = keys.get(signature) ?? crypto.randomUUID();
    keys.set(signature, key);
    return key;
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      let id = q.watchlist;
      if (!id || onlyList) {
        const body = {
          ...w,
          funds: funds
            .toUpperCase()
            .split(/[,\s]+/)
            .filter(Boolean),
        };
        const saved = await request<Watch>(
          list ? "watchlists/" + list.id : "watchlists",
          list ? "PATCH" : "POST",
          body,
          list?.rev,
          keyFor("list", body),
        );
        id = saved.id;
        if (!onlyList) {
          savedList(saved);
          setQ({ ...q, watchlist: id });
        }
      }
      if (!onlyList) {
        const body = { ...q, watchlist: id };
        await request(
          question ? "questions/" + question.id : "questions",
          question ? "PATCH" : "POST",
          body,
          question?.rev,
          keyFor("question", body),
        );
      }
      await reload();
      close();
    } catch (err) {
      setError((err as Error).message);
      await reload();
    } finally {
      setBusy(false);
    }
  }
  function issuer(
    i: S["Issuer"],
    update: (v: S["Issuer"]) => void,
    index?: number,
  ) {
    return (
      <div className="fields" key={index ?? "main"}>
        <label>
          {index === undefined ? "Primary issuer" : "Peer " + (index + 1)}
          <input
            value={i.name}
            placeholder="Company name"
            required
            maxLength={160}
            onChange={(e) => update({ ...i, name: e.target.value })}
          />
        </label>
        <label>
          SEC CIK
          <input
            required
            pattern="[0-9]{1,10}"
            inputMode="numeric"
            placeholder="1–10 digits"
            value={i.cik}
            onChange={(e) => update({ ...i, cik: e.target.value })}
          />
        </label>
        {index !== undefined && (
          <button
            aria-label={"Remove peer " + (index + 1)}
            type="button"
            className="icon"
            onClick={() =>
              setW({ ...w, peers: w.peers.filter((_, n) => n !== index) })
            }
          >
            <Trash2 />
          </button>
        )}
      </div>
    );
  }
  return (
    <form
      onSubmit={submit}
      aria-describedby={error ? "editor-error" : undefined}
    >
      {partial && (
        <p role="status">
          Watchlist saved · {partial.spec.title}. The question is still
          unconfirmed. Retry the question or review Watchlist.
        </p>
      )}
      {!onlyList && (
        <>
          <label>
            Research question
            <textarea
              value={q.title}
              onChange={(e) => setQ({ ...q, title: e.target.value })}
              placeholder="Is demand weakening among chip suppliers?"
              required
              minLength={3}
              maxLength={300}
            />
          </label>
          <label>
            Watchlist
            <select
              value={q.watchlist}
              onChange={(e) => setQ({ ...q, watchlist: e.target.value })}
            >
              {partial && !data.watchlists.some((w) => w.id === partial.id) && (
                <option value={partial.id}>{partial.spec.title}</option>
              )}
              {data.watchlists.map((w) => (
                <option value={w.id} key={w.id}>
                  {w.spec.title}
                  {w.spec.paused ? " (paused)" : ""}
                </option>
              ))}
              <option value="">Create a new watchlist</option>
            </select>
          </label>
        </>
      )}
      {(!q.watchlist || onlyList) && (
        <>
          <label>
            Watchlist name
            <input
              placeholder="Chip suppliers"
              required
              value={w.title}
              onChange={(e) => setW({ ...w, title: e.target.value })}
            />
          </label>
          {issuer(w.issuer, (i) => setW({ ...w, issuer: i }))}
          {w.peers.map((p, i) =>
            issuer(
              p,
              (v) =>
                setW({ ...w, peers: w.peers.map((x, n) => (n === i ? v : x)) }),
              i,
            ),
          )}
          {w.peers.length < 10 && (
            <button
              type="button"
              onClick={() => setW({ ...w, peers: [...w.peers, blank] })}
            >
              <Plus />
              Add peer
            </button>
          )}
          <label>
            Linked ETF symbols
            <input
              value={funds}
              onChange={(e) => setFunds(e.target.value)}
              placeholder="Separate with commas"
            />
          </label>
          <small>
            Funds provide price context only.{" "}
            {data.mode !== "connected" &&
              "Synthetic mode does not contact providers."}
          </small>
        </>
      )}
      {!onlyList && (
        <>
          <section>
            <h3>Quarterly revenue</h3>
            <p>
              Compare consolidated USD revenue from 10-Q filings with the same
              fiscal quarter last year.
            </p>
          </section>
          <label>
            Evidence supporting this question
            <select
              value={q.supports}
              onChange={(e) =>
                setQ({ ...q, supports: e.target.value as "growth" | "decline" })
              }
            >
              <option value="decline">
                Decline supports · growth contradicts
              </option>
              <option value="growth">
                Growth supports · decline contradicts
              </option>
            </select>
          </label>
          <div className="fields">
            {(["cadence", "horizon", "expiry"] as const).map((field, i) => (
              <label key={field}>
                {
                  ["Check every (min)", "Peer window (days)", "Expiry (days)"][
                    i
                  ]
                }
                <input
                  type="number"
                  required
                  min={i ? 1 : 5}
                  max={[15, 180, 365][i]}
                  value={q[field] || ""}
                  onChange={(e) => setQ({ ...q, [field]: +e.target.value })}
                />
              </label>
            ))}
          </div>
        </>
      )}
      {error && (
        <p role="alert" id="editor-error">
          {error}{" "}
          {error.includes("Changed elsewhere") && (
            <button
              type="button"
              onClick={async () => {
                await reload();
                close();
              }}
            >
              Reload and review
            </button>
          )}
        </p>
      )}
      <button className="primary" disabled={busy}>
        {onlyList
          ? "Save watchlist"
          : question
            ? "Save question"
            : "Create question"}
      </button>
    </form>
  );
}
export function Add({ first = false }: { first?: boolean }) {
  const { open } = useApp();
  return (
    <button
      className="primary"
      onClick={() => open({ title: "New question", content: <Editor /> })}
    >
      <Plus />
      {first ? "Set up your first question" : "New question"}
    </button>
  );
}
function Versions({ path }: { path: string }) {
  const { data, error } = useRemote<(Question | Watch)[]>(path);
  const { data: app } = useApp();
  return data ? (
    <>
      {data.map((v) => (
        <section key={v.rev}>
          <b>
            Version {v.rev} · {date(v.at, app.preferences.spec.zone)}
          </b>
          <h3>{v.spec.title}</h3>
          <small>{v.spec.paused ? "Paused" : "Active"}</small>
          {"issuer" in v.spec ? (
            <>
              <p>
                {v.spec.issuer.name} · CIK {v.spec.issuer.cik}
              </p>
              <p>
                Peers ·{" "}
                {v.spec.peers
                  .map((p) => p.name + " (" + p.cik + ")")
                  .join(", ") || "None"}
              </p>
              <p>Funds · {v.spec.funds.join(", ") || "None"}</p>
            </>
          ) : (
            <>
              <p>
                Quarterly revenue · {v.spec.supports} supports this question
              </p>
              <p>
                Every {v.spec.cadence} minutes · {v.spec.horizon} day peer
                window · {v.spec.expiry} day expiry
              </p>
              <small>Watchlist ID · {v.spec.watchlist}</small>
            </>
          )}
        </section>
      ))}
    </>
  ) : (
    <Loading error={error} />
  );
}
function Controls({
  item,
  isList = false,
}: {
  item: Question | Watch;
  isList?: boolean;
}) {
  const { open, reload } = useApp();
  const [error, set] = useState("");
  const path = (isList ? "watchlists/" : "questions/") + item.id;
  async function pause() {
    try {
      await request(
        path,
        "PATCH",
        { ...item.spec, paused: !item.spec.paused },
        item.rev,
      );
      await reload();
    } catch (err) {
      set((err as Error).message);
    }
  }
  return (
    <div className="line controls">
      <button
        onClick={() =>
          open({
            title: isList ? "Edit watchlist" : "Edit question",
            content: isList ? (
              <Editor list={item as Watch} onlyList />
            ) : (
              <Editor question={item as Question} />
            ),
          })
        }
      >
        <Pencil />
        Edit
      </button>
      <button onClick={pause}>
        {item.spec.paused ? (
          <>
            <Play />
            Resume
          </>
        ) : (
          <>
            <Pause />
            Pause
          </>
        )}
      </button>
      <button
        onClick={() =>
          open({ title: "Version history", content: <Versions path={path} /> })
        }
      >
        <History />
        <span className="sr-only">Version history </span>v{item.rev}
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}
function Timeline({ id, cursor }: { id: string; cursor?: number }) {
  const { data: app } = useApp();
  const { data, error } = useRemote<S["Claim"][]>(
    "questions/" +
      id +
      "/timeline?limit=10" +
      (cursor ? "&cursor=" + cursor : ""),
  );
  const [more, setMore] = useState(false);
  if (!data) return <Loading error={error} />;
  return (
    <>
      {data.length > 1 && <p>Sales as reported · oldest to newest</p>}
      {data.length > 1 && (
        <div className="line">
          {[...data].reverse().map((c) => (
            <button
              key={c.id}
              onClick={() => {
                const entry = document.getElementById(
                  "claim-" + c.id,
                ) as HTMLDetailsElement;
                entry.open = true;
                entry.querySelector("summary")?.focus();
              }}
            >
              {date(c.at, app.preferences.spec.zone)} ·{" "}
              {c.body.main.state === "verified"
                ? signedChange(c.body)
                : c.body.main.state}
            </button>
          ))}
        </div>
      )}
      {data.map((c) => (
        <details id={"claim-" + c.id} key={c.id}>
          <summary>
            {date(c.at, app.preferences.spec.zone)} ·{" "}
            {c.body.main.state === "verified"
              ? signedChange(c.body)
              : c.body.main.state}
            {c.superseded ? " · revised" : ""}
          </summary>
          <small>
            As known then · {date(c.at, app.preferences.spec.zone)} · Question v
            {c.rev} · Watchlist v{c.body.list_rev}
          </small>
          <Finding body={c.body} />
        </details>
      ))}
      {data.length === 10 &&
        (more ? (
          <Timeline id={id} cursor={data[9].seq} />
        ) : (
          <button onClick={() => setMore(true)}>Earlier entries</button>
        ))}
    </>
  );
}
function signedChange(b: S["Body"]) {
  return (
    Number(b.main.change).toLocaleString("en-US", {
      signDisplay: "exceptZero",
      maximumFractionDigits: 2,
    }) + "%"
  );
}
export function Research({ watch = false }: { watch?: boolean }) {
  const { data, open } = useApp();
  const id = locator("question");
  if (watch)
    return (
      <>
        <Add />{" "}
        <aside className="stack">
          <div className="card pad">
            <div className="row">
              <h2>Watchlists</h2>
              <button
                className="icon"
                aria-label="New watchlist"
                onClick={() =>
                  open({ title: "New watchlist", content: <Editor onlyList /> })
                }
              >
                <Plus />
              </button>
            </div>
            {data.watchlists.map((w) => (
              <section key={w.id}>
                <h3>
                  {w.spec.title}
                  {w.spec.paused ? " · Paused" : ""}
                </h3>
                <b>{w.spec.issuer.name}</b>
                <small>CIK {w.spec.issuer.cik}</small>
                <p>
                  Peers · {w.spec.peers.map((p) => p.name).join(", ") || "None"}
                </p>
                <p>Funds · {w.spec.funds.join(", ") || "None"}</p>
                {data.questions
                  .filter((q) => q.spec.watchlist === w.id)
                  .map((q) => (
                    <p key={q.id}>
                      <a href={href("Research", "question", q.id)}>
                        {q.spec.title}
                      </a>{" "}
                      ·{" "}
                      {q.spec.paused || w.spec.paused ? "Paused" : "Monitoring"}
                      <small>
                        Last finding{" "}
                        {date(
                          data.claims.find((c) => c.question === q.id)?.at,
                          data.preferences.spec.zone,
                        )}
                      </small>
                    </p>
                  ))}
                <Controls item={w} isList />
              </section>
            ))}
          </div>
          <div className="card pad">
            <h3>Next checks</h3>
            <Coverage items={data.coverage} full />
          </div>
        </aside>
      </>
    );
  if (id && !data.questions.some((q) => q.id === id))
    return <p role="alert">Question unavailable</p>;
  return (
    <div className="stack">
      <div className="stack">
        {data.questions.length > 0 && <Add />}
        {data.questions.length === 0 && (
          <div className="card pad">
            <h2>Start with a question</h2>
            <p>Choose an issuer, add peers and track quarterly revenue.</p>
            <Add first />
          </div>
        )}
        {data.questions
          .filter((q) => !id || q.id === id)
          .map((q) => {
            const list = data.watchlists.find(
              (w) => w.id === q.spec.watchlist,
            )!;
            const c = data.claims.find((c) => c.question === q.id);
            const paused = list.spec.paused || q.spec.paused;
            return (
              <article key={q.id} id={q.id} className="card pad">
                <div className="row">
                  <span className="label">{list.spec.title}</span>
                  <Badge warn={paused}>
                    {paused ? "Paused" : "Monitoring"}
                  </Badge>
                </div>
                <h2>{q.spec.title}</h2>
                <p>
                  Revenue {q.spec.supports} supports this question · every{" "}
                  {q.spec.cadence} min · {q.spec.horizon} day peer window ·{" "}
                  {q.spec.expiry} day expiry
                </p>
                <Controls item={q} />
                {paused && (
                  <p className="notice">
                    {list.spec.paused
                      ? "Watchlist paused."
                      : "Question paused."}{" "}
                    Research history is preserved below.
                  </p>
                )}
                {c && !paused && (
                  <section>
                    <div className="row">
                      <span className="label">Latest finding</span>
                      <small>{date(c.at, data.preferences.spec.zone)}</small>
                    </div>
                    <Finding body={c.body} issuer={list.spec.issuer.name} />
                  </section>
                )}
                <section>
                  <h3>Evidence timeline</h3>
                  <Timeline key={c?.id} id={q.id} />
                </section>
              </article>
            );
          })}
      </div>
    </div>
  );
}

function HistoryList({ path }: { path: string }) {
  const { data: app } = useApp();
  const { data, error } = useRemote<Record<string, string>[]>(path);
  if (!data) return <Loading error={error} />;
  return (
    <>
      {!data.length && <p>No activity yet</p>}
      {data.map((d, i) => (
        <section key={i}>
          <b>
            {d.source ??
              (d.key?.startsWith("test:") ? "Channel test" : "Notification")}
          </b>
          <p>
            {d.reason ?? d.attempt ?? d.status} ·{" "}
            {date(d.at ?? d.created ?? d.opened, app.preferences.spec.zone)}
          </p>
          {d.closed && (
            <small>Restored {date(d.closed, app.preferences.spec.zone)}</small>
          )}
          {d.capture && (
            <details>
              <summary>Local capture</summary>
              {JSON.stringify(d.capture)}
            </details>
          )}
        </section>
      ))}
    </>
  );
}
export function Settings() {
  const { data, reload } = useApp();
  const [form, set] = useState(data.preferences.spec);
  const [revision, setRevision] = useState(data.preferences.rev);
  const [result, message] = useState("");
  const [refresh, inc] = useState(0);
  const [busy, setBusy] = useState(false);
  const [testKey, setTestKey] = useState(() => crypto.randomUUID());
  async function save(test: boolean) {
    setBusy(true);
    try {
      if (test) {
        await request(
          "notifications/test",
          "POST",
          undefined,
          undefined,
          testKey,
        );
        setTestKey(crypto.randomUUID());
      } else {
        const saved = await request<S["Version_Preferences_"]>(
          "preferences",
          "PUT",
          form,
          revision,
        );
        setRevision(saved.rev);
      }
      await reload();
      inc((v) => v + 1);
      message(
        test
          ? "Queued. The worker will process this test."
          : "Preferences saved.",
      );
    } catch (err) {
      message((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="layout">
      <div className="stack">
        <div className="card pad">
          <h2>Daily delivery</h2>
          <p>
            Trading days only. Your private inbox always receives the brief.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              save(false);
            }}
          >
            <div className="fields deliveryFields">
              <label>
                Owner timezone
                <input
                  required
                  value={form.zone}
                  onChange={(e) => set({ ...form, zone: e.target.value })}
                />
              </label>
              <label>
                Brief time
                <input
                  type="time"
                  required
                  value={form.hour}
                  onChange={(e) => set({ ...form, hour: e.target.value })}
                />
              </label>
            </div>
            <label className="line">
              <input
                type="checkbox"
                checked={form.email}
                disabled={!data.channel_available && !form.email}
                onChange={(e) => set({ ...form, email: e.target.checked })}
              />
              Email notification ·{" "}
              {!data.channel_available
                ? "unavailable"
                : data.capture
                  ? "local capture only"
                  : "verified owner"}
            </label>
            <small>
              {!data.channel_available
                ? "Email is not configured. Briefs stay in your inbox."
                : data.capture
                  ? "No external email will be sent."
                  : "Test channel sends a real email to your verified address, even when notifications are off."}
            </small>
            <div className="line">
              <button className="primary" disabled={busy}>
                Save preferences
              </button>
              <button
                type="button"
                disabled={busy || !data.channel_available}
                onClick={() => save(true)}
              >
                <Mail />
                Test channel
              </button>
            </div>
            {result && <p role="status">{result}</p>}
          </form>
        </div>
        <div className="card pad">
          <h2>Delivery history</h2>
          <HistoryList
            key={refresh + String(data.heartbeat)}
            path="deliveries"
          />
        </div>
        <div className="card pad">
          <h2>Incidents</h2>
          <HistoryList key={String(data.heartbeat)} path="incidents" />
        </div>
        <Providers />
      </div>
      <aside className="card pad">
        <h2>Source health</h2>
        <p>
          {data.mode === "connected"
            ? "SEC and Tiingo · read only. Configure identification and token on the worker."
            : "Synthetic records only. The demo clock advances in steps."}
        </p>
        <small>
          Worker heartbeat {date(data.heartbeat, data.preferences.spec.zone)}
        </small>
        <Coverage items={data.coverage} full />
      </aside>
    </div>
  );
}

function Providers() {
  const { data, error } = useRemote<S["Status"][]>("providers");
  return (
    <section className="card pad" aria-label="Provider readiness">
      <h2>Provider readiness</h2>
      <p>Local simulation only · External access blocked</p>
      <p>
        Live verification unavailable. Configuration reflects this process. A
        successful stream handshake does not establish ongoing coverage.
      </p>
      {!data ? (
        <Loading error={error} />
      ) : (
        data.map((item) => (
          <details
            key={item.operation}
            style={{ overflowWrap: "anywhere", paddingBlock: "0.5rem" }}
          >
            <summary>
              <strong>
                {item.provider} · {item.operation}
              </strong>{" "}
              · {item.profile}
              <br />
              <small>
                {item.blocker} ·{" "}
                {item.reason ??
                  (item.success
                    ? item.operation === "stream"
                      ? "prior handshake"
                      : "prior local success"
                    : "unchecked")}
              </small>
            </summary>
            <p>
              {item.scope} · {item.interval} · {item.basis} · {item.vintage}
            </p>
            <p>
              {item.rights}.{" "}
              {item.operation === "files"
                ? "No credentials required."
                : item.configured
                  ? "Credentials present."
                  : "Credentials absent."}
            </p>
            <p>Last success {date(item.success)}</p>
            {item.operation !== "files" && (
              <>
                <p>
                  Last attempt {date(item.attempt)} · {item.circuit} · retry{" "}
                  {date(item.retry)}
                </p>
                <p>
                  Account today (UTC) · {item.used ?? "—"} charged slots
                  including {item.reserved ?? "—"} uncertain
                </p>
                <p>
                  Cache {item.freshness}{" "}
                  {item.age_seconds != null &&
                    "· " + item.age_seconds + " s old"}
                </p>
              </>
            )}
          </details>
        ))
      )}
    </section>
  );
}
