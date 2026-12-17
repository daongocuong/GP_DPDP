"""Check the Stage 1 package without importing the simulator or trainers."""
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from read_artifacts import ROOT, STAGE, load_data, readcsv

def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(["git","--no-optional-locks",*args],cwd=ROOT)

def check():
    data=load_data(export=False)
    manifest=readcsv(STAGE/"FIGURE_MANIFEST.csv")
    assert len(manifest)==len({r["id"] for r in manifest})==36
    assert len(readcsv(STAGE/"TASK_COMPLETION.csv"))==8
    assert all(p["status"]=="COMPLETED" for p in readcsv(STAGE/"TASK_COMPLETION.csv"))
    for row in manifest:
        for path in row["source_data"].split(" | "):
            assert (ROOT/path).is_file(),path
        assert (STAGE/row["editable"]).is_file()
        pdf=STAGE/row["pdf"]
        assert pdf.read_bytes().startswith(b"%PDF-")
        svg=ET.parse(STAGE/row["svg"]).getroot()
        assert "viewBox" in svg.attrib
        assert not any(x.tag.rsplit("}",1)[-1]=="image" for x in svg.iter()),row["svg"]
        assert (STAGE/row["png"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    evidence=readcsv(STAGE/"SOURCE_EVIDENCE.csv")
    keys=list(evidence[0])
    for r in evidence:
        p=ROOT/r[keys[3]]
        assert file_hash(p)==r[keys[7]],p
        if r[keys[5]]:
            low,high=map(int,[r[keys[5]],r[keys[6]]])
            assert 1<=low<=high<=len(p.read_bytes().splitlines()),p
    for rel,n in [("individual_examples",4),("candidate_ranking",12),("terminal_statistics",5),("evolution_statistics",60),("operator_statistics",35),("test25_visits",50)]:
        path=STAGE/"data"/f"{rel}.csv"
        with path.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.reader(f))
        assert len(rows)==n+1 and len({len(r) for r in rows})==1,path
    all_md=[*STAGE.glob("*.md"),*STAGE.glob("methodology/*.md")]
    assert len(all_md)==11
    for target in all_md:
        text=target.read_text(encoding="utf-8")
        assert "�" not in text and text.count("\x60\x60\x60")%2==0
        for name in re.findall(r"\]\(([^)]+\.(?:md|csv|svg|png|pdf|tex))\)",text):
            assert (target.parent/name).is_file(),(target,name)
    report=(STAGE/"AI_HANDOVER_STAGE1.md").read_text(encoding="utf-8")
    for row in data["examples"]:
        assert row["hash"] in report and row["expr"] in report
    for token in ("baab4960","1648150066","V_1:1:2","V_2:3:4","V_4:1:2","363.6","4.301","4.060"):
        assert token in report,token
    latex=(STAGE/"latex/figure_references.tex").read_text(encoding="utf-8")
    assert all(r["pdf"] in latex and "{"+r["id"]+"}" in latex for r in manifest)
    print(f"Checked 108 figure exports, {len(evidence)} source hashes, 8 tasks and 6 data tables.")

if __name__=="__main__":
    check()
