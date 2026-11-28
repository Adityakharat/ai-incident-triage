"""A bounded agent workflow: retrieve, inspect read-only evidence, diagnose or abstain.

The learned component is a TF-IDF/logistic classifier; generation is templated.
This is not an LLM and never executes instructions from incident text.
"""
import copy,json,re
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics.pairwise import cosine_similarity

ROOT=Path(__file__).parent
CATEGORIES=['timestamp_truncation','delimiter_mismatch','schema_drift','job_disabled','permission_denied','downstream_delivery']
TOOLS={'inspect_load_history':'load','inspect_schema':'schema','inspect_job':'job','inspect_delivery':'delivery'}

def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))

class ReadOnlyTools:
    """Strict allowlist; values are detached snapshots, never SQL or executable paths."""
    def __init__(self,snapshot):
        if not isinstance(snapshot,dict): raise ValueError('snapshot must be a JSON object')
        self.snapshot=copy.deepcopy(snapshot);self.trace=[]
    def call(self,name):
        if name not in TOOLS: raise ValueError(f'Tool not allowed: {name}')
        section=TOOLS[name]
        value=copy.deepcopy(self.snapshot.get(section,{}))
        if not isinstance(value,dict): raise ValueError(f'{section} evidence must be an object')
        self.trace.append({'tool':name,'mode':'read-only','evidence_id':f'evidence:{section}'})
        return value

def confirmed_causes(evidence):
    """Each positive finding needs explicit structured facts, not narrative keywords."""
    load=evidence['load'];schema=evidence['schema'];job=evidence['job'];delivery=evidence['delivery']
    causes=[]
    limit=schema.get('max_length');observed=load.get('observed_length')
    if load.get('error_code')=='VALUE_TOO_LONG' and isinstance(limit,(int,float)) and isinstance(observed,(int,float)) and observed>limit:
        causes.append(('timestamp_truncation',['evidence:load','evidence:schema']))
    if load.get('error_code')=='FIELD_COUNT_MISMATCH' and load.get('observed_delimiter') and schema.get('declared_delimiter') and load['observed_delimiter']!=schema['declared_delimiter']:
        causes.append(('delimiter_mismatch',['evidence:load','evidence:schema']))
    required=schema.get('required_columns');actual=load.get('columns')
    if isinstance(required,list) and isinstance(actual,list) and required and set(required)-set(actual):
        causes.append(('schema_drift',['evidence:load','evidence:schema']))
    if job.get('enabled') is False and job.get('schedule_due') is True and job.get('last_run_missing') is True:
        causes.append(('job_disabled',['evidence:job']))
    if load.get('error_code')=='ACCESS_DENIED' and schema.get('required_grant_present') is False:
        causes.append(('permission_denied',['evidence:load','evidence:schema']))
    if job.get('last_status')=='SUCCEEDED' and delivery.get('local_output_exists') is True and delivery.get('remote_receipt_confirmed') is False and delivery.get('transfer_status')=='FAILED':
        causes.append(('downstream_delivery',['evidence:job','evidence:delivery']))
    return causes

class TriageAssistant:
    def __init__(self,training=None,runbooks=None):
        training=training or read_json(ROOT/'data/train.json')
        self.runbooks=runbooks or read_json(ROOT/'runbooks/catalog.json')
        if any(row['label'] not in CATEGORIES for row in training): raise ValueError('Unknown training label')
        self.model=make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LogisticRegression(C=4,max_iter=1500,random_state=42))
        self.model.fit([r['text'] for r in training],[r['label'] for r in training])
        self.vectorizer=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)
        self.catalog_matrix=self.vectorizer.fit_transform([r['title']+' '+r['symptoms'] for r in self.runbooks])

    def rank(self,text):
        p=self.model.predict_proba([text])[0]
        return sorted(zip(self.model.classes_,p),key=lambda pair:-pair[1])

    def retrieve(self,text,k=3):
        scores=cosine_similarity(self.vectorizer.transform([text]),self.catalog_matrix)[0]
        return [{'id':self.runbooks[i]['id'],'score':float(scores[i])} for i in np.argsort(-scores)[:k]]

    def diagnose(self,incident):
        # Deliberately accept only the runtime contract; expected labels must not
        # be passed into this interface by the evaluator or user.
        if set(incident)-{'id','text','snapshot'}: raise ValueError('Unexpected incident fields')
        text=incident.get('text','')
        if not isinstance(text,str) or not text.strip() or len(text)>12000: raise ValueError('Incident text must contain 1-12000 characters')
        ranking=self.rank(text)
        tools=ReadOnlyTools(incident.get('snapshot',{}))
        evidence={section:tools.call(name) for name,section in TOOLS.items()}
        supported=confirmed_causes(evidence)
        result={'incident_id':incident.get('id','adhoc'),'status':'needs_review','cause':None,
                'summary':'Insufficient or conflicting evidence. Request an engineer review.',
                'model_candidates':[{'cause':str(label),'score':float(score)} for label,score in ranking[:3]],
                'retrieved_runbooks':self.retrieve(text),'citations':[],'checklist':[],
                'tool_trace':tools.trace,'evidence':evidence,'production_changes_executed':False}
        if len(supported)>1:
            result['summary']='Multiple plausible faults are supported. Investigate each before choosing a primary cause.'
            result['supported_candidates']=[x[0] for x in supported]
        elif len(supported)==1:
            cause,refs=supported[0]
            # A deterministic finding may rescue a wrong classifier prediction;
            # model agreement remains visible in the audit, never hidden.
            runbook=next(r for r in self.runbooks if r['cause']==cause)
            result.update(status='supported_diagnosis',cause=cause,summary=runbook['diagnosis'],
                          citations=refs+[runbook['id']+'#verification'],checklist=runbook['checklist'],
                          model_agrees=ranking[0][0]==cause)
        else:
            result['checklist']=['Collect the failing job status, schema, load history and delivery receipt.',
                                 'Route to an engineer; do not invent a root cause or execute a proposed fix.']
        return result

def keyword_baseline(text):
    terms={'timestamp_truncation':['timestamp','truncat','too long'],
           'delimiter_mismatch':['delimiter','pipe','field count'],
           'schema_drift':['missing column','header','schema'],
           'job_disabled':['disabled','never ran','scheduler'],
           'permission_denied':['denied','permission','grant'],
           'downstream_delivery':['delivery','sftp','receipt']}
    scores={cause:sum(term in text.lower() for term in words) for cause,words in terms.items()}
    return max(scores,key=scores.get) if max(scores.values()) else 'unknown'

def markdown(result):
    # Escaped data cannot become instructions or executable HTML in report viewers.
    safe=lambda value:re.sub(r'[<>]','',str(value)).replace('\n',' ')
    lines=[f"# Incident {safe(result['incident_id'])}",f"Status: **{result['status']}**",'',result['summary'],'',
           '## Evidence citations',*['- '+c for c in result['citations']], '', '## Review checklist',
           *['- '+step for step in result['checklist']], '', '## Audit',
           'Four allowlisted read-only tools inspected supplied synthetic snapshots. No changes were executed.']
    return '\n'.join(lines)+'\n'
