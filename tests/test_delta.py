import copy,json,random,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from comptext_delta import replay,verify
from comptext_delta.contracts import load,ContractError
P=Path(__file__).resolve().parents[1]
F=P/'examples'/'synthetic.json'
BASE=load(F.read_bytes())
def call(*a):
    return subprocess.run([sys.executable,'-B','-m','comptext_delta',*map(str,a)],cwd=P,capture_output=True,timeout=10)
class DeltaTests(unittest.TestCase):
    def test_seven_temporal_boundaries(self):
        for v,k,state,id in [(1,99,'UNKNOWN',None),(5,8,'PRESENT','e1'),(5,9,'ABSENT','e2'),(5,12,'WITHDRAWN','e3'),(7,99,'WITHDRAWN','e3'),(8,4,'PRESENT','e4'),(8,12,'PRESENT','e4')]:
            with self.subTest(v=v,k=k):
                x=replay(BASE,'x',v,k)['result'];self.assertEqual((x['state'],x['witness']),(state,id))
    def test_order_and_scope(self):
        a=replay(BASE,'x',5,9)
        self.assertEqual(a,replay(dict(BASE,events=BASE['events'][::-1]),'x',5,9))
        self.assertEqual(a['result']['evidence_ids'],['e1','e2'])
        self.assertEqual(replay(BASE,'y',5,9)['result']['witness'],'y1')
    def test_malformed_contract(self):
        for text in [b'{"schema":"x","schema":"y"}',b'{"value":NaN}',b'{"value":Infinity}',bytes([255]),b'[]']:
            with self.subTest(text=text):
                with self.assertRaises(ContractError):replay(load(text),'x',5,9)
        e=BASE['events'][0]
        for rows in [[e,e],[e,dict(e,id='tie')],[e,dict(e,effective=True,id='boolean')],[dict(e,state='UNKNOWN')],[dict(e,note='extra')],[dict(e,recorded=2147483648)]]:
            with self.subTest(rows=rows):
                with self.assertRaises(ContractError):replay(dict(BASE,events=rows),'x',5,9)
    def test_receipt_mutation_and_wrong_source(self):
        x=replay(BASE,'x',5,9)
        self.assertTrue(verify(x,x['head'],BASE)['source_replayed'])
        variants=[dict(x,head='0'*64),dict(x,trace=x['trace'][:-1]),dict(x,trace=x['trace'][::-1]),
                  dict(x,result=dict(x['result'],witness='y1'))]
        y=copy.deepcopy(x);y['trace'][1]['data']['evidence_ids'].append('y1');variants.append(y)
        for z in variants:
            with self.assertRaises(ContractError):verify(z,x['head'])
        with self.assertRaises(ContractError):verify(x,'0'*64)
        with self.assertRaises(ContractError):verify(x,x['head'],dict(BASE,events=[]))
    def test_sqlite_oracle_3136_queries(self):
        states=['PRESENT','ABSENT','WITHDRAWN']
        rng=random.Random(31057); n=0
        with sqlite3.connect(':memory:') as db:
            db.execute('create table e (id text, subject text, v integer, k integer, state text)')
            for h in range(64):
                events=[dict(id=f'e{i}',subject=('x','y')[i%2],effective=v,recorded=k,state=rng.choice(states)) for i,(v,k) in enumerate(rng.sample([(v,k) for v in range(12) for k in range(12)],rng.randint(2,27)))]
                db.execute('delete from e')
                db.executemany('insert into e values (:id,:subject,:effective,:recorded,:state)',events)
                for v in range(-1,13,2):
                    for k in range(-1,13,2):
                        expected=db.execute("select id,state from e where subject='x' and v<=? and k<=? order by v,k",(v,k)).fetchall()
                        r=replay(dict(BASE,events=events),'x',v,k)['result']
                        self.assertEqual(r['evidence_ids'],[x[0] for x in expected])
                        self.assertEqual((r['witness'],r['state']), expected[-1] if expected else (None,'UNKNOWN'));n+=1
        self.assertEqual(n,3136)
    def test_cli_roundtrip_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'state.receipt.json'
            args=['replay',F,'--subject','x','--effective',5,'--recorded',9,'--receipt',out]
            r=call(*args);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(out.read_bytes(),r.stdout)
            proof=json.loads(r.stdout);head=proof['head'];self.assertEqual(proof['result']['witness'],'e2')
            v=call('verify',out,'--head',head,'--input',F);self.assertEqual(v.returncode,0,v.stderr)
            self.assertTrue(json.loads(v.stdout)['source_replayed'])
            self.assertEqual(call(*args).returncode,2);self.assertEqual(out.read_bytes(),r.stdout)
            self.assertEqual(call('verify',out,'--head','0'*64).returncode,2)
    def test_cli_malformed_has_no_output_or_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_bytes(b'{"events":[],"events":[]}')
            out=Path(d)/'state.receipt.json'
            r=call('replay',p,'--subject','x','--effective',5,'--recorded',9,'--receipt',out)
            self.assertEqual(r.returncode,2);self.assertFalse(r.stdout);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
