"""Show a new DOL only when session order flow since 18:00 NY leans toward it and VIX/VIX3M is raised.
WEAK: best of about 90 variants, and the edge fades at VIX/VIX3M cut-offs of 0.92 and 0.98."""
import numpy as np
def keep(df):
    lean = np.nan_to_num(df.dr_sess.values * df.dolside.values)
    return (lean > 0.024) & (np.nan_to_num(df.vix_ts.values) > 0.95)
