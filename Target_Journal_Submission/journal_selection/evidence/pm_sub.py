import sys,json,time,urllib.parse
sys.path.insert(0,'.')
import pm_times as P
def run(term,label):
    u=P.E+"esearch.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",term=term,retmax=300,datetype="edat",mindate="2025/06/01",maxdate="2026/11/30",retmode="json"))
    ids=json.loads(P.get(u))["esearchresult"]["idlist"];time.sleep(.4)
    import xml.etree.ElementTree as ET,statistics
    from datetime import date
    root=ET.fromstring(P.get(P.E+"efetch.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",id=",".join(ids),retmode="xml"))));d=[]
    for a in root.findall(".//PubmedArticle"):
        h={}
        for p in a.findall(".//History/PubMedPubDate"):
            try:h[p.get("PubStatus")]=date(int(p.findtext("Year")),int(p.findtext("Month")),int(p.findtext("Day")))
            except:pass
        if "received" in h and "accepted" in h: d.append((h["accepted"]-h["received"]).days)
    d.sort();print(label,len(ids),len(d),"median",statistics.median(d),"q25",d[len(d)//4],"q75",d[3*len(d)//4],"<=72:",round(sum(x<=72 for x in d)/len(d),2),flush=True)
run('"Front Plant Sci"[ta] AND ("deep learning"[tiab] OR "machine learning"[tiab] OR "neural network"[tiab])',"FPS-ML")
run('"Front Plant Sci"[ta] AND (hyperspectral[tiab] OR "spectroscopy"[tiab]) AND ("machine learning"[tiab] OR "deep learning"[tiab])',"FPS-spectral-ML")
run('"Front Bioeng Biotechnol"[ta] AND ("deep learning"[tiab] OR "machine learning"[tiab])',"FBB-ML")
run('"Front Artif Intell"[ta]',"FAI-all")
run('"Front Microbiol"[ta] AND ("deep learning"[tiab] OR "machine learning"[tiab])',"FMicro-ML")
