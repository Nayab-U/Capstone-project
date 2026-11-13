import re, sys, json, base64
import numpy as np
P="/Users/hafizanayab/Desktop/Nayab/Capstone-project/Capstone-project/app"
sys.path.insert(0, P)
from streamlit.testing.v1 import AppTest
LAB={"age":"Age","gcs":"Glasgow","bun":"Blood urea","hr":"Heart rate","temp":"Temperature","rr":"Respiratory",
     "pao2":"Arterial oxygen (PaO2)","urine":"Urine"}
def walk(node,out,shap):
    p=getattr(node,"proto",None)
    if p is not None:
        s=str(p)
        for m in re.findall(r'body: "((?:[^"\\]|\\.)*)"', s):
            t=re.sub("<[^>]+>"," ",m.encode().decode('unicode_escape')); t=re.sub(r"\s+"," ",t).strip()
            if re.search(r"risk patient|All patients|If the patient survives", t): out.append(t[:140])
        if hasattr(p,"spec") and p.spec:
            try:
                d=json.loads(p.spec)["data"][0]
                if d.get("orientation")=="h":
                    x=d["x"]; x=np.frombuffer(base64.b64decode(x["bdata"]),dtype=x["dtype"]) if isinstance(x,dict) else x
                    shap.extend([(a,round(float(b),2)) for a,b in zip(d["y"],x)][::-1][:3])
            except Exception: pass
    ch=getattr(node,"children",None)
    if isinstance(ch,dict):
        for c in ch.values(): walk(c,out,shap)
def run(name, v, hours=24, sex="Female", icu=None):
    at=AppTest.from_file(P+"/views/calculator.py", default_timeout=120); at.run()
    [b.click() for b in at.button if b.label=="Clear"]; at.run()
    if hours!=24: at.segmented_control[0].set_value(hours)
    at.segmented_control[1].set_value(sex)
    if icu: at.selectbox[0].select(icu)
    for k,val in v.items():
        if k=="vent": at.toggle[0].set_value(val); continue
        for n in at.number_input:
            if n.label.startswith(LAB[k]): n.set_value(val)
    at.run()
    out=[];shap=[]; walk(at._tree,out,shap)
    print("==",name,hours,"h", v)
    for o in dict.fromkeys(out): print("    ",o)
    print("     SHAP:",shap)
base=dict(age=70,gcs=15,bun=15,hr=80,temp=37.0,rr=16,pao2=95,urine=150,vent=False)
s2=dict(base, rr=30, pao2=65, hr=115, temp=38.8)
s3=dict(s2, vent=True, rr=None, pao2=80, gcs=10, hr=105)
s4=dict(s3, urine=20, bun=55)
s5=dict(s4, gcs=5)
s6=dict(age=70,gcs=14,bun=30,hr=85,temp=37.2,rr=18,pao2=95,urine=120,vent=False)
for n,v in [("1 stable",base),("2 breathing worse",s2),("3 ventilated+sedated",s3),("4 kidneys",s4),("5 GCS 5",s5),("6 recovery",s6)]:
    run(n,v)
for h in (6,48): run("5 GCS 5",s5,hours=h)
