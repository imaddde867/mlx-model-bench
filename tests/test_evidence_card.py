import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evidence_card
import gates
import registry

CFG = registry.get_model("minicpm5-2b")
CKPT = CFG.checkpoint("mlx-4bit")


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc))


class EvidenceCardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.res = Path(self.tmp.name)
        sha = "a" * 64
        self.prov = {"hf_repo": CKPT.hf_repo, "revision": "deadbeef" * 5, "verified": True,
                     "files": [{"file": "model.safetensors", "expected_sha256": sha, "local_sha256": sha}]}
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}-provenance.json", self.prov)
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}.json",
              {"ok": True, "sanity": True, "deterministic": True,
               "weights_fingerprint": gates.fingerprint(self.prov), "template_kwargs": CFG.template_kwargs})

    def tearDown(self):
        self.tmp.cleanup()

    def sessions(self, n, caveats, name="study"):
        study = self.res / "replicated" / name
        write(study / "REPLICATED_STUDY.md", {})
        for i in range(n):
            s = study / "sessions" / f"b{i}"
            write(s / "session.json", {"model_id": CFG.id, "status": "completed",
                                       "observed": {"caveats": ["swap"] if caveats else []}})
            (s / "raw" / CFG.id / f"{CKPT.tag}-inproc").mkdir(parents=True)

    def statuses(self):
        return [status for _, status, _ in evidence_card.card(CFG, CKPT, self.res)]

    def test_identity_and_p0_met_without_sessions(self):
        self.assertEqual(self.statuses()[:3], ["met", "met", "not met"])

    def test_sha_mismatch_fails_identity_and_blocks_above(self):
        self.prov["files"][0]["local_sha256"] = "b" * 64
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}-provenance.json", self.prov)
        self.assertEqual(set(self.statuses()), {"not met"})

    def test_stale_p0_fingerprint_fails(self):
        row = json.loads((self.res / CFG.id / "p0" / f"{CKPT.tag}.json").read_text())
        row["weights_fingerprint"] = "stale"
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}.json", row)
        self.assertEqual(self.statuses()[:2], ["met", "not met"])

    def test_flagged_sessions_are_partly_met(self):
        self.sessions(5, caveats=True)
        self.assertEqual(self.statuses()[2], "partly met")

    def test_clean_sessions_met_and_too_few_not_met(self):
        self.sessions(5, caveats=False)
        self.assertEqual(self.statuses()[2], "met")
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        self.res, saved = Path(other.name), self.res
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}-provenance.json", self.prov)
        write(self.res / CFG.id / "p0" / f"{CKPT.tag}.json",
              json.loads((saved / CFG.id / "p0" / f"{CKPT.tag}.json").read_text()))
        self.sessions(4, caveats=False)
        self.assertEqual(self.statuses()[2], "not met")

    def test_studies_never_pool(self):
        self.sessions(5, caveats=True, name="old")
        self.sessions(3, caveats=False, name="new")
        self.assertEqual(self.statuses()[2], "partly met")
        self.sessions(5, caveats=False, name="clean")
        self.assertEqual(self.statuses()[2], "met")
        self.assertIn("clean:", evidence_card.card(CFG, CKPT, self.res)[2][2])

    def test_unvalidated_agent_pilot_is_not_met(self):
        write(self.res / "p4-round1" / CFG.id / "p4" / f"{CKPT.tag}-results.json",
              {"status": "pilot_unvalidated"})
        rung = evidence_card.card(CFG, CKPT, self.res)[5]
        self.assertEqual(rung[1], "not met")
        self.assertIn("pilot_unvalidated", rung[2])

    def test_aob_pilot_is_reported_but_not_met(self):
        write(self.res / "aob-pilot-r2" / "summary.json", {"verdicts": {CFG.id: {
            "tool_agent_passes": 3, "tool_agent_runs": 9, "tool_agent_executed": 3,
            "baseline_passes": 0, "baseline_runs": 9}}})
        rung = evidence_card.card(CFG, CKPT, self.res)[5]
        self.assertEqual(rung[1], "not met")
        self.assertIn("tool agent 3/9", rung[2])
        self.assertIn("baseline 0/9", rung[2])

    def test_committed_evidence_matches_paper_table(self):
        rows = evidence_card.card(CFG, CKPT)
        self.assertEqual([s for _, s, _ in rows],
                         ["met", "met", "partly met", "not met", "not met", "not met", "not met"])


if __name__ == "__main__":
    unittest.main()
