import sys,os; E=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[E,E+"/lib",E+"/rules_a"]
import run_open as ro, edgelib as el
for t in "t01 t02 t07 t08 t09 t10 t11 t12 t13 t14 t17 t18 t19 t20".split():
    ro.clear_cache(); print(t,"look-ahead failures:",el.lookahead_check(ro.get_rule(t),n=12 if t in("t01","t02") else 40,seed=4242),flush=True)
