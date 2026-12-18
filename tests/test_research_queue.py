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
