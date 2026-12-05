import sys, time, json, urllib.request, urllib.parse, statistics, xml.etree.ElementTree as ET
from datetime import date
E="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            time.sleep(2+i*2)
    raise
def times(journal, mindate="2025/06/01", maxdate="2026/11/30", n=300):
    q=f'"{journal}"[ta] AND journal article[pt]'
    u=E+"esearch.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",term=q,retmax=n,datetype="edat",mindate=mindate,maxdate=maxdate,retmode="json",sort="pub_date"))
    ids=json.loads(get(u))["esearchresult"]["idlist"]; time.sleep(0.4)
    if not ids: return None
    x=get(E+"efetch.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",id=",".join(ids),retmode="xml"))); time.sleep(0.4)
    root=ET.fromstring(x); d=[];d2=[]
    for art in root.findall(".//PubmedArticle"):
        h={}
        for p in art.findall(".//History/PubMedPubDate"):
            try: h[p.get("PubStatus")]=date(int(p.findtext("Year")),int(p.findtext("Month")),int(p.findtext("Day")))
            except: pass
        if "received" in h and "accepted" in h:
            v=(h["accepted"]-h["received"]).days
            if 0<=v<1500: d.append(v)
    if not d: return dict(journal=journal,n_ids=len(ids),n=0)
    d.sort()
    q=lambda p:d[int(p*(len(d)-1))]
    return dict(journal=journal,n_ids=len(ids),n=len(d),median=statistics.median(d),q25=q(.25),q75=q(.75),frac_le72=round(sum(v<=72 for v in d)/len(d),2))
if __name__=="__main__":
    for j in sys.argv[1:]:
        try: print(json.dumps(times(j)),flush=True)
        except Exception as e: print(json.dumps(dict(journal=j,err=str(e))),flush=True)
