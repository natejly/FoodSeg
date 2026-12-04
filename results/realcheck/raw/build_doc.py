import re
T=open("/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/realcheck/tables.md").read()
parts=re.split(r"(?m)^(?=### T\d)",T)
tab={p.split(".")[0].replace("### ",""):p.strip() for p in parts if p.startswith("### T")}
head=open("doc_head.md").read(); body=open("doc_body.md").read(); tail=open("doc_tail.md").read().replace("All 292 + 207 frames have tracking state `normal` for ARKit.","All frames of all three scans (N = 661) have ARKit tracking state `normal`.")
sec=open("doc_sections.md").read()
sec=re.sub(r"\{\{(T\d+)\}\}",lambda m:tab[m.group(1)],sec)
out=head+body+tab["T1"]+"\n"+tail+sec
open("/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/docs/REAL_CHECK.md","w").write(out)
print(len(out))
