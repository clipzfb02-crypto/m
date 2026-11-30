// p5_test.mjs: P5 signal/alert discipline checks (PREREG P5 + Addendum B2) on NQ 1h in PineTS 0.13.1.
//   nice -n 10 node p5_test.mjs
// Static checks, the Python parity (e14ref.py p5) and the prefix test with --alerts (repaint_test.mjs) run separately.
import { spec, run, liveCheck, writeJson, pinetsVersion } from './e14lib.mjs';

const SCRIPT = 'P5_signal_alerts.pine';
const out = { pinets: pinetsVersion(), modes: {}, live: [] };
let allPass = true;
const isAlert = (a) => a.type === 'alert';

for (const mode of ['BALANCED', 'FAST']) {
  const sp = spec(SCRIPT, { inputs: { Mode: mode } });
  const r = await run(sp);
  const P = r.plots, N = r.n;
  const chg = P['P5 changed'], state = P['P5 state'];
  const trBars = []; for (let i = 0; i < N; i++) if (chg[i] === 1) trBars.push(i);
  const nonNeutral = trBars.filter(i => state[i] !== 0).length;
  const al = r.alerts.filter(isAlert), ac = r.alerts.filter(a => a.type === 'alertcondition');
  const perBar = new Map(); for (const a of al) perBar.set(a.bar_index, (perBar.get(a.bar_index) || 0) + 1);
  const alertBars = [...perBar.keys()].sort((a, b) => a - b);
  const sameBars = alertBars.length === trBars.length && alertBars.every((b, k) => b === trBars[k]);
  const acOk = ac.every(a => chg[a.bar_index] === 1) && ac.length === trBars.length;
  const labels = r.drawings.labels;
  const lmax = 20, wantAlive = Math.min(lmax, nonNeutral);
  // the alive labels must be the newest non-neutral transitions, in order
  const newest = trBars.filter(i => state[i] !== 0).slice(-lmax);
  const labelIdx = labels.map(l => l.x).sort((a, b) => a - b);
  const labelsNewest = labelIdx.length === newest.length && labelIdx.every((x, k) => x === newest[k]);
  const labelTextOk = labels.every(l => { const st = state[l.x]; return l.text === ({ 2: 'STRONG BUY', 1: 'BUY', '-1': 'SELL', '-2': 'STRONG SELL' })[st]; });
  // persistence: every transition is preceded by K equal raw states, and the published state never flips within K bars of a raw flip
  const K = mode === 'FAST' ? 1 : 3;
  const persistOk = trBars.every(i => { for (let j = 0; j < K; j++) if (P['P5 raw'][i - j] !== state[i]) return false; return true; });
  const rawFlips = P['P5 raw'].reduce((s, v, i) => s + (i > 0 && v !== P['P5 raw'][i - 1] ? 1 : 0), 0);
  const checks = {
    alert_events_equal_transitions: al.length === trBars.length,
    at_most_one_alert_per_bar: [...perBar.values()].every(v => v === 1),
    alerts_on_transition_bars: sameBars,
    alertconditions_on_transition_bars: acOk,
    labels_alive_eq_min_lmax_nonneutral: labels.length === wantAlive,
    labels_are_newest_in_order: labelsNewest,
    label_text_matches_state: labelTextOk,
    every_transition_held_K_bars: persistOk,
  };
  const pass = Object.values(checks).every(Boolean);
  if (!pass) allPass = false;
  out.modes[mode] = { bars: N, ms: r.ms, warnings: r.warnings, transitions: trBars.length, non_neutral_transitions: nonNeutral, raw_flips: rawFlips,
    transitions_per_1000_bars: 1000 * trBars.length / N, raw_flips_per_1000_bars: 1000 * rawFlips / N, alert_events: al.length,
    alertcondition_events: ac.length, labels_alive: labels.length, labels_alive_expected: wantAlive, checks, pass, sample_alerts: al.slice(0, 3).map(a => a.message) };
  console.log(`[${mode}] ${pass ? 'PASS' : 'FAIL'} | transitions ${trBars.length} (raw flips ${rawFlips}) | alert() events ${al.length} | alertcondition events ${ac.length} | labels alive ${labels.length}/${wantAlive}`);
  for (const [k, v] of Object.entries(checks)) if (!v) console.log('   FAIL: ' + k);

  // Live windows (Addendum B2): end 2 bars after a transition, so the transition bar is replayed tick by tick.
  const picks = [trBars.filter(i => i < N - 40).at(-1), trBars.filter(i => i < N - 400).at(-1)];
  const windows = picks.map(i => ({ name: `${mode}: ends 2 bars after the transition at bar ${i}`, end: i + 3, trBar: i }));
  if (mode === 'BALANCED') windows.push({ name: 'BALANCED: last 6 bars', end: N });
  for (const w of windows) {
    const spw = { ...sp, chart: sp.chart.slice(0, w.end) };
    const lr = await liveCheck(spw, { K: 6, nTicks: 4, window: 100000, carry: ['P5 state', 'P5 run', 'P5 transitions', 'P5 labels alive'],
      provisional: ['P5 score', 'P5 raw', 'P5 changed'], alertFilter: isAlert });
    const alertsAtClose = lr.bars.reduce((s, b) => s + b.alerts_close, 0);
    const trInWindow = lr.bars.filter(b => chg[b.bar] === 1).length;
    const ok = lr.pass && alertsAtClose === trInWindow;
    if (!ok) allPass = false;
    out.live.push({ ...w, ...lr, transitions_in_window: trInWindow, alerts_at_close: alertsAtClose, pass: ok });
    console.log(`[live ${w.name}] ${ok ? 'PASS' : 'FAIL'} | transitions replayed ${trInWindow} | alerts at close ${alertsAtClose} | on unconfirmed ticks ${lr.alerts_on_unconfirmed_ticks} | duplicate bars ${lr.bars_with_duplicate_alerts} | confirmed mismatches ${lr.confirmed_mismatches} | state churn ${lr.confirmed_churn} | provisional churn ${lr.provisional_churn}`);
  }
}
// Negative control (proves the live check can fail): the same script with the confirmed-bar gate removed, FAST mode,
// replayed over the first FAST live window. Alerts on unconfirmed ticks and/or state churn are EXPECTED here.
{
  const sp = spec(SCRIPT, { inputs: { Mode: 'FAST' } });
  const gated = 'if barstate.isconfirmed\n    run   :=';
  if (!sp.src.includes(gated)) throw new Error('control: gate text not found');
  const spc = { ...sp, src: sp.src.replace(gated, 'if true\n    run   :='), chart: sp.chart.slice(0, out.live.find(l => l.name.startsWith('FAST')).end) };
  const lr = await liveCheck(spc, { K: 6, nTicks: 4, window: 100000, carry: ['P5 state', 'P5 run', 'P5 transitions', 'P5 labels alive'],
    provisional: ['P5 score', 'P5 raw', 'P5 changed'], alertFilter: isAlert });
  const detected = !lr.pass;
  out.control_ungated = { expect: 'FAIL', detected, alerts_on_unconfirmed_ticks: lr.alerts_on_unconfirmed_ticks, bars_with_duplicate_alerts: lr.bars_with_duplicate_alerts,
    confirmed_churn: lr.confirmed_churn, confirmed_mismatches: lr.confirmed_mismatches };
  if (!detected) allPass = false;
  console.log(`[control: gate removed, FAST] ${detected ? 'DETECTED (good)' : 'NOT DETECTED (the live check is blind)'} | alerts on unconfirmed ticks ${lr.alerts_on_unconfirmed_ticks} | duplicate bars ${lr.bars_with_duplicate_alerts} | churn ${lr.confirmed_churn}`);
  // alertcondition() has no frequency argument (the user picks it in the alert dialog) and PineTS does not gate it on
  // isconfirmed, so for alertcondition events the script's own gate is the only protection. Same window, both scripts.
  const isAc = (a) => a.type === 'alertcondition';
  const spg = { ...sp, chart: spc.chart };
  const opts = { K: 6, nTicks: 4, window: 100000, carry: ['P5 state'], provisional: ['P5 changed'], alertFilter: isAc };
  const g = await liveCheck(spg, opts), u = await liveCheck(spc, opts);
  out.alertcondition_live = {
    gated: { pass: g.pass, on_unconfirmed_ticks: g.alerts_on_unconfirmed_ticks, duplicate_bars: g.bars_with_duplicate_alerts, at_close: g.bars.reduce((x, b) => x + b.alerts_close, 0) },
    ungated_control: { detected: !u.pass, on_unconfirmed_ticks: u.alerts_on_unconfirmed_ticks, duplicate_bars: u.bars_with_duplicate_alerts } };
  if (!g.pass || u.pass) allPass = false;
  console.log(`[alertcondition, FAST window] gated: ${g.pass ? 'PASS' : 'FAIL'} (unconfirmed ${g.alerts_on_unconfirmed_ticks}, duplicate bars ${g.bars_with_duplicate_alerts}) | ungated control: ${!u.pass ? 'DETECTED (good)' : 'NOT DETECTED'} (unconfirmed ${u.alerts_on_unconfirmed_ticks}, duplicate bars ${u.bars_with_duplicate_alerts})`);
}
out.pass = allPass;
writeJson('p5_test.json', out);
console.log(`P5 VERDICT: ${allPass ? 'PASS' : 'FAIL'}`);
