set -e
export UV_LINK_MODE=copy
export UV_CACHE_DIR=/marimo/chipsim_boltz_t23/uvcache
export HF_HOME=/marimo/chipsim_boltz_t23/hf
mkdir -p /marimo/chipsim_boltz_t23
cd /marimo/chipsim_boltz_t23
echo "[$(date -u +%H:%M:%S)] creating venv py3.12"
uv venv --python 3.12 /marimo/chipsim_boltz_t23/venv
echo "[$(date -u +%H:%M:%S)] installing boltz (+cuda torch)"
uv pip install --python /marimo/chipsim_boltz_t23/venv/bin/python boltz
echo "[$(date -u +%H:%M:%S)] versions:"
/marimo/chipsim_boltz_t23/venv/bin/python -c "import boltz,sys; print('boltz',getattr(boltz,'__version__','?')); import torch; print('torch',torch.__version__,'cuda',torch.cuda.is_available(),torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
echo "SETUP_DONE_OK"
