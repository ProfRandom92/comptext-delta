"""Strict versioned, bounded JSON contract (not a general JSON canonicalization standard)."""
from dataclasses import dataclass
import hashlib,json,re
MAX_BYTES=2_000_000
MAX_EVENTS=5000
STATES={'PRESENT','ABSENT','WITHDRAWN'}
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}',re.ASCII)
class ContractError(ValueError): pass
def fail(message):raise ContractError(message)
def fields(x,names):
    if type(x) is not dict or set(x)!=set(names):fail('wrong fields')
def key(x):
    if type(x) is not str or not ID.fullmatch(x):fail('invalid identifier')
    return x
def day(x):
    if type(x) is not int or abs(x)>2_147_483_647:fail('invalid time')
    return x
def obj(pairs):
    x={}
    for k,v in pairs:
        if k in x:fail('duplicate JSON field')
        x[k]=v
    return x
def load(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:fail('input size or type')
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=obj,parse_constant=lambda _:fail('non-finite JSON'))
    except (UnicodeError,json.JSONDecodeError,RecursionError):fail('invalid UTF-8 JSON')
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
@dataclass(frozen=True)
class Event:
    id:str
    subject:str
    effective:int
    recorded:int
    state:str
    def as_dict(self):return vars(self).copy()
def decode_envelope(x):
    fields(x,('schema','events'))
    if x['schema']!='comptext.delta.events.v1' or type(x['events']) is not list or len(x['events'])>MAX_EVENTS:fail('invalid envelope')
    seen=set();ranks=set();events=[]
    for row in x['events']:
        fields(row,('id','subject','effective','recorded','state'))
        i=key(row['id']);s=key(row['subject']);v=day(row['effective']);k=day(row['recorded']);z=row['state']
        if type(z) is not str or z not in STATES:fail('invalid event state')
        if i in seen:fail('duplicate event id')
        if (s,v,k) in ranks:fail('ambiguous event rank')
        seen.add(i);ranks.add((s,v,k));events.append(Event(i,s,v,k,z))
    return sorted(events,key=lambda e:e.id)
