# R-113 (CR-4) check, ARCH §20.2: under Custom, the effective calibration window is W = max(input, 100*H).
# Formulas: ARCH §10.4 and MATH F-44/F-47/F-48 (W_blk, B_max <= 253, G = floor(W/W_blk) - 1 blocks for gate clause (a), which needs G >= 20).
# Grid: 8 chart TFs x the 8 grid horizons x Custom inputs 5,000-20,000 (step 1,000, the input range of ARCH §17.5 group 11).
# Run: python3 -I r113_wcal_floor.py   (no inputs, no data; prints the minimum G and the (H, input) pairs where the floor binds).
import math
TF = [("1m",60),("3m",180),("5m",300),("15m",900),("30m",1800),("1h",3600),("4h",14400),("1D",86400)]
HS = [5,10,20,40,60,80,100,120]
def wblk(H,Bd,W): return max(math.ceil(max(2*H, min(max(4*H,Bd), W/25))), math.ceil(W/250))
worst = None; binds = set(); rows = 0
for name,s in TF:
    Bd = round(86400/s)
    for H in HS:
        for Win in range(5000, 20001, 1000):
            W = max(Win, 100*H)
            if W != Win: binds.add((H, Win))
            b = wblk(H,Bd,W); G = W//b - 1; Bm = math.ceil(W/b)+3; rows += 1
            assert b >= 4*H, (name,H,Win,b)
            if worst is None or G < worst[0]: worst = (G, name, H, Win, W, b, Bm)
            assert Bm <= 253
print("rows", rows, "all W_blk >= 4H: yes; all B_max <= 253: yes")
print("min G (W//W_blk - 1) and where:", worst)
print("floor binds for (H, input):", sorted(binds))
