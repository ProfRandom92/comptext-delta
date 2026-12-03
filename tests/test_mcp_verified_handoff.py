"""Verify the actual local MCP transport against the strict receiver."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_mcp_stdio import ROOT, handshake, request

FIXTURE = ROOT / "examples" / "museum.json"
ANCHOR = "c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
SUBJECT = "museum:meteorite"
NAME = "verified_handoff"


class TestVerifiedHandoffMcp(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.packet = Path(directory.name) / "packet.json"
        sent = subprocess.run(
            [sys.executable,"-B","-m","comptext_delta.handoff",str(FIXTURE),
             "--subject",SUBJECT,"--effective","13","--through","7"],
            capture_output=True,check=True,timeout=10,cwd=ROOT)
        self.packet.write_bytes(sent.stdout)

    def serve(self, frames, *, anchor=ANCHOR, subject=SUBJECT, through="7", extra=()):
        return subprocess.run(
            [sys.executable,"-B","-m","comptext_delta.mcp_stdio",
             "--scoped-packet",str(self.packet),"--origin-source",str(FIXTURE),
             "--origin-head",anchor,"--subject",subject,"--effective","13",
             "--through",through,*extra],input=frames,capture_output=True,timeout=10,cwd=ROOT)

    def test_read_only_tool_matches_receiver_at_two_knowledge_cutoffs(self):
        original=self.packet.read_bytes()
        p=self.serve(handshake()+request("tools/list",2)+
                     request("tools/call",3,name=NAME,arguments={"recorded":4})+
                     request("tools/call",4,name=NAME,arguments={"recorded":7}))
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stderr,b"")
        _,listed,*replies=map(json.loads,p.stdout.splitlines())
        tool,=listed["result"]["tools"]
        self.assertEqual(tool["name"],NAME)
        self.assertEqual(set(tool["inputSchema"]["properties"]),{"recorded"})
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        for day,response,expected in zip((4,7),replies,("gallery-service","standard-hours")):
            cli=subprocess.run(
                [sys.executable,"-B","-c","from comptext_delta.receive import decision_main; "
                 "raise SystemExit(decision_main())",str(self.packet),"--subject",SUBJECT,
                 "--effective","13","--recorded",str(day),"--origin-source",str(FIXTURE),
                 "--origin-head",ANCHOR],capture_output=True,check=True,timeout=10,cwd=ROOT)
            out=response["result"]
            self.assertEqual(out["content"][0]["text"].encode("ascii"),cli.stdout.strip())
            self.assertEqual(out["structuredContent"],json.loads(cli.stdout))
            self.assertIs(out["structuredContent"]["origin_verified"],True)
            self.assertEqual(out["structuredContent"]["receipt"]["result"]["witness"],expected)
        self.assertEqual(self.packet.read_bytes(),original)

    def test_rejects_scope_or_anchor_override_and_continues_session(self):
        bad=[{"recorded":8},{"recorded":True},{"recorded":7,"subject":"museum:ceramics"},
             {"recorded":7,"effective":16},{"recorded":7,"origin_source":"outside.json"},
             {"recorded":7,"origin_head":"0"*64},{"recorded":7,"packet":{}}]
        p=self.serve(handshake()+b"".join(request("tools/call",i,name=NAME,arguments=args)
                       for i,args in enumerate(bad,2))+
                     request("tools/call",20,name=NAME,arguments={"recorded":7}))
        self.assertEqual(p.returncode,0,p.stderr)
        _,*errors,success=map(json.loads,p.stdout.splitlines())
        self.assertEqual(len(errors),len(bad))
        for err in errors:
            self.assertTrue(err["result"]["isError"])
            self.assertNotIn("structuredContent",err["result"])
        self.assertTrue(success["result"]["structuredContent"]["origin_verified"])

    def test_fail_closed_before_handshake_on_wrong_source_scope_and_packet(self):
        for kwargs in ({"anchor":"0"*64},{"subject":"museum:ceramics"},{"through":"6"},
                       {"extra":("--event-version","v2")},{"extra":("--fixture",str(FIXTURE))}):
            with self.subTest(kwargs=kwargs):
                p=self.serve(handshake(),**kwargs)
                self.assertEqual(p.returncode,2)
                self.assertEqual(p.stdout,b"")
        packet=json.loads(self.packet.read_bytes())
        packet["data"]["events"]=[r for r in packet["data"]["events"]
                                    if r["id"] not in ("gallery-service","cancel-service")]
        self.packet.write_text(json.dumps(packet),encoding="ascii")
        omitted=self.serve(handshake())
        self.assertEqual(omitted.returncode,2)
        self.assertEqual(omitted.stdout,b"")
