"""Runs run_locked.py on the invented data and lists every file that is read or written."""
import sys,os,runpy
H=os.path.dirname(os.path.abspath(__file__)); E=os.path.dirname(H); seen=set()
sys.addaudithook(lambda ev,a: seen.add(("write " if len(a)>1 and isinstance(a[1],str) and set(a[1])&set("wa+") else "read ")+str(a[0])) if ev=="open" else seen.add(ev+" "+str(a)[:200]) if ev in("os.remove","os.rename","shutil.rmtree","subprocess.Popen","socket.connect","os.symlink","os.listdir") else None)
import pandas as pd, pyarrow.parquet as pq
rp,pf=pd.read_parquet,pq.ParquetFile
pd.read_parquet=lambda p,*a,**k:(seen.add("parquet "+str(p)),rp(p,*a,**k))[1]
class PF(pf):
    def __init__(s,p,*a,**k): seen.add("parquet "+str(p)); super().__init__(p,*a,**k)
pq.ParquetFile=PF
sys.path.insert(0,E); sys.argv=["run_locked.py","--dry","--out",H+"/dry2.csv"]
runpy.run_path(E+"/run_locked.py",run_name="__main__")
for s in sorted(seen):
    if E in s and "/__pycache__/" not in s or s.startswith(("write","os.","shutil","subproc","socket")) or "/home/user/m" in s or "/coord" in s: print("T",s.replace(E,"E"))
