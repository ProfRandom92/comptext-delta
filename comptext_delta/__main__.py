"""JSON CLI: python -m comptext_delta {replay,verify}."""
import argparse,os,sys,tempfile
from pathlib import Path
from .contracts import ContractError,canonical,load,MAX_BYTES
from .replay import replay,verify
def read(p):
    with open(p,'rb') as f:return load(f.read(MAX_BYTES+1))
def write_new(p,data):
    p=Path(p)
    fd,tmp=tempfile.mkstemp(prefix='.delta-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.link(tmp,p)
    finally:
        os.unlink(tmp)
def main():
    parser=argparse.ArgumentParser(prog='comptext-delta')
    sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('replay');r.add_argument('input');r.add_argument('--subject',required=True);r.add_argument('--effective',required=True,type=int);r.add_argument('--recorded',required=True,type=int);r.add_argument('--receipt')
    v=sub.add_parser('verify');v.add_argument('receipt');v.add_argument('--head',required=True);v.add_argument('--input')
    a=parser.parse_args()
    try:
        if a.command=='replay':
            out=replay(read(a.input),a.subject,a.effective,a.recorded)
            data=canonical(out)+b'\n'
            if a.receipt:write_new(a.receipt,data)
        else:
            data=canonical(verify(read(a.receipt),a.head,read(a.input) if a.input else None))+b'\n'
        sys.stdout.buffer.write(data)
        return 0
    except (OSError,ValueError,TypeError,RecursionError) as e:
        print(f'comptext-delta: {e}',file=sys.stderr)
        return 2
if __name__=='__main__':raise SystemExit(main())
