"""Model registry and training gate for the AI laboratory.

Models are only trained on draws with OFFICIAL_VERIFIED or CROSS_VERIFIED status, split
chronologically 60/20/20 into train, validation and final test. Hyperparameters may only
be chosen on the validation part; the final test is read once. While the gate is closed,
no model is trained and the registry reports why. Heavy libraries (XGBoost, LightGBM,
PyTorch) are not dependencies of this project and are reported as unavailable instead of
being imitated.
"""
import importlib.util, math, random
from stats_engine import N, P, clean_rows
from research_integrity import VERIFIED, model_gate

VERSION = 'ai-lab-v1'
REGISTRY = [
    dict(id='uniform', name='Düzgün referans', family='Referans', library=None, implemented=True),
    dict(id='frequency', name='Frekans (Beta düzeltmeli)', family='İstatistiksel', library=None, implemented=True),
    dict(id='recency', name='Yakınlık ağırlıklı frekans', family='İstatistiksel', library=None, implemented=True),
    dict(id='logistic', name='Lojistik regresyon (saf Python)', family='Doğrusal model', library=None, implemented=True),
    dict(id='random_forest', name='Random Forest', family='Ağaç topluluğu', library='sklearn', implemented=False),
    dict(id='gradient_boosting', name='Gradient Boosting', family='Ağaç topluluğu', library='sklearn', implemented=False),
    dict(id='xgboost', name='XGBoost', family='Ağaç topluluğu', library='xgboost', implemented=False),
    dict(id='lightgbm', name='LightGBM', family='Ağaç topluluğu', library='lightgbm', implemented=False),
    dict(id='lstm', name='LSTM', family='Derin öğrenme', library='torch', implemented=False),
    dict(id='gru', name='GRU', family='Derin öğrenme', library='torch', implemented=False),
    dict(id='transformer', name='Transformer', family='Derin öğrenme', library='torch', implemented=False),
    dict(id='ensemble', name='Topluluk (ensemble)', family='Birleşik', library=None, implemented=False),
]

def features(train, number):
    """Leakage-safe features for one number from past draws only."""
    n = len(train)
    last10 = sum(number in r['numbers'] for r in train[-10:]) / max(1, min(10, n))
    last50 = sum(number in r['numbers'] for r in train[-50:]) / max(1, min(50, n))
    gap = next((i for i, r in enumerate(reversed(train)) if number in r['numbers']), n)
    return [1.0, last10 - P, last50 - P, min(gap, 30) / 30.0]

class Logistic:
    """Small L2-regularised logistic regression trained with deterministic SGD."""
    def __init__(self, lr=0.05, epochs=5, l2=1e-3, seed=20261220):
        self.lr, self.epochs, self.l2, self.seed = lr, epochs, l2, seed
        self.w = None
    def fit(self, X, y):
        rng = random.Random(self.seed); self.w = [math.log(P / (1 - P)), 0.0, 0.0, 0.0]
        idx = list(range(len(X)))
        for _ in range(self.epochs):
            rng.shuffle(idx)
            for i in idx:
                z = sum(a * b for a, b in zip(self.w, X[i])); p = 1 / (1 + math.exp(-max(-30, min(30, z))))
                g = p - y[i]
                self.w = [w - self.lr * (g * x + self.l2 * w) for w, x in zip(self.w, X[i])]
        return self
    def predict(self, x):
        z = sum(a * b for a, b in zip(self.w, x)); return 1 / (1 + math.exp(-max(-30, min(30, z))))

def logistic_method(min_history=50):
    """Walk-forward method: fit on rows before the target only, then score the target."""
    def method(train):
        if len(train) < min_history:
            return [P] * N
        X, y = [], []
        start = max(10, len(train) - 60)
        for j in range(start, len(train)):
            past = train[:j]
            for num in range(1, N + 1):
                X.append(features(past, num)); y.append(1 if num in train[j]['numbers'] else 0)
        model = Logistic().fit(X, y)
        return [model.predict(features(train, num)) for num in range(1, N + 1)]
    return method

def library_available(name):
    return name is None or importlib.util.find_spec(name) is not None

def lab_state(rows):
    gate = model_gate(rows)
    verified = sorted((r for r in rows if r['status'] in VERIFIED), key=lambda r: r['day'])
    open_gate = gate['status'] != 'BLOCKED_INSUFFICIENT_VERIFIED_DATA'
    models = []
    for m in REGISTRY:
        available = library_available(m['library'])
        if not m['implemented']:
            status = 'NOT_IMPLEMENTED' if available else 'LIBRARY_NOT_INSTALLED'
        elif not open_gate:
            status = 'GATE_CLOSED'
        else:
            status = 'REVIEW_REQUIRED'
        models.append(dict(m, library_available=available, status=status, trained=False,
                           train=gate['train'], validation=gate['validation'], final_test=gate['final_test'],
                           features=['son 10 çekiliş oranı', 'son 50 çekiliş oranı', 'son görülmeden bu yana çekiliş'] if m['id'] == 'logistic' else
                           (['geçmiş görülme sayıları'] if m['id'] in ('frequency', 'recency') else []),
                           seed=20261220 if m['id'] == 'logistic' else None))
    return dict(version=VERSION, verified=len(verified), gate=gate, models=models, trained_models=0,
                policy='Models train only on verified draws with a chronological 60/20/20 split; the final test is used once. '
                       'A model that does not beat the uniform reference after correction is not presented as successful.')
