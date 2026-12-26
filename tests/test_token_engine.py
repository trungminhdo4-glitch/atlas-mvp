import os
import subprocess
import sys
import unittest

from core.node import Node
from core.tangle import Tangle
from core.transaction import Transaction
from orchestration.coordinator import Coordinator
from tokens.engine import TokenEngine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def confirmed(amount):
    """One energy report with three later transactions that name it as a parent."""
    tangle = Tangle()
    report = Node("solar").create_energy_transaction(amount, "solar_panel", tangle.GENESIS_HASH, tangle.GENESIS_HASH)
    tangle.add_transaction(report)
    for n in range(3):
        tangle.add_transaction(Node(f"peer{n}").create_energy_transaction(1, "peer", report.hash, tangle.GENESIS_HASH))
    return tangle


class TokenEngineTest(unittest.TestCase):
    def test_confirmed_report_is_minted_once(self):
        engine = TokenEngine(confirmed(50))
        minted = engine.process_confirmed_transactions()
        self.assertEqual([(m["node"], m["kwh"], m["tokens"]) for m in minted], [("solar", 50, 500)])
        self.assertEqual(engine.process_confirmed_transactions(), [])
        self.assertEqual(engine.get_all_balances(), {"solar": 500})

    def test_unusable_amounts_mint_nothing(self):
        for amount in (-5, 0, "abc", None, float("nan"), float("inf")):
            with self.subTest(amount=amount):
                engine = TokenEngine(confirmed(amount))
                self.assertEqual(engine.process_confirmed_transactions(), [])
                self.assertEqual(engine.get_all_balances(), {})

    def test_malformed_record_does_not_stop_the_mint_pass(self):
        good = {"type": "energy_contribution", "amount_kwh": 50, "source_id": "solar_panel"}
        cases = [(None, "a"), (["x"], "a"), ("text", "a"), ({**good, "amount_kwh": 10**400}, "a"), (good, ["a"])]
        for payload, node in cases:
            for name in ("engine", "coordinator"):
                with self.subTest(payload=str(payload)[:40], node=node, name=name):
                    if name == "engine":
                        graph = Tangle()
                        mint = TokenEngine(graph).process_confirmed_transactions
                    else:
                        coordinator = Coordinator()
                        graph, mint = coordinator.dag, coordinator.process_minting
                    genesis = graph.GENESIS_HASH
                    reports = [Transaction(payload, genesis, genesis, node), Transaction(good, genesis, genesis, "solar")]
                    for tx in reports:
                        graph.add_transaction(tx)
                    for n in range(3):
                        graph.add_transaction(Transaction({"n": n}, reports[0].hash, reports[1].hash, "peer"))
                    self.assertEqual(len(mint()), 1)

    def test_demo_runs_and_mints(self):
        run = subprocess.run([sys.executable, "demo.py"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("solar: 500 tokens", run.stdout)


if __name__ == "__main__":
    unittest.main()
