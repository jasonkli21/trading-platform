import { href, locator } from "./routes";
import { useEffect, useState, useRef } from "react";
import { Radio, BellOff } from "lucide-react";
import {
  useRemote,
  Loading,
  type S,
  request,
  useApp,
  Proof,
  signed,
} from "./shared";
import "./stream.css";

type Item = S["Alert"];
type Preferences = S["AlertPreferences"];
const stamp = (t?: string | null) =>
  t
    ? new Date(t).toLocaleString("en-US", {
        timeZone: "America/New_York",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      }) + " ET"
    : "—";
function title(a: Item) {
  if (a.symbol === "SEC") return "Revenue direction reversed";
  const change =
    a.proof.percent == null ? "Unavailable" : signed(a.proof.percent) + "%";
  return (
    a.symbol +
    " · " +
    (a.kind === "original"
      ? "Five-minute move"
      : a.kind === "withdrawal"
        ? "Withdrawn"
        : "Revised") +
    " · " +
    change
  );
}

function Details({ initial, refresh }: { initial: Item; refresh: () => void }) {
  const [a, set] = useState(initial);
  const [error, fail] = useState("");
  const f = a.proof,
    bars = f.bars,
    spec = a.spec;
  useEffect(() => {
    let active = true;
    const timer = window.setInterval(async () => {
      if (document.hidden) return;
      try {
        const updated = await request<Item>("alerts/" + a.position);
        if (active) {
          set(updated);
          fail("");
        }
      } catch {
        if (active) fail("Offline · Showing the last known version.");
      }
    }, 2500);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [a.position]);
  async function load(n: number) {
    try {
      set(await request<Item>("alerts/" + n));
      fail("");
    } catch (e) {
      fail((e as Error).message);
    }
  }
  async function ack(action: string) {
    try {
      await request(
        "alerts/" + a.position + "/acknowledge?action=" + action,
        "POST",
        {},
      );
      await load(a.position);
      refresh();
    } catch (e) {
      fail((e as Error).message);
    }
  }
  return (
    <div className="signal">
      <span className="badge warn">
        Simulation · {a.critical ? "Critical" : "Important"}
      </span>
      <h2 aria-live="polite">{title(a)}</h2>
      <p>
        {stamp(a.observed)} · {a.expired ? "Expired" : "Expires"}{" "}
        {stamp(a.expires)}
      </p>
      <div className="line">
        {a.earlier && (
          <button onClick={() => load(a.earlier!)}>Earlier version</button>
        )}
        {a.later && (
          <button onClick={() => load(a.later!)}>Open correction</button>
        )}
      </div>
      {bars && (
        <>
          <p>
            {f.source} · {f.age_seconds}s after close
          </p>
          <h3>
            {f.percent != null && bars[0].close && bars[5].close
              ? "100 × (" +
                bars[5].close +
                " / " +
                bars[0].close +
                " − 1) = " +
                signed(f.percent) +
                "%"
              : "Missing interval"}
          </h3>
          <table>
            <caption>Six one-minute closes through {stamp(f.end)}</caption>
            <thead>
              <tr>
                <th>Minute start</th>
                <th>USD</th>
                <th>Revision</th>
                <th>Receipt</th>
              </tr>
            </thead>
            <tbody>
              {bars.map((b) => (
                <tr key={b.start}>
                  <td>{stamp(b.start)}</td>
                  <td>{b.close ?? "No bar"}</td>
                  <td>{b.revision}</td>
                  <td>{b.seq}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            Independent batch matched at receipt {f.verified} · {f.action}
          </p>
        </>
      )}
      {f.before && f.after && (
        <>
          <h3>{signed(f.delta)} percentage points · verified amendment</h3>
          {[f.before, f.after].map((x, i) => (
            <p key={i}>
              {stamp(i ? f.at : f.prior_at)} · {x.period} · USD
              <br />
              <Proof id={x.ids[0]}>
                {Number(x.value).toLocaleString()}
              </Proof> /{" "}
              <Proof id={x.ids[1]}>{Number(x.base).toLocaleString()}</Proof> − 1
              = {signed(x.change)}%
            </p>
          ))}
        </>
      )}
      <p>
        {f.rule} · Delivery policy {a.policy} · {spec.minimum} and above
        {bars &&
          " · Window cooldown " +
            (f.settings?.[2] ?? spec.cooldown) +
            " min · Entry −" +
            (f.settings?.[0] ?? spec.drop_bp) / 100 +
            "%, rearm −" +
            (f.settings?.[1] ?? spec.reset_bp) / 100 +
            "%"}
        {spec.quiet
          ? " · Quiet " + spec.start + "–" + spec.end + " " + spec.zone
          : " · Quiet hours off"}
      </p>
      <h3>
        {a.channel} · {a.status}
        {a.reason && " · " + a.reason}
      </h3>
      <p>
        Machine time · Received {stamp(a.received)} · Decided {stamp(a.decided)}
      </p>
      {a.attempts.map((x, i) => (
        <p key={i}>
          {stamp(x.at)} · {x.status} {x.reason}
        </p>
      ))}
      <div className="line">
        <button onClick={() => ack("read")}>Mark read</button>
        <button onClick={() => ack("dismissed")}>Dismiss</button>
        <span role="status">{a.action}</span>
        {a.acknowledged && <small>{stamp(a.acknowledged)}</small>}
      </div>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

function Controls({ initial }: { initial: Preferences }) {
  const [pref, set] = useState(initial);
  const [resume, allowResume] = useState(false);
  const [note, tell] = useState("");
  const [error, fail] = useState("");
  const p = pref.spec;
  const update = (change: Partial<S["Policy"]>) => {
    set({ ...pref, spec: { ...p, ...change } });
    tell("");
  };
  async function send(action: string) {
    try {
      if (action === "test") {
        const r = await request<{ message: string }>(
          "alert-preferences/test",
          "POST",
          {},
        );
        tell("Captured locally · " + r.message);
      } else {
        const next =
          action === "save"
            ? await request<Preferences>(
                "alert-preferences",
                "PUT",
                p,
                pref.rev,
                crypto.randomUUID(),
              )
            : action === "stop"
              ? await request<Preferences>("alert-preferences/stop", "POST", {})
              : await request<Preferences>("alert-preferences");
        allowResume(next.spec.stopped);
        set(next);
        tell(
          next.spec.stopped
            ? "Interruptions stopped"
            : "Policy " + next.rev + " active",
        );
      }
      fail("");
    } catch (e) {
      fail((e as Error).message);
    }
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        send("save");
      }}
    >
      <div className="line">
        <h2>Immediate alerts</h2>
        <button type="button" onClick={() => send("stop")}>
          <BellOff />
          Stop immediately
        </button>
      </div>
      <p>
        Foreground requires an open, visible tab. Capture stays here. Neither
        channel sends mail or device notifications.
      </p>
      <div className="line">
        <label>
          <input
            type="checkbox"
            checked={p.market}
            onChange={(e) => update({ market: e.target.checked })}
          />{" "}
          Five-minute downside
        </label>
        <label>
          <input
            type="checkbox"
            checked={p.filings}
            onChange={(e) => update({ filings: e.target.checked })}
          />{" "}
          Verified filing reversal
        </label>
      </div>
      <div className="line">
        {pref.symbols.map((sym) => (
          <label key={sym}>
            <input
              type="checkbox"
              checked={p.symbols?.includes(sym) ?? false}
              onChange={(e) =>
                update({
                  symbols: e.target.checked
                    ? [...(p.symbols ?? []), sym]
                    : p.symbols?.filter((x) => x !== sym),
                })
              }
            />{" "}
            {sym}
          </label>
        ))}
      </div>
      <div className="fields">
        <label>
          Immediate channel
          <select
            value={p.channel}
            onChange={(e) =>
              update({ channel: e.target.value as S["Channel"] })
            }
          >
            <option value="inbox">History only</option>
            <option value="foreground">Foreground browser</option>
            <option value="capture">Local capture</option>
          </select>
        </label>
        <label>
          Minimum urgency
          <select
            value={p.minimum}
            onChange={(e) =>
              update({ minimum: e.target.value as S["Policy"]["minimum"] })
            }
          >
            <option value="important">Important</option>
            <option value="critical">Critical only</option>
          </select>
        </label>
        {(["drop_bp", "reset_bp", "cooldown", "validity"] as const).map(
          (k, i) => (
            <label key={k}>
              {
                [
                  "Drop (basis points)",
                  "Rearm (basis points)",
                  "Cooldown (minutes)",
                  "Validity (seconds)",
                ][i]
              }
              <input
                required
                type="number"
                value={p[k]}
                min={0}
                onChange={(e) => update({ [k]: Number(e.target.value) })}
              />
            </label>
          ),
        )}
      </div>
      <label>
        <input
          type="checkbox"
          checked={p.quiet}
          onChange={(e) => update({ quiet: e.target.checked })}
        />{" "}
        Quiet hours
      </label>
      <div className="fields">
        <label>
          From
          <input
            type="time"
            value={p.start}
            onChange={(e) => update({ start: e.target.value })}
          />
        </label>
        <label>
          Until
          <input
            type="time"
            value={p.end}
            onChange={(e) => update({ end: e.target.value })}
          />
        </label>
        <label>
          Time zone
          <input
            value={p.zone}
            onChange={(e) => update({ zone: e.target.value })}
          />
        </label>
      </div>
      <p>Saved schedule · {pref.preview}</p>
      {(resume || pref.spec.stopped || initial.spec.stopped) && (
        <label>
          <input
            type="checkbox"
            checked={p.stopped}
            onChange={(e) => {
              allowResume(true);
              update({ stopped: e.target.checked });
            }}
          />{" "}
          Keep interruptions stopped
        </label>
      )}
      <div className="line">
        <button className="primary">Save alerts</button>
        <button type="button" onClick={() => send("test")}>
          Test local capture
        </button>
        <button type="button" onClick={() => send("reload")}>
          Reload policy
        </button>
      </div>
      <p role="status">{note}</p>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Health({ h }: { h: S["StreamHealth"] }) {
  return (
    <>
      <h3>Feed coverage · {h.connected ? "Subscribed" : "Disconnected"}</h3>
      <p>
        Last frame (machine time) {stamp(h.last_frame)} · Retry {stamp(h.retry)}{" "}
        · Filing comparison {h.research}
      </p>
      {Object.entries(h.coverage).map(([sym, v]) => (
        <p key={sym}>
          <b>
            {sym} · {v.status}
          </b>{" "}
          ·{" "}
          {v.reason ??
            (v.status === "healthy"
              ? "Consecutive closes"
              : "Waiting for coverage")}{" "}
          · Last minute {stamp(v.watermark)} · {v.incidents} gaps,{" "}
          {v.recoveries} repaired, {v.duplicates} repeats, {v.dropped} discarded
          from buffer {v.audited && " · Audited through " + stamp(v.audited)}{" "}
          {v.retry && " · Retry " + stamp(v.retry)}
          {v.mismatch && " · Divergence " + JSON.stringify(v.mismatch)}
        </p>
      ))}
      <p>
        {h.lost} lost events · Queue {h.queue}/{h.capacity} · Oldest{" "}
        {h.oldest == null ? "—" : h.oldest.toFixed(1) + "s"} · Peak
        receipt-to-write (includes clock skew) {h.skew?.toFixed(1)} ms
      </p>
      <p>
        {h.receipts}/{h.receipt_limit} receipts ·{" "}
        {(h.retained / 1048576).toFixed(2)}/{h.limit / 1048576} MiB · Retained
        until archive · History requests {h.quota.minute}/30 this minute,{" "}
        {h.quota.today}/300 today
      </p>
      <p>
        {h.accepted}/{h.total} accepted · Receipt to recorded acceptance p95{" "}
        {h.p95 == null ? "unavailable" : h.p95.toFixed(1) + " ms"} · Device
        delivery unknown
      </p>
    </>
  );
}

export function Stream({ page }: { page: string }) {
  const { open } = useApp();
  const alertId = page === "Alerts" ? locator("alert") : null;
  const selected = useRemote<Item>(alertId ? "alerts/" + alertId : "");
  const [health, setHealth] = useState<S["StreamHealth"]>();
  const [prefs, setPrefs] = useState<Preferences>();
  const [list, setList] = useState<S["Page"]>();
  const [filter, select] = useState("All");
  const [banners, show] = useState<Item[]>([]);
  const [offline, warn] = useState(false);
  const history = useRef<S["Page"] | null>(null);
  const [version, bump] = useState(0);
  const refresh = () => bump((v) => v + 1);
  useEffect(() => {
    let alive = true,
      timer: number,
      prev: S["Pulse"] | undefined,
      epoch = 0,
      last = 0;
    const reset = () => {
      epoch++;
      prev = undefined;
      show([]);
    };
    document.addEventListener("visibilitychange", reset);
    async function poll() {
      const started = performance.now(),
        turn = epoch;
      try {
        if (document.hidden) return;
        const pulse = await request<S["Pulse"]>(
          "alerts/stream" +
            (prev?.run ? "?cursor=" + prev.cursor + "&run=" + prev.run : ""),
        );
        if (!alive || turn !== epoch) return;
        if (!pulse.run) {
          setHealth(undefined);
          reset();
          return;
        }
        const changed =
          pulse.reset ||
          pulse.boundary !== prev?.boundary ||
          pulse.revision !== prev?.revision ||
          Date.now() - last > 5000;
        if (prev && !pulse.reset && !document.hidden) {
          for (const id of pulse.ids) {
            const detail = await request<Item>("alerts/" + id);
            if (
              !alive ||
              !prev ||
              document.hidden ||
              performance.now() - started > 4000
            )
              break;
            if (detail.expired || detail.later || detail.action) continue;
            const claim = await request<{ accepted: boolean }>(
              "alerts/" + id + "/receive?run=" + pulse.run,
              "POST",
              {},
            );
            if (
              claim.accepted &&
              alive &&
              prev &&
              !document.hidden &&
              performance.now() - started < 5000
            )
              show((current) => [detail, ...current]);
            if (!claim.accepted && prev) pulse.cursor = prev.cursor;
          }
        }
        if (changed || pulse.ids.length) {
          const [items, h, p] = await Promise.all([
            request<S["Page"]>("alerts"),
            request<S["StreamHealth"]>("stream/health"),
            request<Preferences>("alert-preferences"),
          ]);
          if (!alive || turn !== epoch) return;
          setHealth(h);
          const older = history.current;
          if (
            !pulse.reset &&
            older &&
            items.cursor &&
            older.items.length > items.items.length
          ) {
            items.items.push(
              ...older.items.filter((x) => x.position < items.cursor),
            );
            items.cursor = older.cursor;
          }
          history.current = items;
          setList(items);
          setPrefs(p);
          last = Date.now();
          show((current) =>
            pulse.reset || p.spec.stopped
              ? []
              : items.items.filter(
                  (i) =>
                    current.some((b) => b.position === i.position) &&
                    !i.expired &&
                    !i.later &&
                    i.policy === p.rev &&
                    !i.action,
                ),
          );
        }
        if (turn === epoch && !document.hidden) prev = pulse;
        warn(false);
      } catch {
        if (alive) {
          warn(true);
          reset();
        }
      } finally {
        if (alive) timer = window.setTimeout(poll, prev?.run ? 400 : 2500);
      }
    }
    poll();
    return () => {
      alive = false;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", reset);
    };
  }, [version]);
  const inspect = (a: Item) => {
    show((current) => current.filter((b) => b.position !== a.position));
    open({
      title: "Alert record",
      content: <Details initial={a} refresh={refresh} />,
    });
  };
  if (alertId)
    return selected.data ? (
      <section className="card pad">
        <Details key={alertId} initial={selected.data} refresh={refresh} />
      </section>
    ) : (
      <Loading error={selected.error} />
    );
  if (!health || !prefs || !list)
    return page === "Alerts" ? (
      <p>
        {offline
          ? "Alert history unavailable"
          : "No active local feed. Use the scripted stream workspace."}
      </p>
    ) : null;
  const items = list.items.filter(
    (a) =>
      filter === "All" ||
      (filter === "Suppressed" ? a.status === "suppressed" : a.expired),
  );
  return (
    <>
      {banners.length > 0 && (
        <div className="signal-toast line" role="status">
          <b>
            {banners.length === 1
              ? "Simulated alert"
              : banners.length + " simulated alerts"}
          </b>
          {banners.map((banner) => (
            <button key={banner.id} onClick={() => inspect(banner)}>
              {title(banner)}
            </button>
          ))}
          <button onClick={() => show([])}>Hide</button>
        </div>
      )}
      {page === "Today" && (
        <a className="notice" href="/#alerts">
          {list.items[0] ? title(list.items[0]) : "Simulated feed"} ·{" "}
          {offline
            ? "Offline"
            : health.connected
              ? "View alerts"
              : "Disconnected"}
        </a>
      )}
      {["Alerts", "Settings"].includes(page) && (
        <div className="signal card pad">
          <div className="line">
            <span className="label">
              <Radio />
              Simulated · {health.mode}
            </span>
            <span>Alpaca fixture · IEX only · {stamp(health.clock)}</span>
            <small>
              One venue only. Other exchanges may differ. Coverage reflects the
              last simulated check. No live monitoring.
            </small>
          </div>
          {!!health.queue && (
            <p role="status">
              {health.queue} pending · Coverage and alerts may be behind.
            </p>
          )}
          {offline && (
            <p role="alert">
              Offline · Alerts paused. Showing last known history.
            </p>
          )}
          {page === "Settings" ? (
            <Controls initial={prefs} />
          ) : (
            <>
              <a href="/#settings">Delivery and quiet hours</a>
              <div className="row">
                <h2>Alert history</h2>
                <select
                  aria-label="Filter alerts"
                  value={filter}
                  onChange={(e) => select(e.target.value)}
                >
                  {["All", "Suppressed", "Expired"].map((f) => (
                    <option key={f}>{f}</option>
                  ))}
                </select>
              </div>
              {!items.length && (
                <p>
                  No matching alerts. Check coverage below.{" "}
                  <button onClick={() => select("All")}>Reset filter</button>
                </p>
              )}
              {items.map((a) => (
                <div className="signal-row" key={a.id}>
                  <button className="link" onClick={() => inspect(a)}>
                    {title(a)}
                  </button>
                  <span>
                    {a.proof.end
                      ? "Close " + stamp(a.proof.end)
                      : stamp(a.observed)}{" "}
                    · {a.status} {a.reason} {a.expired && " · Expired"}{" "}
                    {a.later && " · Superseded"} {a.action} ·{" "}
                    <a href={href("Alerts", "alert", a.position)}>Open event</a>
                  </span>
                </div>
              ))}
              {!!list.cursor && (
                <button
                  onClick={async () => {
                    try {
                      const older = await request<S["Page"]>(
                        "alerts?before=" + list.cursor,
                      );
                      const latest = history.current;
                      if (!latest || latest.cursor !== list.cursor) return;
                      history.current = {
                        items: [
                          ...latest.items,
                          ...older.items.filter(
                            (i) => !latest.items.some((a) => a.id === i.id),
                          ),
                        ],
                        cursor: older.cursor,
                      };
                      setList(history.current);
                    } catch {
                      warn(true);
                    }
                  }}
                >
                  Older alerts
                </button>
              )}
            </>
          )}
          {page === "Settings" ? (
            <Health h={health} />
          ) : (
            <p>
              {health.research === "pending" ? "Filing facts pending · " : ""}
              {!health.connected
                ? "Disconnected"
                : Object.entries(health.coverage)
                    .filter(([, v]) => v.status !== "healthy")
                    .map(([k, v]) => k + " blocked · " + (v.reason ?? v.status))
                    .join(" · ")}
            </p>
          )}
        </div>
      )}
    </>
  );
}
