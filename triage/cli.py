import argparse,json
from pathlib import Path
from .assistant import ROOT,TriageAssistant,read_json,markdown
from .evaluate import evaluate

def main():
    p=argparse.ArgumentParser(description='Read-only ML incident triage demo')
    subs=p.add_subparsers(dest='command',required=True)
    d=subs.add_parser('demo');d.add_argument('--case-id',default='known-00-0');d.add_argument('--output',default='reports/demo')
    q=subs.add_parser('diagnose');q.add_argument('incident');q.add_argument('--output',default='reports/adhoc')
    e=subs.add_parser('evaluate');e.add_argument('--output',default='reports')
    args=p.parse_args()
    if args.command=='evaluate': print(json.dumps(evaluate(args.output),indent=2));return
    if args.command=='demo':
        cases=read_json(ROOT/'data/evaluation.json')
        selected=next((c for c in cases if c['id']==args.case_id),None)
        if selected is None: p.error('Unknown case ID; see triage/data/evaluation.json')
        incident={k:selected[k] for k in ['id','text','snapshot']}
    else: incident=read_json(args.incident)
    result=TriageAssistant().diagnose(incident)
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    (out/'diagnosis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (out/'diagnosis.md').write_text(markdown(result),encoding='utf-8')
    print(markdown(result))
