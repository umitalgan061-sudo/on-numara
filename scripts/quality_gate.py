"""Release quality gate for the public snapshot. Exits non-zero on any failure."""
import datetime, json, pathlib, sys

REQUIRED = ('draws', 'verified', 'freq', 'prob', 'pool', 'coverage', 'research', 'model_gate', 'dataset_sha256',
            'stats', 'combinations', 'walk_forward', 'ai_lab', 'quality', 'experiments', 'release_version', 'generated_at')
VERIFIED = {'OFFICIAL_VERIFIED', 'CROSS_VERIFIED'}

def check(state):
    problems = []
    missing = [k for k in REQUIRED if k not in state]
    if missing:
        problems.append('missing keys: ' + ', '.join(missing)); return problems
    draws = state['draws']; days = [r['day'] for r in draws]
    if len(days) != len(set(days)): problems.append('duplicate draw dates')
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    if any(d > tomorrow for d in days): problems.append('future draw dates')
    for r in draws:
        if r['status'] != 'CONFLICTED' and r['numbers']:
            n = r['numbers']
            if len(n) != 22 or len(set(n)) != 22 or any(type(x) is not int or not 1 <= x <= 80 for x in n):
                problems.append('invalid numbers ' + r['day'])
        if r['status'] == 'CONFLICTED' and r['numbers']:
            problems.append('conflicted record shows numbers ' + r['day'])
    if state['verified'] != sum(r['status'] in VERIFIED for r in draws): problems.append('verified count mismatch')
    clean = sum(r['status'] != 'CONFLICTED' and bool(r['numbers']) for r in draws)
    if state['stats']['n'] != clean: problems.append('stats sample size mismatch')
    if abs(sum(state['prob']) - 1) > 1e-9: problems.append('probabilities do not sum to 1')
    lab = state['ai_lab']
    if lab['verified'] < 200 and lab['trained_models'] != 0: problems.append('model trained without enough verified data')
    if state['walk_forward']['scope'] != 'exploratory_unverified': problems.append('walk-forward scope label')
    if state['quality']['structural_invalid']: problems.append('structural quality failures')
    return problems

if __name__ == '__main__':
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public') / 'state.json'
    problems = check(json.loads(path.read_text(encoding='utf8')))
    if problems:
        print('Quality gate FAILED:\n- ' + '\n- '.join(problems)); sys.exit(1)
    print('Quality gate passed')
