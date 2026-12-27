import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import cli
from orchestration.coordinator import Coordinator


class CliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state_file = Path(tmp.name) / "atlas_state.json"
        self.at_exit = []
        for patcher in (
            mock.patch.object(Coordinator, "STATE_FILE", str(self.state_file)),
            mock.patch.object(cli.atexit, "register", self.at_exit.append),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def start(self):
        with redirect_stdout(io.StringIO()):
            return cli.AtlasCLI()

    def run_line(self, shell, line):
        with redirect_stdout(io.StringIO()):
            return shell.onecmd(line)

    def test_cleared_state_stays_cleared_after_quit_and_restart(self):
        shell = self.start()
        for line in ("create_node a", "submit_energy 50 solar_1", "clear_state"):
            self.run_line(shell, line)
        self.assertTrue(self.run_line(shell, "quit"))
        for save in self.at_exit:
            save()
        restarted = self.start()
        self.assertEqual(restarted.coordinator.nodes, {})
        self.assertEqual(restarted.coordinator.dag.transactions, {})
        self.assertIsNone(restarted.current_node)

    def test_work_after_clear_state_is_saved_at_exit(self):
        shell = self.start()
        for line in ("create_node a", "clear_state"):
            self.run_line(shell, line)
        shell.coordinator.register_node("b")
        for save in self.at_exit:
            save()
        self.assertEqual(list(self.start().coordinator.nodes), ["b"])

    def test_end_of_input_ends_the_shell(self):
        # cmd.Cmd passes the line "EOF" when input ends (Ctrl+D, end of a pipe).
        # Without a stop value it asks again and gets "EOF" again, forever.
        shell = self.start()
        self.assertTrue(self.run_line(shell, "EOF"))
        self.assertTrue(self.state_file.exists())


if __name__ == "__main__":
    unittest.main()
