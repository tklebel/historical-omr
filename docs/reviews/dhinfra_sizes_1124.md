# Package sizes for the DHinfra smoke test (measured on artemis 2026-11-24 with du on .venv-gpu, CPU only, nothing installed or run)
Full .venv-gpu: 5.1 GB, 94 packages. Largest: nvidia CUDA libraries 2,707 MB (cu13 1,728; cudnn 471; cusparselt 223; nccl 209), torch 1,136 MB, triton 640 MB, scipy 87, opencv headless libs 81 + cv2 72, wandb 59, transformers 55, sympy 42, numpy 34, skimage 30.
The trimmed list (ops/dhinfra/requirements-smoke.txt, 13 packages plus their dependencies) removes only small items (peft 7 MB, sympy-level extras, others): expected size still about 4.8 GB, because the CUDA libraries and torch are the weight. That is not measured; a real size needs an install into a scratch folder (about 4 GB download, storage is at 83%), not done.
Consequence for the 10 GiB Test workspace and 10 GiB home: a venv of about 4.8 GB leaves about 5 GB for code, 8,000 synthetic lines and logs. It fits, with little room. If the cluster provides a torch module or an Apptainer image with CUDA torch, use that and install only transformers 4.49.0, opencv, skimage, loguru into a small overlay (about 300 MB): unknown, needs console docs. W&B is installed because smt_model imports it; the run uses --no-wandb.
Apptainer recipe: not written, since container support and the allowed base images are unknown (question 2 below).

## Questions for the console docs (the laptop session reads them via the Manager)
1. Do compute nodes have internet (PyPI, download.pytorch.org, huggingface.co)? If not, is there a mirror or shared wheel folder?
2. Containers: is Apptainer allowed, are there ready CUDA/PyTorch images (paths), may we pull from a registry or must we upload a .sif?
3. Data path: exact writable path (/mnt/nfs/projects/<slug>), is the venv counted in the 10 GiB workspace, is there a scratch space on the node (fast NVMe), is the home 10 GiB separate?
4. Partition names and the --time maximum for a Test project; is a --time above the remaining CT refused at submit?
5. Is a shared module or conda/torch install provided (module avail)?
