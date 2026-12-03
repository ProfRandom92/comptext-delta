"""Point-event replay, deterministic scope, and hash-linked local receipts."""
import hmac,re
from .contracts import decode_envelope,key,day,digest,fields,fail,STATES,MAX_EVENTS,canonical
SCHEMA='comptext.delta.receipt.v1'
STAGES=('validated','selected','resolved')
ZERO='0'*64
def replay(envelope,subject,effective,recorded):
    subject=key(subject); effective=day(effective); recorded=day(recorded)
    events=decode_envelope(envelope)
    query={'subject':subject,'effective':effective,'recorded':recorded}
    eligible=sorted((e for e in events if e.subject==subject and e.effective<=effective and e.recorded<=recorded),key=lambda e:(e.effective,e.recorded))
    top=eligible[-1] if eligible else None
    ids=[e.id for e in eligible]
    result=dict(query,state=top.state if top else 'UNKNOWN',witness=top.id if top else None,evidence_ids=ids)
    payloads=(
        {'source_sha256':digest([e.as_dict() for e in events]),'events':len(events)},
        {'query':query,'evidence_ids':ids},
        result,
    )
    prev=ZERO; trace=[]
    for stage,data in zip(STAGES,payloads):
        frame=dict(stage=stage,data=data,prev=prev)
        prev=digest(frame)
        trace.append(dict(frame,hash=prev))
    return {'schema':SCHEMA,'trace':trace,'result':result,'head':prev}
def verify(receipt,expected_head,envelope=None):
    if type(expected_head) is not str or not re.fullmatch('[a-f0-9]{64}',expected_head):fail('expected head must be SHA-256')
    fields(receipt,('schema','trace','result','head'))
    trace=receipt['trace']
    if receipt['schema']!=SCHEMA or type(trace) is not list or len(trace)!=len(STAGES):fail('invalid receipt')
    prev=ZERO
    for stage,f in zip(STAGES,trace):
        fields(f,('stage','data','prev','hash'))
        if f['stage']!=stage or f['prev']!=prev or type(f['data']) is not dict:fail('invalid trace structure')
        prev=digest({'stage':stage,'data':f['data'],'prev':prev})
        if f['hash']!=prev:fail('trace hash mismatch')
    if receipt['head']!=prev or not hmac.compare_digest(prev,expected_head):fail('head mismatch')
    a,b,c=(f['data'] for f in trace)
    fields(a,('events','source_sha256')); fields(b,('query','evidence_ids'))
    fields(c,('subject','effective','recorded','state','witness','evidence_ids'))
    if type(a['events']) is not int or not 0<=a['events']<=MAX_EVENTS or type(a['source_sha256']) is not str or not re.fullmatch('[a-f0-9]{64}',a['source_sha256']):fail('invalid validation stage')
    query=b['query'];fields(query,('subject','effective','recorded'))
    key(query['subject']);day(query['effective']);day(query['recorded'])
    if canonical(query)!=canonical({k:c[k] for k in query}) or canonical(c)!=canonical(receipt['result']):fail('result mismatch')
    ids=b['evidence_ids']
    if type(ids) is not list or len(ids)>a['events'] or ids!=c['evidence_ids']:fail('evidence mismatch')
    if len(set(map(key,ids)))!=len(ids):fail('duplicate evidence id')
    if ids:
        if c['witness']!=ids[-1] or type(c['state']) is not str or c['state'] not in STATES:fail('witness mismatch')
    elif c['witness'] is not None or c['state']!='UNKNOWN':fail('unknown state mismatch')
    if envelope is not None and canonical(replay(envelope,**query))!=canonical(receipt):fail('source replay mismatch')
    return {'valid':True,'head':prev,'source_replayed':envelope is not None}
