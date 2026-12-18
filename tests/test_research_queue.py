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
