"""Operator interaction regressions through the public command prompt."""

import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from github_status import MAX_BYTES, RefuseRedirects
from spawn_trial import Call, Denied
from terminal import Panel, cell_rows


class TerminalTests(unittest.TestCase):
    def run_panel(self, *commands):
        return subprocess.run(
            [sys.executable, '-B', str(Path(__file__).with_name('terminal.py')), '--plain'],
            input='\n'.join(commands) + '\n', text=True, check=True,
            capture_output=True, timeout=5,
        ).stdout

    def test_direct_spawn_and_filtered_grandchild_reply(self):
        output = self.run_panel('help lookup', 'spawn', 'replies r2', 'quit')
        self.assertIn('lookup [word]', output)
        self.assertIn('r0/c1 -> r1 human spawn replied:', output)
        filtered = output.split('Showing r2.\n')[1]
        self.assertIn('r2/c3 model catalog-api replied: amber: 7', filtered)
        self.assertNotIn('r1/', filtered)

    def test_model_uses_same_spawn_and_operator_reclaims_control(self):
        output = self.run_panel('grant', 'delegate', 'revoke', 'delegate', 'lookup oak', 'quit')
        self.assertIn('r0/c1 -> r1 model spawn replied:', output)
        self.assertIn('r0/c5 model spawn denied: control revoked', output)
        self.assertIn('r0/c6 human catalog-api replied: oak: 7', output)

    def test_inspect_shows_arguments_outcome_and_lineage_for_one_call(self):
        output = self.run_panel('grant', 'delegate', 'inspect c2', 'inspect c3',
                                'revoke', 'delegate', 'inspect', 'quit')
        spawn, lookup = output.split('Inspecting c2.\n')[1].split('Inspecting c3.\n')
        self.assertIn('Call c2 | run r1 | depth 1', spawn)
        self.assertIn('Request: {"task": "look up", "allow": ["catalog-api"]}', spawn)
        self.assertIn('Child: r2\nReplied: amber: 7', spawn)
        self.assertIn('Lineage: r0 -> r1 -> r2', lookup)
        self.assertIn('Actor: model | Source: catalog-api\nRequest: {"query": "amber"}', lookup)
        self.assertIn('Inspecting c5.\n', lookup)
        self.assertIn('Denied: control revoked\nTrial closed.', lookup)

    def test_wide_input_wraps_without_losing_cells_or_combining_marks(self):
        text = '漢' * 20 + 'e\u0301'
        self.assertEqual(list(cell_rows(text, 29)), ['漢' * 14, '漢' * 6 + 'e\u0301'])
        self.assertEqual(next(cell_rows(reversed('lookup ' + '漢' * 20), 27))[::-1], '漢' * 13)

    @patch('github_status.build_opener')
    def test_live_status_uses_human_dispatch_and_grant_excludes_it(self, connect):
        panel = Panel(live_github=True)
        connect.assert_not_called()
        open_url = connect.return_value.open
        response = open_url.return_value.__enter__.return_value
        response.status = 200
        expected = dict(full_name='The-Interdependency/stack', default_branch='main',
                        archived=False, pushed_at='2026-12-01T00:00:00Z')
        response.read.return_value = json.dumps({**expected, 'extra': 'discard'}).encode()
        panel.command('github')
        handler, = connect.call_args.args
        self.assertIsInstance(handler, RefuseRedirects)
        self.assertIsNone(handler.redirect_request(None, None, 302, '', {}, 'https://example.com'))
        outgoing, = open_url.call_args.args
        self.assertEqual(outgoing.get_method(), 'GET')
        self.assertEqual(outgoing.full_url, 'https://api.github.com/repos/The-Interdependency/stack')
        self.assertEqual(open_url.call_args.kwargs, {'timeout': 4})
        response.read.assert_called_once_with(MAX_BYTES + 1)
        request, reply = panel.trial.events
        self.assertEqual((request['request'], request['call_id']), ({'query': 'stack'}, reply['call_id']))
        self.assertEqual((reply['run_id'], reply['actor'], reply['source'], reply['status']),
                         ('r0', 'human', 'github-api', 'replied'))
        self.assertEqual(expected, json.loads(reply['result']))
        panel.command('grant')
        with self.assertRaisesRegex(Denied, 'outside scope'):
            panel.model(Call('github-api', 'stack'))
        panel.command('delegate')
        self.assertEqual(panel.note, 'Read back amber: 7')
        connect.assert_called_once()

    @patch('github_status.build_opener')
    def test_default_offline_and_refusals_do_not_contact_unlisted_hosts(self, connect):
        panel = Panel()
        panel.command('github')
        self.assertNotIn('github-api', panel.trial.available)
        self.assertFalse(panel.trial.events)
        panel = Panel(live_github=True)
        panel.command('github https://example.com')
        self.assertEqual(panel.trial.events[-1]['status'], 'failed')
        connect.assert_not_called()

    @patch('github_status.build_opener')
    def test_http_failures_produce_correlated_receipts_and_operator_can_continue(self, connect):
        panel = Panel(live_github=True)
        open_url = connect.return_value.open
        response = open_url.return_value.__enter__.return_value
        for status, payload, message in ((302, b'', 'HTTP 302'), (403, b'', 'HTTP 403'),
                                         (200, b'?' * (MAX_BYTES + 1), '64 KiB'),
                                         (200, b'{', 'JSONDecodeError')):
            response.status = status
            response.read.return_value = payload
            open_url.side_effect = HTTPError('https://api.github.com/', status, '', {}, None) if status >= 300 else None
            panel.command('github a0')
            req, failure = panel.trial.events[-2:]
            self.assertEqual((req['call_id'], 'failed'), (failure['call_id'], failure['status']))
            self.assertIn(message, failure['reason'])
        open_url.side_effect = TimeoutError()
        panel.command('github skill-lib')
        self.assertIn('TimeoutError', panel.note)
        panel.command('lookup fern')
        self.assertEqual(panel.note, 'fern: 7')


if __name__ == '__main__':
    unittest.main()
