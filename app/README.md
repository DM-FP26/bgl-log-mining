# Aplikasi demo (Streamlit)

Berjalan di CPU, tanpa internet saat dipakai, hanya memakai berkas yang ada di repositori.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
python scripts/s08_app_selftest.py
streamlit run app/streamlit_app.py
```

Buka `http://localhost:8501`. Jika versi pustaka baru menimbulkan masalah, pasang versi di `requirements.lock.txt`
(baris `torch==...+cpu` butuh `--extra-index-url https://download.pytorch.org/whl/cpu`).

`artifacts/demo_samples.json` dibuat ulang dengan `python scripts/s08_build_demo.py --force`
(butuh `data/raw/BGL.log`). Nama anggota tim diisi di `app.team` pada `configs/default.yaml`.
