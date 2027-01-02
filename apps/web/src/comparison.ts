import { useState, useEffect, useRef, useCallback } from "react";
import { request, useApp, type S } from "./shared";
import { workspace } from "./routes";
type Explanation = S["Explanation"];
type Options = S["Options"];
const defaults: Options = {
  choice: "resize",
  chips_bp: 1200,
  shock_bp: -3000,
  rate_bp: 200,
};
const initial = {
  choice: defaults.choice,
  chips_bp: "12",
  shock_bp: "-30",
  rate_bp: "200",
};
type Input = typeof initial;
const drafts = new Map<string, { form: Input; applied: Options }>();
export function forget() {
  drafts.clear();
}
export function parseBP(value: string, rate = false) {
  if (!/^-?\d{1,5}(?:\.\d{1,2})?$/.test(value) || (rate && value.includes(".")))
    return NaN;
  const [whole, fraction = ""] = value.replace("-", "").split(".");
  return (
    (value.startsWith("-") ? -1 : 1) *
    Number(whole + (rate ? "" : fraction.padEnd(2, "0")))
  );
}
function options(form: Input): Options {
  const chips_bp = parseBP(form.chips_bp),
    shock_bp = parseBP(form.shock_bp),
    rate_bp = parseBP(form.rate_bp, true);
  if (!(
    chips_bp >= 0 &&
    chips_bp <= 2000 &&
    Math.abs(shock_bp) <= 10000 &&
    Math.abs(rate_bp) <= 1000
  ))
    throw Error(
      "Enter 0–20% direct and −100 to 100% sector with up to two decimal places, and a whole rate shift from −1000 to 1000 bp.",
    );
  return { chips_bp, shock_bp, rate_bp, choice: form.choice };
}
export function authority(d: Explanation, defaultRead = true) {
  return JSON.stringify([
    d.id,
    d.analyzed,
    d.current,
    d.allowed,
    d.card.id,
    d.card.status,
    d.card.version,
    d.card.expires,
    d.dependencies.signal,
    d.dependencies.holding,
    d.dependencies.dataset,
    d.dependencies.note,
    !!d.context,
    d.next,
    defaultRead ? d.token : null,
  ]);
}
export function useComparison(record: Explanation) {
  // Review remounts when the default server authority changes, not on every identical poll.
  const [source] = useState(record);
  const { offline, reload } = useApp();
  const key = [
    workspace(),
    source.id,
    source.analyzed,
    source.card.id,
    source.card.version,
  ].join("/");
  const saved = drafts.get(key);
  const [form, change] = useState(saved?.form ?? initial),
    [applied, apply] = useState(defaults);
  const [d, set] = useState(source),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const [reason, explain] = useState(""),
    [stale, block] = useState(false),
    [ready, preview] = useState(false);
  const [unknown, uncertain] = useState(false);
  const lock = useRef(false),
    seq = useRef(0),
    checking = useRef(0);
  const path = "recommendations/" + source.id;
  // Keep the last completed calculation through rapid navigation, even while its
  // replacement is still being verified. Never persist a response token.
  const [restoring] = useState(saved?.applied);
  const completed = useRef(restoring ?? defaults);
  const revoke = useCallback(
    (fresh?: Explanation) => {
      seq.current++;
      preview(false);
      block(true);
      wait(false);
      explain("");
      if (fresh) {
        set(fresh);
        apply(defaults);
        drafts.delete(key);
      }
    },
    [key],
  );
  const check = useCallback(async () => {
    const turn = ++checking.current;
    if (document.hidden || !navigator.onLine) {
      revoke();
      return;
    }
    try {
      const fresh = await request<Explanation>(path);
      if (turn !== checking.current) return;
      if (authority(fresh) !== authority(source)) {
        revoke(fresh);
        return;
      }
      block(false);
    } catch {
      if (turn === checking.current) revoke();
    }
  }, [path, revoke, source]);
  useEffect(() => {
    const timer = setInterval(() => {
      if (!document.hidden) void check();
    }, 10000);
    const suspend = () => {
      checking.current++;
      revoke();
    };
    const resume = () => {
      preview(false);
      block(true);
      void check();
    };
    window.addEventListener("focus", resume);
    window.addEventListener("offline", suspend);
    window.addEventListener("pagehide", suspend);
    window.addEventListener("pageshow", resume);
    document.addEventListener("visibilitychange", resume);
    const cancel = () => {
      checking.current++;
      seq.current++;
    };
    return () => {
      clearInterval(timer);
      cancel();
      window.removeEventListener("focus", resume);
      window.removeEventListener("offline", suspend);
      window.removeEventListener("pagehide", suspend);
      window.removeEventListener("pageshow", resume);
      document.removeEventListener("visibilitychange", resume);
    };
  }, [check, revoke]);
  const disconnected = useRef(false);
  useEffect(() => {
    if (offline) revoke();
    else if (disconnected.current) void check();
    disconnected.current = offline;
  }, [offline, revoke, check]);
  const compare = useCallback(
    async (value: Options, explicit: boolean) => {
      const turn = ++seq.current;
      preview(false);
      wait(true);
      fail("");
      try {
        const fresh = await request<Explanation>(
          path + "/compare",
          "POST",
          value,
        );
        if (turn !== seq.current) return;
        if (authority(fresh, false) !== authority(source, false)) {
          revoke(fresh);
          return;
        }
        set(fresh);
        completed.current = value;
        apply(value);
        preview(explicit && !!fresh.token && !fresh.error);
        if (fresh.error) fail(fresh.error);
      } catch (e) {
        if (turn === seq.current) fail((e as Error).message);
      } finally {
        if (turn === seq.current) wait(false);
      }
    },
    [path, source, revoke],
  );
  useEffect(() => {
    if (restoring && JSON.stringify(restoring) !== JSON.stringify(defaults))
      void compare(restoring, false);
  }, [restoring, compare]);
  useEffect(() => {
    if (!stale && !unknown) {
      if (drafts.size > 24) drafts.clear();
      drafts.set(key, { form, applied: completed.current });
    }
  }, [form, applied, key, stale, unknown]);
  function edit(next: Input) {
    seq.current++;
    wait(false);
    change(next);
    preview(false);
    fail("");
  }
  async function send(confirm: boolean) {
    if (lock.current || busy || offline || stale || unknown || document.hidden)
      return;
    if (!confirm) {
      try {
        await compare(options(form), true);
      } catch (e) {
        preview(false);
        fail((e as Error).message);
      }
      return;
    }
    if (
      !ready ||
      !d.token ||
      !d.allowed ||
      busy ||
      error ||
      d.error ||
      !d.current
    )
      return;
    lock.current = true;
    wait(true);
    preview(false);
    const turn = ++seq.current;
    try {
      await request(
        path + "/review",
        "POST",
        { options: applied, reason, token: d.token },
        d.card.version,
        crypto.randomUUID(),
      );
      if (turn !== seq.current) return;
      drafts.delete(key);
      await reconcile();
    } catch {
      if (turn === seq.current) {
        uncertain(true);
        fail(
          "We couldn’t verify the response. Check the journal before continuing.",
        );
      }
    } finally {
      lock.current = false;
      wait(false);
    }
  }
  async function reconcile() {
    wait(true);
    try {
      const fresh = await request<Explanation>(path);
      if (fresh.card.version === d.card.version && unknown) {
        fail(
          "No new journal entry found. Refresh the decision for a fresh preview.",
        );
        return;
      }
      set(fresh);
      completed.current = defaults;
      apply(defaults);
      explain("");
      change(initial);
      preview(false);
      uncertain(false);
      fail("");
      block(false);
      await reload();
      requestAnimationFrame(() => document.getElementById("receipt")?.focus());
    } catch {
      uncertain(true);
      fail("Receipt unavailable. Check the journal before continuing.");
    } finally {
      wait(false);
    }
  }
  let changed = true;
  try {
    changed =
      JSON.stringify({ ...defaults, ...options(form) }) !==
      JSON.stringify({ ...defaults, ...applied });
  } catch {
    changed = true;
  }
  return {
    d,
    form,
    edit,
    applied,
    ready,
    reason,
    explain,
    stale,
    error,
    busy,
    send,
    unknown,
    reconcile,
    changed,
    preview,
  };
}
