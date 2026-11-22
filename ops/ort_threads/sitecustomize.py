"""Caps onnxruntime's thread pool (default: one thread per physical core of the machine, ignoring taskset: 192 spinning threads per process on artemis).
Used through PYTHONPATH by ops/t37_run.sh. ORT_INTRA (default 4) is the intra-op thread count; a caller that passes its own SessionOptions is left alone."""
import os
try:
    import onnxruntime as ort
    _init = ort.InferenceSession.__init__
    def __init__(self, path_or_bytes, sess_options=None, *a, **k):
        if sess_options is None:
            sess_options = ort.SessionOptions()
            sess_options.intra_op_num_threads = int(os.environ.get("ORT_INTRA", "4"))
            sess_options.inter_op_num_threads = 1
        _init(self, path_or_bytes, sess_options, *a, **k)
    ort.InferenceSession.__init__ = __init__
except ImportError:
    pass
