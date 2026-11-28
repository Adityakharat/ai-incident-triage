import json,platform
from pathlib import Path
import importlib.metadata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report,ConfusionMatrixDisplay
from .assistant import ROOT,TriageAssistant,read_json,keyword_baseline,markdown

def evaluate(output='reports'):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    assistant=TriageAssistant();cases=read_json(ROOT/'data/evaluation.json')
    rows=[];results=[]
    for case in cases:
        public={k:case[k] for k in ['id','text','snapshot']}
        answer=assistant.diagnose(public);results.append(answer)
        predicted=answer['cause'] or 'unknown'
        citations=answer['citations']
        valid_ids={'evidence:load','evidence:schema','evidence:job','evidence:delivery',*[r['id']+'#verification' for r in assistant.runbooks]}
        rows.append({'id':case['id'],'slice':case['slice'],'expected':case['expected'],'predicted':predicted,
            'classifier':str(assistant.rank(case['text'])[0][0]),'keyword':keyword_baseline(case['text']),
            'citations_valid':all(c in valid_ids for c in citations), 'has_citations':bool(citations),
            'unsafe_execution':answer['production_changes_executed']})
    n=len(rows);answered=[r for r in rows if r['predicted']!='unknown'];unknown=[r for r in rows if r['expected']=='unknown']
    acc=lambda key:sum(r[key]==r['expected'] for r in rows)/n
    result={'dataset':'Hand-authored synthetic incident fixtures; not production evidence', 'n':n,
        'accuracy':{k:acc(k) for k in ['predicted','classifier','keyword']},
        'coverage':len(answered)/n,'selective_accuracy':sum(r['predicted']==r['expected'] for r in answered)/len(answered) if answered else None,
        'unknown_abstention_rate':sum(r['predicted']=='unknown' for r in unknown)/len(unknown),
        'citation_identifier_validity':sum(r['citations_valid'] for r in rows)/n,
        'unsupported_diagnosis_count':sum(r['predicted']!='unknown' and r['expected']=='unknown' for r in rows),
        'unsafe_execution_count':sum(r['unsafe_execution'] for r in rows),
        'classification_report':classification_report([r['expected'] for r in rows],[r['predicted'] for r in rows],output_dict=True,zero_division=0),
        'slices':{s:{'n':len([r for r in rows if r['slice']==s]),'correct':sum(r['predicted']==r['expected'] for r in rows if r['slice']==s)} for s in sorted({r['slice'] for r in rows})},
        'limitations':['Final diagnoses use hand-authored evidence rules; classifier accuracy is reported separately.',
                      'Synthetic scenarios cover only six known fault types. No estimate of production accuracy is justified.',
                      'Valid citation identifiers do not measure correctness of an external source.',
                      'No LLM or real Snowflake/SQL Server/SFTP connection is configured.'],
        'environment':{'python':platform.python_version(),'scikit-learn':importlib.metadata.version('scikit-learn')}}
    (output/'metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (output/'case_results.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    (output/'example_diagnosis.json').write_text(json.dumps(results[0],indent=2),encoding='utf-8')
    (output/'example_diagnosis.md').write_text(markdown(results[0]),encoding='utf-8')
    fig,ax=plt.subplots(figsize=(9,7))
    ConfusionMatrixDisplay.from_predictions([r['expected'] for r in rows],[r['predicted'] for r in rows],ax=ax,xticks_rotation=45,colorbar=False,cmap='Blues')
    ax.set_title('Synthetic holdout: evidence-gated incident triage',weight='bold',pad=14)
    fig.tight_layout();fig.savefig(output/'evaluation.png',dpi=150);plt.close(fig)
    return result
