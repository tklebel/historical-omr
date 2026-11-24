"""Cap onnxruntime threads for a process on a shared machine (Manager 2026-11-24: one homr process opened 395-581 threads and inflated the load average).
Put this directory first on PYTHONPATH. Every onnxruntime.InferenceSession built without its own SessionOptions gets intra_op_num_threads = ORT_THREADS (default 4)
and inter_op_num_threads = 1; sessions given their own options keep them unless those leave intra_op_num_threads at 0 (the 'use all cores' default)."""
import os
try:
    import onnxruntime as ort
except Exception:
    ort = None
if ort is not None:
    _N = int(os.environ.get("ORT_THREADS", "4"))
    _orig = ort.InferenceSession.__init__
    def _init(self, path_or_bytes, sess_options=None, *a, **k):
        if sess_options is None:
            sess_options = ort.SessionOptions()
        if sess_options.intra_op_num_threads == 0:
            sess_options.intra_op_num_threads = _N
        if sess_options.inter_op_num_threads == 0:
            sess_options.inter_op_num_threads = 1
        _orig(self, path_or_bytes, sess_options, *a, **k)
    ort.InferenceSession.__init__ = _init
