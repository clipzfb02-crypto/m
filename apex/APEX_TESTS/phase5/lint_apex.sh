#!/usr/bin/env bash
# lint_apex.sh: the six APEX lints of ARCH §7.3 (apex/APEX_ARCHITECTURE.md), L-BIX (ARCH §20.2 R-67) and L-MED (R-121) as
# awk rules.
#
#   lint_apex.sh [--step K] [--block LIST] [--report LIST] [--off LIST] [--max-show N] FILE.pine
#
#   LIST is comma-separated lint ids (L-PCT,L-WORDS,L-LBI,L-TIME,L-REQ,L-TAG,L-BIX,L-MED) or "all".
#   Mode per lint: BLOCK (findings fail the run), REPORT (findings printed, never fail), OFF (not run).
#   Without --step every lint is BLOCK (the S20 state). --step K applies the Phase 5 switch-on schedule
#   (BUILD_PLAN step cards), and --block/--report/--off then override it:
#     L-PCT, L-LBI, L-TIME  blocking from S3 (S3 card)
#     L-REQ                 blocking from S4 (S4 card; also counts calls <= 8 and tuple elements <= 60: AC-8; ARCH §20.2 R-97, R-152, R7 as 3)
#     L-WORDS               blocking from S16 (BUILD_PLAN S16, R-106; S15 removed)
#     L-TAG                 blocking from S17 (S17 card)
#     L-BIX                 blocking from S9 (S9 FOLLOW-UP item 2; its firstBarTime rule from S17)
#     L-MED                 blocking from S20 (ARCH §20.2 R-121)
#   Exit: 0 = no BLOCK lint has findings, 1 = a BLOCK lint has findings, 2 = usage error.
#
# The rules (ARCH §7.3; source is lexed per line: comments removed, string literals isolated):
#   L-PCT   "%" in a string literal, or format.percent, outside the statements named in APEX_PCT_OWNERS
#           (default "f_fmtProb f_fmtR f_fmtPot": the K4, R and PoT (ARCH §20.2 R-168) formatters), and outside the one
#           whitelisted cone-band constant named in APEX_BAND_CONST (default "BAND_TXT", e.g.
#           const string BAND_TXT = "80% range"; ARCH §7.3 item 1, RT_pine P-12). The band exemption holds only
#           for a "const string" declaration, and only in §01 once the file has section markers.
#   L-WORDS L5 words (smart money, institutional, manipulat*, stop hunt, inducement, absorption, accumulation)
#           in any string literal; "accuracy", "win rate", "edge" outside APEX_VERDICT_OWNERS (default
#           "f_verdict"); "high probability" and "strong" anywhere. "not an edge", "no edge", "no measured edge"
#           and "zero-edge" are allowed phrases (the marker texts must say them, ARCH §12.7).
#   L-LBI   calc_bars_count anywhere in code (ARCH §16.1: never set), except R-112's one exception: exactly the named
#           argument "calc_bars_count = 100000" (this literal) on the single request.security_lower_tf call in §08
#           (any second such call, another literal, or any other place still FAILS); last_bar_index / last_bar_time inside
#           §13 (the engine), in any var/varip declaration, or assigned (:=, +=, ...) to a var variable.
#           While the file has no "// §NN" section markers, every occurrence is reported, because nothing
#           shows it is outside the engine.
#   L-TIME  timenow, barstate.isrealtime, barstate.isnew, barstate.ishistory and varip only in §14 (Live) or in
#           the statements named in APEX_TIME_OWNERS (default "f_delayedLive delayedLive": the delayed-feed display
#           helper). barstate.ishistory was added at the S3 review (ARCH §7.3 item 4, §15 rule 9; E13 R10.3).
#   L-REQ   every request.* call at global scope in §08; no request.* call with lookahead_off; request.security
#           always with lookahead_on and every element of the requested expression [n]-shifted (a user-function
#           expression is listed for review, as validate.cjs APX3 does); <= 8 unique calls and <= 60 tuple
#           elements (R-152: 47 as built; the plan budget AC-8 is 60, TradingView allows 127, R-29), the R7 call counted as 3 (its
#           R7Bar object carries high, low and time; S6 residual, S20). R7 exception (ARCH §7.3 item 5): request.security_lower_tf is unshifted by design; instead its
#           timeframe argument must not be wrapped in f_tfSafe(), and the variables it assigns must be read only
#           inside §13 (the confirmed-bar engine; with no section markers yet, each read is reported).
#   L-TAG   every plot/plotshape/plotchar title, label.new, alert() message and table.cell tooltip carries a tag
#           token "[L<n>", "[K<n>" or "[R]" in a string literal of the call, or calls f_tag().
#   L-BIX   in §13 (the engine; with no section markers, the whole file), bar_index on a line with "%", or bar_index
#           compared (<, <=, >, >=, ==, !=) with a literal or a const (an operand built only from bar_index,
#           literals and consts, e.g. "bar_index + 1 > 13" or "WV_FROM <= bar_index"): a bar count from the chart's
#           first bar differs between start points (ARCH §20.2 R-67; STEP_LOG S9 FOLLOW-UP item 2). Differences
#           with another variable ("bar_index - confBar >= 50", "bar_index > t.bar0") are allowed. From S17 (and
#           without --step) it also flags any read of firstBarTime in §13 or in a plot() call: it is display-only
#           (R-69). The const names are the "const" declarations of the file.
#   L-MED   ARCH §20.2 R-121 (array.median is never given an na): in "method stepOcc(SlotTab this, ...)" every
#           ".ring.set(" sits under an "if" whose condition has both "not na(oldSlot)" and "this.n > 0", and every
#           "this.sum :=" other than the reset to 0 sits under "if not na(x)"; no other function or method whose
#           header names SlotTab writes ".ring.set(". A file with a SlotTab type but no stepOcc is a finding; a file
#           without SlotTab has nothing to check.
# Section markers: a comment line "// ... §NN Title" (only non-alphanumerics between "//" and "§") starts
# section NN of the ARCH §5 layout.
# Suppression: "// apex-ignore: L-XXX <reason of at least 10 characters>" on any physical line of the
# statement. A suppression without a reason does not suppress, and is reported.
# Limits: regex heuristics on lexed source; no type or scope resolution; a ternary continued over lines
# without an open bracket is not joined. L-BIX does not resolve a non-const variable that holds a constant, nor a
# comparison split over physical lines. Review evidence, not proof.

set -u
usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

STEP=""; BLOCK=""; REPORT=""; OFF=""; MAXSHOW=25; FILE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --step) STEP="${2#S}"; shift 2 ;;
    --block) BLOCK="$2"; shift 2 ;;
    --report) REPORT="$2"; shift 2 ;;
    --off) OFF="$2"; shift 2 ;;
    --max-show) MAXSHOW="$2"; shift 2 ;;
    -h|--help) usage ;;
    -*) echo "unknown option $1" >&2; usage ;;
    *) FILE="$1"; shift ;;
  esac
done
[ -n "$FILE" ] && [ -f "$FILE" ] || { echo "lint_apex.sh: FILE.pine required" >&2; usage; }
case "$STEP" in ''|*[!0-9]*) [ -z "$STEP" ] || { echo "--step must be a number (or S<k>)" >&2; exit 2; } ;; esac

LINTS="L-PCT L-WORDS L-LBI L-TIME L-REQ L-TAG L-BIX L-MED"
declare -A MODE
for l in $LINTS; do
  if [ -z "$STEP" ]; then MODE[$l]=BLOCK; continue; fi
  case "$l" in
    L-PCT|L-LBI|L-TIME) on=3 ;;
    L-REQ) on=4 ;;
    L-WORDS) on=16 ;;
    L-TAG) on=17 ;;
    L-BIX) on=9 ;;
    L-MED) on=20 ;;
  esac
  if [ "$STEP" -ge "$on" ]; then MODE[$l]=BLOCK; else MODE[$l]=REPORT; fi
done
apply() { local m="$1" list="$2"; [ -z "$list" ] && return; [ "$list" = all ] && list="${LINTS// /,}"
  IFS=',' read -ra arr <<< "$list"; for l in "${arr[@]}"; do
    [ -n "${MODE[$l]+x}" ] || { echo "unknown lint $l" >&2; exit 2; }; MODE[$l]=$m; done; }
apply BLOCK "$BLOCK"; apply REPORT "$REPORT"; apply OFF "$OFF"

awk -v mPCT="${MODE[L-PCT]}" -v mWORDS="${MODE[L-WORDS]}" -v mLBI="${MODE[L-LBI]}" -v mTIME="${MODE[L-TIME]}" \
    -v mREQ="${MODE[L-REQ]}" -v mTAG="${MODE[L-TAG]}" -v mBIX="${MODE[L-BIX]}" -v mMED="${MODE[L-MED]}" -v maxshow="$MAXSHOW" -v fname="$FILE" -v step="$STEP" \
    -v pctOwners="${APEX_PCT_OWNERS:-f_fmtProb f_fmtR f_fmtPot}" -v verdictOwners="${APEX_VERDICT_OWNERS:-f_verdict}" \
    -v bandConst="${APEX_BAND_CONST:-BAND_TXT}" \
    -v timeOwners="${APEX_TIME_OWNERS:-f_delayedLive delayedLive}" '
function lex(s,    i, n, c, q, buf, code, strs, cmt, rnc, k) {
  n = length(s); q = ""; code = ""; strs = ""; buf = ""; cmt = ""; rnc = ""
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (q != "") {
      if (c == "\\") { buf = buf c substr(s, i + 1, 1); rnc = rnc c substr(s, i + 1, 1); code = code "xx"; i++; continue }
      rnc = rnc c
      if (c == q) { strs = strs (strs == "" ? "" : "\001") buf; buf = ""; code = code q; q = ""; continue }
      buf = buf c; code = code "x"; continue
    }
    if (c == "/" && substr(s, i + 1, 1) == "/") { cmt = substr(s, i + 2); break }
    rnc = rnc c
    if (c == "\"" || c == "\047") { q = c; code = code c; continue }
    code = code c
  }
  if (q != "") strs = strs (strs == "" ? "" : "\001") buf
  LCODE = code; LSTRS = strs; LCMT = cmt; LRNC = rnc
}
function ltrim(s) { sub(/^[ \t]+/, "", s); return s }
function lead(s) { match(s, /^[ \t]*/); return RLENGTH }
function depthdelta(s,   t, o, c) { t = s; o = gsub(/[\(\[]/, "", t); t = s; c = gsub(/[\)\]]/, "", t); return o - c }
# position of the first assignment operator at bracket depth 0 (start of ":=" etc.), 0 if none
function assignpos(s,   i, n, c, d, nx, pv) {
  n = length(s); d = 0
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (c == "(" || c == "[") d++
    else if (c == ")" || c == "]") d--
    else if (c == "=" && d == 0) {
      nx = substr(s, i + 1, 1); pv = (i > 1 ? substr(s, i - 1, 1) : "")
      if (nx == "=" || nx == ">") { i++; continue }
      if (pv == "=" || pv == "<" || pv == ">" || pv == "!") continue
      if (pv == ":" || pv == "+" || pv == "-" || pv == "*" || pv == "/" || pv == "%") return i - 1
      return i
    }
  }
  return 0
}
function isreassign(s,   p) { p = assignpos(s); return p > 0 && substr(s, p, 1) != "=" }
function lhsname(s,   p, t) {
  p = assignpos(s); if (p == 0) return ""
  t = substr(s, 1, p - 1); sub(/[ \t]+$/, "", t)
  if (match(t, /[A-Za-z_][A-Za-z0-9_]*$/)) return substr(t, RSTART, RLENGTH)
  return ""
}
function stmtname(c,   s, t) {
  s = ltrim(c)
  sub(/^(export|method)[ \t]+/, "", s)
  if (s ~ /^(type|enum)[ \t]+/) { sub(/^(type|enum)[ \t]+/, "", s); match(s, /^[A-Za-z_][A-Za-z0-9_]*/); return substr(s, RSTART, RLENGTH) }
  if (s ~ /^(if|for|while|switch)([ \t(]|$)/) return "<block>"
  if (s ~ /^\[/ && assignpos(s) > 0) return "<tuple>"
  if (s ~ /^[A-Za-z_][A-Za-z0-9_.]*[ \t]*\(/ && s ~ /\)[ \t]*=>/) { match(s, /^[A-Za-z_][A-Za-z0-9_.]*/); return substr(s, RSTART, RLENGTH) }
  t = lhsname(s); if (t != "") return t
  if (match(s, /^[A-Za-z_][A-Za-z0-9_.]*/)) return substr(s, RSTART, RLENGTH)
  return "<stmt>"
}
function isfuncdef(c,   s) { s = ltrim(c); sub(/^(export|method)[ \t]+/, "", s); return (s ~ /^[A-Za-z_][A-Za-z0-9_.]*[ \t]*\(/ && s ~ /\)[ \t]*=>/) }
# end index (inclusive) of the call whose "(" is at position p of s
function callend(s, p,   i, n, d, c) {
  n = length(s); d = 0
  for (i = p; i <= n; i++) { c = substr(s, i, 1); if (c == "(" || c == "[") d++; else if (c == ")" || c == "]") { d--; if (d == 0) return i } }
  return n
}
# split the arguments of a call text "name(a, b, c)" at depth-0 commas into ARGS[1..n]; returns n
function splitargs(s,   i, n, c, d, cur, k) {
  i = index(s, "("); n = length(s); d = 0; cur = ""; k = 0
  for (i = i + 1; i < n; i++) {
    c = substr(s, i, 1)
    if (c == "(" || c == "[") d++
    else if (c == ")" || c == "]") d--
    if (c == "," && d == 0) { ARGS[++k] = cur; cur = ""; continue }
    cur = cur c
  }
  ARGS[++k] = cur
  return k
}
function shifted(e) { return (e ~ /\[[ \t]*[1-9][0-9]*[ \t]*\][ \t]*$/) }
function supp(i, lint,   c, r) {
  c = cmt[i]
  if (index(c, "apex-ignore:") == 0 || index(c, lint) == 0) return 0
  r = substr(c, index(c, lint) + length(lint)); sub(/^[ :,\-]+/, "", r); sub(/;.*$/, "", r)
  if (length(r) >= 10) return 1
  BADSUP[lint, i] = 1
  return 0
}
function lsupp(L, lint,   i) { for (i = lstart[L]; i <= lend[L]; i++) if (supp(i, lint)) return 1; return 0 }
function snip(i,   s) { s = ltrim(raw[i]); if (length(s) > 110) s = substr(s, 1, 107) "..."; return s }
function find(lint, i, msg) { NF_[lint]++; FL[lint, NF_[lint]] = "L" i ": " msg "\n        > " snip(i) }
function tok(s, t) { return (s ~ ("(^|[^A-Za-z0-9_.])" t "([^A-Za-z0-9_]|$)")) }
# L-BIX: replace every token match of pat (one boundary character on each side) by rep_, keeping the boundaries
function bixtok(t, pat, rep_,   out) {
  out = ""
  while (match(t, pat)) { out = out substr(t, 1, RSTART) rep_; t = substr(t, RSTART + RLENGTH - 1) }
  return out t
}
# L-BIX: replace every match of pat (one leading boundary character) by that character and rep_
function bixcol(t, pat, rep_,   out) {
  out = ""
  while (match(t, pat)) { out = out substr(t, 1, RSTART) rep_; t = substr(t, RSTART + RLENGTH) }
  return out t
}
# L-BIX: bar_index -> "@B", numeric literals and const names -> "#", then operands built only from them collapse
function bixnorm(c,   t, p, k) {
  t = " " c " "; gsub(/[ \t]+/, " ", t)
  t = bixtok(t, "[^A-Za-z0-9_.]bar_index[^A-Za-z0-9_]", "@B")
  t = bixtok(t, "[^A-Za-z0-9_.@#][0-9]+(\\.[0-9]+)?([eE][-+]?[0-9]+)?[^A-Za-z0-9_.]", "#")
  for (k in CONSTN) if (index(t, k) > 0) t = bixtok(t, "[^A-Za-z0-9_.]" k "[^A-Za-z0-9_]", "#")
  do { p = t
    gsub("# ?[-+*/] ?#", "#", t); gsub("@B ?[-+*/] ?#", "@B", t); gsub("# ?[-+*/] ?@B", "@B", t)
    t = bixcol(t, "[^A-Za-z0-9_.]\\( ?# ?\\)", "#"); t = bixcol(t, "[^A-Za-z0-9_.]\\( ?@B ?\\)", "@B")
  } while (t != p)
  return t
}
function bixcmp(t) {
  return (t ~ "(^|[^-+*/ ]) ?@B ?(<=|>=|==|!=|<|>) ?-? ?#( ?([^-+*/ ]|$))" || t ~ "(^|[^-+*/ ]) ?# ?(<=|>=|==|!=|<|>) ?@B( ?([^-+*/ ]|$))")
}
# L-BIX (from S17): a read of firstBarTime on logical line L (not the left side of its own declaration)
function fbread(L,   lc, ap) {
  lc = ltrim(lcode[L]); ap = assignpos(lc)
  if (ap > 0 && lhsname(lc) == "firstBarTime") return tok(substr(lc, ap + 1), "firstBarTime")
  return tok(lc, "firstBarTime")
}
# L-MED: the code of the nearest line above i, inside the same body, whose indent is below ind and that opens an "if"
function medguard(i, ind,   j) {
  for (j = i - 1; j >= 1; j--) { if (ltrim(code[j]) == "") continue; if (lead(code[j]) == 0) return ""
    if (lead(code[j]) < ind) { if (ltrim(code[j]) ~ /^if[ \t(]/) return ltrim(code[j]); ind = lead(code[j]) } }
  return ""
}
BEGIN {
  n = split(pctOwners, tt, " ");     for (k = 1; k <= n; k++) PCTO[tt[k]] = 1
  n = split(verdictOwners, tt, " "); for (k = 1; k <= n; k++) VERO[tt[k]] = 1
  n = split(timeOwners, tt, " ");    for (k = 1; k <= n; k++) TIMO[tt[k]] = 1
  MODE["L-PCT"] = mPCT; MODE["L-WORDS"] = mWORDS; MODE["L-LBI"] = mLBI; MODE["L-TIME"] = mTIME; MODE["L-REQ"] = mREQ; MODE["L-TAG"] = mTAG
  MODE["L-BIX"] = mBIX; MODE["L-MED"] = mMED
  ORDER = "L-PCT L-WORDS L-LBI L-TIME L-REQ L-TAG L-BIX L-MED"
  fbOn = (step == "" || step + 0 >= 17)
}
{ raw[NR] = $0 }
END {
  nl = NR; hasMarkers = 0; cursec = -1; L = 0; depth = 0
  for (i = 1; i <= nl; i++) {
    lex(raw[i]); code[i] = LCODE; strs[i] = LSTRS; cmt[i] = LCMT; rnc[i] = LRNC
    if (raw[i] ~ /^\/\/[^A-Za-z0-9]*§[0-9][0-9]/) { match(raw[i], /§[0-9][0-9]/); cursec = substr(raw[i], RSTART + RLENGTH - 2, 2) + 0; hasMarkers = 1 }
    sec[i] = cursec
    iscode = (ltrim(code[i]) != "")
    cont = (depth > 0) || (iscode && L > 0 && lead(code[i]) % 4 != 0)
    if (!iscode && depth == 0) { lineL[i] = 0; continue }
    if (!cont) { L++; lstart[L] = i; lcode[L] = code[i]; lraw[L] = rnc[i]; ltop[L] = (lead(raw[i]) == 0) }
    else { lcode[L] = lcode[L] " " ltrim(code[i]); lraw[L] = lraw[L] " " ltrim(rnc[i]) }
    lend[L] = i; lineL[i] = L
    depth += depthdelta(code[i]); if (depth < 0) depth = 0
  }
  nL = L
  # statement names and var-declared variables
  cur = "<header>"; curL = 0
  for (L = 1; L <= nL; L++) {
    if (ltop[L]) { cur = stmtname(lcode[L]); curL = L }
    lstmt[L] = cur; ltopL[L] = curL
    if (lcode[L] ~ /^[ \t]*(var|varip)[ \t]/) { v = lhsname(ltrim(lcode[L])); if (v != "") VARN[v] = 1; lvar[L] = 1 }
    if (lcode[L] ~ /^[ \t]*const[ \t]/) { v = lhsname(ltrim(lcode[L])); if (v != "") CONSTN[v] = 1 }
  }
  for (i = 1; i <= nl; i++) stmtOf[i] = (lineL[i] > 0 ? lstmt[lineL[i]] : "")
  # physical-line lints
  for (i = 1; i <= nl; i++) {
    st = stmtOf[i]; s = strs[i]; c = code[i]
    # ARCH §7.3 item 1: the one whitelisted cone-band constant (a const string, in §01 once markers exist)
    isBand = (st == bandConst && lineL[i] > 0 && lcode[ltopL[lineL[i]]] ~ /^[ \t]*const[ \t]+string[ \t]/ && (!hasMarkers || sec[i] == 1))
    if (MODE["L-PCT"] != "OFF" && !(st in PCTO) && !isBand) {
      if (index(s, "%") > 0 && !supp(i, "L-PCT")) find("L-PCT", i, "\"%\" in a string literal outside f_fmtProb (statement " st ")")
      if (c ~ /format\.percent/ && !supp(i, "L-PCT")) find("L-PCT", i, "format.percent prints \"%\" outside f_fmtProb")
    }
    if (MODE["L-WORDS"] != "OFF" && s != "") {
      w = tolower(s); gsub(/not an edge|no measured edge|no edge|zero-edge|zero edge/, "", w); hit = ""
      if (w ~ /smart money|institutional|manipulat|stop hunt|stop-hunt|inducement|absorption|accumulation/) hit = hit " L5-word"
      if (!(st in VERO) && (w ~ /accuracy|win rate|winrate|win-rate/ || w ~ /(^|[^a-z])edge([^a-z]|$)/)) hit = hit " accuracy/win-rate/edge outside the verdict builder"
      if (w ~ /high probability|high-probability|(^|[^a-z])strong([^a-z]|$)/) hit = hit " high-probability/strong"
      if (hit != "" && !supp(i, "L-WORDS")) find("L-WORDS", i, "banned wording:" hit)
    }
    if (MODE["L-LBI"] != "OFF") {
      if (tok(c, "calc_bars_count") && !supp(i, "L-LBI")) {
        # R-112: the one exception, exactly "calc_bars_count = 100000" on the single request.security_lower_tf call in §08
        t_ = c; ncb_ = gsub(/calc_bars_count/, "", t_)
        if (hasMarkers && sec[i] == 8 && ncb_ == 1 && c ~ /request\.security_lower_tf[ \t]*\(/ && c ~ /calc_bars_count[ \t]*=[ \t]*100000[ \t]*[,)]/ && lbiEx == 0) lbiEx = i
        else find("L-LBI", i, "calc_bars_count is never set or read (ARCH §16.1), except the one R-112 \"calc_bars_count = 100000\" on the single request.security_lower_tf call in §08")
      }
      if (tok(c, "last_bar_index") || tok(c, "last_bar_time")) {
        why = ""; Li = lineL[i]
        if (!hasMarkers) why = "no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)"
        else if (sec[i] == 13) why = "inside §13 (engine)"
        if (Li > 0 && (lvar[Li] || (isreassign(ltrim(lcode[Li])) && (lhsname(ltrim(lcode[Li])) in VARN)))) why = (why == "" ? "" : why "; ") "in a var declaration or a var reassignment"
        if (why != "" && !supp(i, "L-LBI")) find("L-LBI", i, "last_bar_index/last_bar_time: " why)
      }
    }
    if (MODE["L-TIME"] != "OFF" && sec[i] != 14 && !(st in TIMO)) {
      t = ""
      if (tok(c, "timenow")) t = t " timenow"
      if (c ~ /barstate\.isrealtime/) t = t " barstate.isrealtime"
      if (c ~ /barstate\.isnew/) t = t " barstate.isnew"
      if (c ~ /barstate\.ishistory/) t = t " barstate.ishistory"
      if (tok(c, "varip")) t = t " varip"
      if (t != "" && !supp(i, "L-TIME")) find("L-TIME", i, "realtime-only construct outside §14 and the delayed-feed helper:" t)
    }
    if (MODE["L-BIX"] != "OFF" && (!hasMarkers || sec[i] == 13) && lineL[i] > 0) {
      why = ""
      if (tok(c, "bar_index")) {
        if (index(c, "%") > 0) why = "bar_index on a line with %"
        if (bixcmp(bixnorm(c))) why = (why == "" ? "" : why "; ") "bar_index compared with a literal or a const"
      }
      if (fbOn && tok(c, "firstBarTime") && fbread(lineL[i])) why = (why == "" ? "" : why "; ") "firstBarTime read in the engine (display-only, R-69)"
      if (why != "" && !lsupp(lineL[i], "L-BIX")) find("L-BIX", i, why " in " (hasMarkers ? "§13" : "a file without // §NN section markers") " (R-67, R-69: a value counted or taken from the first chart bar differs between start points)")
    }
  }
  # logical-line lints: L-REQ and L-TAG
  nreq = 0; nelem = 0; nuniq = 0
  for (L = 1; L <= nL; L++) {
    c = lcode[L]; r = lraw[L]; i = lstart[L]
    if (MODE["L-REQ"] != "OFF" && c ~ /request\.[a-z_]+[ \t]*\(/) {
      rest = c; off = 0
      while (match(rest, /request\.[a-z_]+[ \t]*\(/)) {
        p = off + RSTART; name = substr(rest, RSTART, RLENGTH); sub(/[ \t]*\($/, "", name)
        q = p + RLENGTH - 1; e = callend(c, q); call = substr(c, p, e - p + 1); rcall = substr(r, p, e - p + 1)
        off = e; rest = substr(c, e + 1)
        nreq++
        key = rcall; gsub(/[ \t]/, "", key)
        if (!(key in UNIQ)) {
          UNIQ[key] = 1; nuniq++
          tl = ltrim(c); el = 1
          if (tl ~ /^\[/ && assignpos(tl) > 0) { lhs = substr(tl, 1, assignpos(tl) - 1); el = gsub(/,/, ",", lhs) + 1 }
          if (name == "request.security_lower_tf") el = 3   # the R7Bar object of R7: high, low, time (S6 residual, S20)
          nelem += el
        }
        if (name == "request.security_lower_tf") R7L[++nr7] = L   # its reads are checked after this loop
        if (lsupp(L, "L-REQ")) continue
        if (!ltop[L] || ltopL[L] != L || lstmt[L] == "<block>" || isfuncdef(lcode[ltopL[L]])) find("L-REQ", i, name " is not at global scope (statement " lstmt[L] ")")
        if (!hasMarkers) find("L-REQ", i, name " cannot be shown to sit in §08: the file has no // §NN section markers yet")
        else if (sec[i] != 8) find("L-REQ", i, name " is outside §08 (section " sec[i] ")")
        if (call ~ /lookahead_off/) find("L-REQ", i, name " with lookahead_off")
        if (name == "request.security_lower_tf") {
          # R7 exception (ARCH §7.3 item 5): unshifted by design, but its timeframe must not go through f_tfSafe
          na_ = splitargs(call); tfa = ""
          for (k = 1; k <= na_; k++) if (ARGS[k] ~ /^[ \t]*timeframe[ \t]*=[^=]/) tfa = ARGS[k]
          if (tfa == "" && na_ >= 2 && ARGS[2] !~ /^[ \t]*[A-Za-z_]+[ \t]*=[^=]/) tfa = ARGS[2]
          if (tfa ~ /f_tfSafe[ \t]*\(/) find("L-REQ", i, "request.security_lower_tf timeframe wrapped in f_tfSafe() (it would turn the lower TF into the chart TF)")
        }
        if (name == "request.security") {
          if (call !~ /lookahead_on/ && call !~ /lookahead_off/) find("L-REQ", i, "request.security without lookahead = barmerge.lookahead_on (the default is lookahead_off)")
          na_ = splitargs(call); ex = ltrim(ARGS[3]); sub(/[ \t]+$/, "", ex)
          if (na_ < 3 || ex ~ /^[A-Za-z_]+[ \t]*=[^=]/) find("L-REQ", i, "request.security expression argument not found in third position")
          else if (ex ~ /^\[/) {
            inner = "x(" substr(ex, 2, length(ex) - 2) ")"; ne = splitargs(inner)
            for (k = 1; k <= ne; k++) { el_ = ltrim(ARGS[k]); sub(/[ \t]+$/, "", el_)
              if (!shifted(el_)) { if (el_ ~ /^[A-Za-z_][A-Za-z0-9_.]*[ \t]*\(/) REVIEW[++nrev] = "L" i ": tuple element " el_ " is a call; confirm its value is [n]-shifted"
                else find("L-REQ", i, "requested tuple element not [n]-shifted: " el_) } }
          } else if (!shifted(ex)) {
            if (ex ~ /^[A-Za-z_][A-Za-z0-9_.]*[ \t]*\(/) REVIEW[++nrev] = "L" i ": expression " ex " is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)"
            else find("L-REQ", i, "requested expression not [n]-shifted: " ex)
          }
        }
      }
    }
    if (MODE["L-BIX"] != "OFF" && fbOn && hasMarkers && sec[i] != 13 && tok(c, "firstBarTime")) {
      rest = c; off = 0
      while (match(rest, /(^|[^A-Za-z0-9_.])plot[ \t]*\(/)) {
        p = off + RSTART; seg = substr(rest, RSTART, RLENGTH); if (seg !~ /^[A-Za-z]/) { p++; seg = substr(seg, 2) }
        q = p + length(seg) - 1; e = callend(c, q); call = substr(c, p, e - p + 1); off = q; rest = substr(c, q + 1)
        if (tok(call, "firstBarTime") && !lsupp(L, "L-BIX")) find("L-BIX", i, "firstBarTime read in a plot() (display-only, R-69; a plot value differs between start points)")
      }
    }
    if (MODE["L-TAG"] != "OFF") {
      rest = c; off = 0
      while (match(rest, /(^|[^A-Za-z0-9_.])(plot|plotshape|plotchar|label\.new|alert|table\.cell)[ \t]*\(/)) {
        p = off + RSTART; seg = substr(rest, RSTART, RLENGTH); if (seg !~ /^[A-Za-z]/) { p++; seg = substr(seg, 2) }
        name = seg; sub(/[ \t]*\($/, "", name)
        q = p + length(seg) - 1; e = callend(c, q); rcall = substr(r, p, e - p + 1); call = substr(c, p, e - p + 1)
        off = q; rest = substr(c, q + 1)
        if (name == "table.cell" && call !~ /tooltip/) continue
        if (rcall ~ /\[(L|K)[0-9]/ || rcall ~ /\[R\]/ || rcall ~ /f_tag[ \t]*\(/) continue
        if (lsupp(L, "L-TAG")) continue
        find("L-TAG", i, name " without a tag token ([L<n>, [K<n> or [R]) or f_tag()")
      }
    }
  }
  # R7 reads (ARCH §7.3 item 5, §15 rule 7): the variables a request.security_lower_tf statement assigns are read
  # only inside §13, the confirmed-bar engine
  if (MODE["L-REQ"] != "OFF") for (k = 1; k <= nr7; k++) {
    L0 = R7L[k]; tl = ltrim(lcode[L0]); ap = assignpos(tl); nv = 0; delete R7V
    if (ap > 0) {
      lhs = substr(tl, 1, ap - 1)
      if (lhs ~ /^\[/) { gsub(/[\[\]]/, "", lhs); nn_ = split(lhs, tt_, ",")
        for (j = 1; j <= nn_; j++) if (match(tt_[j], /[A-Za-z_][A-Za-z0-9_]*[ \t]*$/)) { v = substr(tt_[j], RSTART, RLENGTH); sub(/[ \t]+$/, "", v); R7V[++nv] = v } }
      else { v = lhsname(tl); if (v != "") R7V[++nv] = v }
    }
    for (j = 1; j <= nv; j++) { v = R7V[j]
      for (L2 = 1; L2 <= nL; L2++) {
        if (L2 == L0 || !tok(lcode[L2], v)) continue
        for (i2 = lstart[L2]; i2 <= lend[L2]; i2++) if (tok(code[i2], v)) break
        if (i2 > lend[L2]) i2 = lstart[L2]
        if (hasMarkers && sec[i2] == 13) continue
        if (lsupp(L2, "L-REQ")) continue
        find("L-REQ", i2, "R7 lower-TF result " v " read outside §13 (the confirmed-bar engine)" (hasMarkers ? " (section " sec[i2] ")" : ": the file has no // §NN section markers yet"))
      }
    }
  }
  if (MODE["L-REQ"] != "OFF") {
    if (nuniq > 11) find("L-REQ", 0 + lstart[1], "request budget: " nuniq " unique request.* calls > 11 (ARCH §16.1, §20.2 R-166)")
    if (nelem > 60) find("L-REQ", 0 + lstart[1], "request budget: " nelem " tuple elements > 60 (ARCH §16.1, §20.2 R-152)")
  }
  # L-MED (ARCH §20.2 R-121): the guard structure of stepOcc, the only writer of a SlotTab ring
  if (MODE["L-MED"] != "OFF") {
    hasSlot = 0; hasOcc = 0; curF = ""; curFL = 0
    for (i = 1; i <= nl; i++) if (code[i] ~ /^type[ \t]+SlotTab([^A-Za-z0-9_]|$)/) hasSlot = 1
    for (i = 1; i <= nl; i++) {
      c = code[i]; if (ltrim(c) == "") continue
      if (lead(c) == 0) { curF = ""; if (isfuncdef(c)) { curF = c; curFL = i; if (c ~ /^method[ \t]+stepOcc[ \t]*\([ \t]*SlotTab[ \t]+this/) hasOcc = 1 } ; continue }
      if (curF == "" || index(curF, "SlotTab") == 0) continue
      isOcc = (curF ~ /^method[ \t]+stepOcc[ \t]*\(/)
      if (c ~ /\.ring\.set[ \t]*\(/) {
        if (!isOcc) { if (!supp(i, "L-MED")) find("L-MED", i, "a SlotTab ring written outside stepOcc (R-121: stepOcc is its only writer)") }
        else { g = medguard(i, lead(c)); if ((g !~ /not[ \t]+na[ \t]*\([ \t]*oldSlot[ \t]*\)/ || g !~ /this\.n[ \t]*>[ \t]*0/) && !supp(i, "L-MED")) find("L-MED", i, "stepOcc writes the ring outside \"if not na(oldSlot) and this.n > 0\" (R-121: only a mean of n > 0 values enters the median)") }
      }
      if (isOcc && c ~ /this\.sum[ \t]*:=/ && c !~ /this\.sum[ \t]*:=[ \t]*0(\.0*)?[ \t]*$/) {
        g = medguard(i, lead(c)); if (g !~ /^[ \t]*if[ \t]+not[ \t]+na[ \t]*\([ \t]*x[ \t]*\)/ && !supp(i, "L-MED")) find("L-MED", i, "stepOcc adds to sum outside \"if not na(x)\" (R-121: an na would enter the slot mean)")
      }
    }
    if (hasSlot && !hasOcc) find("L-MED", 1, "a SlotTab type without \"method stepOcc(SlotTab this, ...)\" (R-121 names it the only ring writer)")
  }
  for (k in BADSUP) { split(k, kk, SUBSEP); find(kk[1], kk[2], "apex-ignore for " kk[1] " without a written reason (>= 10 characters): not honoured") }
  # report
  printf "APEX lints (ARCH §7.3) on %s%s\n", fname, (step == "" ? " (all lints blocking)" : " (step S" step " schedule)")
  printf "  section markers: %s | statements: %d | request.* calls: %d (%d unique; %d tuple elements, R7 as 3; limits 11 / 60)\n", (hasMarkers ? "present" : "none yet"), nL, nreq, nuniq, nelem
  fail = 0; no = split(ORDER, ord, " ")
  for (k = 1; k <= no; k++) { l = ord[k]; nf = NF_[l] + 0
    st_ = (MODE[l] == "OFF" ? "off" : (nf == 0 ? "pass" : (MODE[l] == "BLOCK" ? "FAIL" : "findings (report-only)")))
    printf "  %-8s %-6s %4d finding(s)  %s\n", l, MODE[l], nf, st_
    if (MODE[l] == "BLOCK" && nf > 0) fail = 1 }
  for (k = 1; k <= no; k++) { l = ord[k]; nf = NF_[l] + 0; if (nf == 0 || MODE[l] == "OFF") continue
    printf "--- %s (%s): %d finding(s)%s\n", l, MODE[l], nf, (nf > maxshow ? ", first " maxshow " shown" : "")
    for (j = 1; j <= nf && j <= maxshow; j++) printf "  %s\n", FL[l, j] }
  if (nrev > 0) { printf "--- L-REQ review items (not findings): %d\n", nrev; for (j = 1; j <= nrev; j++) printf "  %s\n", REVIEW[j] }
  printf "RESULT: %s\n", (fail ? "FAIL (a blocking lint has findings)" : "PASS (no blocking lint has findings)")
  exit fail
}' "$FILE"
