"""Offline. No real containers, application credentials, jobs or media."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import media_clean as m


class DownloadTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(tmp)/'volume'
        self.other = Path(tmp)/'outside'
        self.other.write_text('preserve')
        self.enterContext(patch.object(m, 'ROOT', self.root))
        for p in m.FOLDERS:
            (self.root/p).mkdir(parents=True)
        self.folder = self.root/'complete/tv/test'
        self.folder.mkdir()
        self.file = self.folder/'episode'
        self.file.write_bytes(b'example')
        self.enterContext(patch.object(m, 'expected_disk'))
        self.enterContext(patch.object(m, 'sab_query', return_value={'slots': []}))
        self.stop_result = self.enterContext(patch.object(m, 'stopped_cleanly'))
        self.state = 'running'
        self.calls = []
        self.enterContext(patch.object(m, 'command', self.command))
        self.enterContext(patch.object(m, 'sab', lambda: (self.state, 'test')))
        self.arr = self.enterContext(patch.object(m, 'import_idle'))
        self.sab = self.enterContext(patch.object(m, 'sab_idle'))
        self.out = self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def command(self, *args):
        self.assertEqual(args[0], 'docker')
        self.assertEqual(args[-1], 'test')
        self.calls.append(args[1])
        self.state = {'stop': 'exited', 'start': 'running'}[args[1]]

    def test_missing_folder(self):
        (self.root/'incomplete').rmdir()
        with self.assertRaises(FileNotFoundError):
            m.downloads()
        self.assertFalse(self.calls)

    def test_symlink_escape(self):
        (self.root/'incomplete/escape').symlink_to(self.other)
        with self.assertRaises(m.Refusal):
            m.downloads()
        self.assertEqual(self.other.read_text(), 'preserve')
        self.assertFalse(self.calls)

    def test_preview_including_yes(self):
        for args in ([], ['--yes'], ['--dry-run','--apply','--yes']):
            with patch.object(m.sys,'argv',['tool',*args]), patch.object(m.socket, 'gethostname', return_value='docker'):
                m.main()
        self.assertEqual(self.file.read_bytes(), b'example')
        self.assertFalse(self.calls)

    def test_apply_restores_service(self):
        m.clean(m.downloads())
        self.assertEqual(self.calls, ['stop','start'])
        self.assertTrue(self.file.parent.parent.exists())
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.other.read_text(), 'preserve')
        self.assertIn('removals: 1', self.out.getvalue())

    def test_stopped_is_unchanged(self):
        self.state = 'exited'
        with self.assertRaises(m.Refusal):
            m.clean(m.downloads())
        self.assertEqual(self.state,'exited')
        self.assertFalse(self.calls)

    def test_busy(self):
        self.sab.side_effect = m.Refusal('busy')
        with self.assertRaises(m.Refusal):
            m.clean(m.downloads())
        self.assertFalse(self.calls)

    def test_job_arrives_during_walk(self):
        plan = m.downloads()
        def scan():
            self.sab.side_effect = m.Refusal("new job")
            return plan
        with patch.object(m, 'downloads', scan), self.assertRaises(m.Refusal):
            m.clean(plan)
        self.assertTrue(self.file.exists())
        self.assertFalse(self.calls)

    def test_new_pending_import(self):
        self.arr.side_effect = [None, m.Refusal('new job')]
        with self.assertRaises(m.Refusal):
            m.clean(m.downloads())
        self.assertTrue(self.file.exists())
        self.assertEqual(self.calls, ['stop','start'])

    def test_forced_stop_prevents_cleanup(self):
        self.stop_result.side_effect = m.Refusal('unclean')
        with self.assertRaises(m.Refusal):
            m.clean(m.downloads())
        self.assertTrue(self.file.exists())
        self.assertEqual(self.calls, ['stop', 'start'])

    def test_output_error_after_recovery(self):
        with patch('builtins.print', side_effect=BrokenPipeError()), self.assertRaises(BrokenPipeError):
            m.clean(m.downloads())
        self.assertEqual(self.calls, ['stop','start'])

    def test_delayed_stop(self):
        with patch.object(m.time, 'sleep') as sleep, patch.object(m, 'sab', side_effect=[
              ('running','test'), ('exited','test'), ('running','test')]):
            m.restore_sab('test', True)
        sleep.assert_called_once()
        self.assertEqual(self.calls, ['start'])

    def test_short_flags_are_invalid(self):
        with patch.object(m.sys,'argv',['tool', '--a', '--y']), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            m.main()
        self.assertFalse(self.calls)

    def test_failed_removal(self):
        with patch.object(m.os,'unlink',side_effect=OSError), self.assertRaises(OSError):
            m.clean(m.downloads())
        self.assertEqual(self.calls, ['stop','start'])
        self.assertTrue(self.file.exists())
        self.assertIn('removals: 0', self.out.getvalue())

    def test_stop_timeout(self):
        def timeout(*args):
            self.command(*args)
            if args[1] == 'stop':
                raise subprocess.TimeoutExpired('stop',90)
        with patch.object(m,'command',timeout), self.assertRaises(subprocess.TimeoutExpired):
            m.clean(m.downloads())
        self.assertTrue(self.file.exists())
        self.assertEqual(self.calls, ['stop','start'])

    def test_replacement_after_preview(self):
        plan = m.downloads()
        self.file.unlink()
        self.file.write_bytes(b'other')
        with self.assertRaises(m.Refusal):
            m.clean(plan)
        self.assertEqual(self.file.read_bytes(), b'other')
        self.assertFalse(self.calls)


class Jobs(unittest.TestCase):
    def test_history_or_unknown(self):
        q = dict(slots=[], status='Idle', noofslots_total=0, paused=False)
        for history in [{},dict(noofslots=1,slots=[]),dict(noofslots=1,slots=[{'status':'Moving'}])]:
            with self.assertRaises((m.Refusal, KeyError)):
                m.validate_jobs(q, history)

    def test_pending_import_even_on_whisparr(self):
        def response(app, route):
            if route == 'command':
                return []
            return {'totalRecords': int(app=='whisparr'), 'records':[]}
        with patch.object(m,'arr',response), self.assertRaises(m.Refusal):
            m.import_idle()

    def test_active_command(self):
        with patch.object(m,'arr', side_effect=[dict(totalRecords=0,records=[]),[dict(status='started')]]), self.assertRaises(m.Refusal):
            m.import_idle()


if __name__ == '__main__':
    unittest.main()
