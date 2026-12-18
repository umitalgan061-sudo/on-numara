import tempfile
import unittest
from research_queue import run

class ResearchQueueTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as root:
            seen = []
            def recover(year, output):
                seen.append(year)
                return dict(months_collected=12, months_attempted=12, collected=50)
            run(root, recover=recover)
            state = run(root, recover=recover)
            self.assertEqual(seen, [2003, 2004])
            self.assertEqual(state['years']['2003']['status'], 'COLLECTED')

    def test_failure_does_not_starve_other_years(self):
        with tempfile.TemporaryDirectory() as root:
            def recover(year, output):
                raise OSError('offline')
            run(root, recover=recover)
            state = run(root, recover=recover)
            self.assertEqual(state['years']['2003']['attempts'], 1)
            self.assertEqual(state['years']['2004']['status'], 'FAILED')

    def test_lock_blocks_concurrent_writer(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            def recover(*args):
                with self.assertRaises(OSError):
                    run(root, recover=lambda *args: self.fail('unexpected recovery'))
                return dict(months_collected=12, months_attempted=12, collected=50)
            run(root, recover=recover)

    def test_stale_lock_file_is_not_a_lock(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            (Path(root)/'queue.lock').touch()
            state = run(root, recover=lambda *args: dict(months_collected=12, months_attempted=12, collected=50))
            self.assertEqual(state['years']['2003']['status'], 'COLLECTED')

    def test_interrupted_task(self):
        import json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'queue.json'
            path.write_text(json.dumps({'schema': 1, 'years': {'2003': {'status': 'RUNNING', 'attempts': 1}}}))
            state = run(root, recover=lambda *args: dict(months_collected=12, months_attempted=12, collected=50))
            self.assertEqual(state['years']['2003']['status'], 'COLLECTED')
            self.assertEqual(state['years']['2003']['attempts'], 1)

    def test_process_death_releases_lock(self):
        import subprocess
        import sys
        from pathlib import Path
        import time
        with tempfile.TemporaryDirectory() as root:
            marker = Path(root)/'ready'
            code = ("from research_queue import run\n"
                    "from pathlib import Path\n"
                    "import sys, time\n"
                    "def recover(*args):\n"
                    "    Path(sys.argv[1], 'ready').touch()\n"
                    "    time.sleep(60)\n"
                    "run(sys.argv[1], recover=recover)\n")
            child = subprocess.Popen([sys.executable, '-c', code, root])
            try:
                deadline = time.monotonic() + 15
                while not marker.exists() and child.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertTrue(marker.exists())
                with self.assertRaises(OSError):
                    run(root, recover=lambda *args: self.fail('unexpected recovery'))
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=10)
            state = run(root, recover=lambda *args: dict(months_collected=12, months_attempted=12, collected=50))
            self.assertEqual(state['years']['2003']['status'], 'COLLECTED')
            self.assertEqual(state['years']['2003']['attempts'], 1)

    def test_monthly_resume_and_source_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            seen = []
            def recover(year, output, month_only):
                seen.append((year, month_only))
                return {'months': [{'status': 'COLLECTED'}], 'collected': 4}
            run(root, recover=recover, monthly=True)
            state = run(root, recover=recover, monthly=True)
            self.assertEqual(seen, [(2003, 1), (2003, 2)])
            self.assertEqual(state['tasks']['2013-01']['status'], 'BLOCKED')
            self.assertEqual(state['tasks']['2003-01']['status'], 'COLLECTED')

    def test_monthly_failure_backoff(self):
        with tempfile.TemporaryDirectory() as root:
            def recover(*args, **kwargs):
                raise OSError('offline')
            state = run(root, recover=recover, monthly=True)
            self.assertEqual(state['tasks']['2003-01']['status'], 'FAILED')
            self.assertIn('next_at', state['tasks']['2003-01'])
