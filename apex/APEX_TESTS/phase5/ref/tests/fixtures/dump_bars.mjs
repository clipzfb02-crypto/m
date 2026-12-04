#!/usr/bin/env node
// dump_bars.mjs FILE TF BARS SKIP: print, as JSON, the chart rows that run_pinets.mjs would feed to the script for
// `--data FILE --tf TF [--bars BARS] [--skip SKIP]` (pass "" to omit an option). It calls the harness's own
// loadCandles() and buildSeries() and applies main()'s option handling, so tests/test_refcommon.py can check that
// refcommon.load() selects identical bars. Non-finite numbers are encoded as the strings "NaN", "Infinity", "-Infinity".
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const harness = path.resolve(here, '../../../../../validation/pine/run_pinets.mjs');
const { loadCandles, buildSeries, normTf } = await import(pathToFileURL(harness).href);

const [file, tf, barsS = '', skipS = ''] = process.argv.slice(2);
const a = {};
if (barsS !== '') a.bars = barsS;
if (skipS !== '') a.skip = skipS;
const chartTf = normTf(tf);
const chart = loadCandles(file, chartTf, { csvTz: 'UTC' });
const bars = a.bars ? Number(a.bars) : undefined;          // run_pinets.mjs main()
const skip = a.skip ? Number(a.skip) : 0;
const built = buildSeries({ chart, chartTf, bars, skip });
const rows = built.series[chartTf];
const enc = (v) => (Number.isNaN(v) ? 'NaN' : v === Infinity ? 'Infinity' : v === -Infinity ? '-Infinity' : v);
process.stdout.write(JSON.stringify({ n_file: chart.length, rows: rows.map((r) => [r.openTime, enc(r.open), enc(r.high), enc(r.low), enc(r.close), enc(r.volume)]) }));
