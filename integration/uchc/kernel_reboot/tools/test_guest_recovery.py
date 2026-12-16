"""Exercise the denied-transition recovery loop when its output sinks disappear."""
import contextlib
import errno
import io
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import guest


class RecoveryTests(unittest.TestCase):
    def test_disconnected_console_and_unavailable_kernel_log(self):
        # A real EPIPE on each write, including the first liveness heartbeat.
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        console = io.TextIOWrapper(io.FileIO(write_fd, 'w'), write_through=True)
        failure = guest.TransitionFailure('reboot', errno.EPERM)

        class FinishedWaiting(Exception):
            pass

        with contextlib.ExitStack() as stack:
            stack.enter_context(console)
            stack.enter_context(contextlib.redirect_stdout(console))
            kernel_log = stack.enter_context(patch.object(os, 'open', side_effect=PermissionError()))
            emit = stack.enter_context(patch.object(guest, 'emit', wraps=guest.emit))
            stack.enter_context(patch.object(guest.signal, 'pthread_sigmask'))
            stack.enter_context(patch.object(os, 'waitpid', side_effect=ChildProcessError()))
            stack.enter_context(patch.object(guest.time, 'monotonic', side_effect=[0, 0, 1]))
            waits = stack.enter_context(patch.object(guest.signal, 'sigtimedwait',
                                                     side_effect=[None, FinishedWaiting]))
            with self.assertRaises(FinishedWaiting):
                guest.supervise_failure(failure)

        self.assertEqual([call.args[0] for call in emit.call_args_list],
                         ['transition_failed', 'pid1_alive'])
        self.assertEqual(kernel_log.call_count, 2)
        self.assertEqual([call.args[1] for call in waits.call_args_list], [1, 60])


if __name__ == '__main__':
    unittest.main()
