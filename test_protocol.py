"""Check both the message content and the order of the measured schedule."""
import unittest

from tools import protocol


class ProtocolTests(unittest.TestCase):
    def test_request_or_order_changes_break_the_manifest(self):
        plan = list(protocol.p1())
        baseline = protocol.fingerprint(plan)
        self.assertEqual(baseline["attempts"], 1872)
        self.assertNotEqual(baseline, protocol.fingerprint(reversed(plan)))
        self.assertNotEqual(baseline, protocol.fingerprint(plan[:-1]))
        plan[0][3][1]["content"] = "changed question"
        self.assertNotEqual(baseline, protocol.fingerprint(plan))

    def test_frozen_run(self):
        protocol.verify("premises", protocol.p1())
        protocol.verify("absence", protocol.p2())

    def test_notice_is_part_of_frozen_sequence(self):
        plan = list(protocol.p2())
        baseline = protocol.fingerprint(plan)
        self.assertEqual(baseline["attempts"], 1728)
        row = next(entry for entry in plan if entry[1] == "complete")
        system = row[3][0]
        system["content"] = system["content"].replace(protocol.absence.NOTICE, "")
        self.assertNotEqual(baseline, protocol.fingerprint(plan))


if __name__ == "__main__":
    unittest.main()
