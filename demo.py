# demo.py - two nodes report energy, three later transactions confirm the reports, tokens are minted.
from core.node import Node
from core.tangle import Tangle
from tokens.engine import TokenEngine


def main():
    tangle = Tangle()
    engine = TokenEngine(tangle)
    genesis = Tangle.GENESIS_HASH

    reports = [
        Node("solar").create_energy_transaction(50, "solar_panel", genesis, genesis),
        Node("wind").create_energy_transaction(30, "wind_turbine", genesis, genesis),
    ]
    for tx in reports:
        tangle.add_transaction(tx)
        print(f"Report from {tx.node_id}: {tx.get_energy_kwh():g} kWh, transaction {tx.hash[:8]}")

    print(f"Minted before confirmation: {len(engine.process_confirmed_transactions())}")

    # A report counts as confirmed once three later transactions name it as a parent.
    for n in range(3):
        peer = Node(f"peer_{n}")
        tangle.add_transaction(peer.create_energy_transaction(1, "hydro_plant", reports[0].hash, reports[1].hash))

    for minted in engine.process_confirmed_transactions():
        print(f"{minted['node']}: {minted['tokens']:g} tokens for {minted['kwh']:g} kWh")

    stats = tangle.get_stats()
    print(f"Transactions {stats['total_transactions']}, confirmed {stats['confirmed_transactions']}, "
          f"tips {stats['tips']}, nodes {stats['nodes']}")


if __name__ == "__main__":
    main()
