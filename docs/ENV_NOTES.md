# Environment Notes (`docs/ENV_NOTES.md`)

- **OS:** Windows 11 (amd64)
- **Python:** 3.13.1 (via `py -3.13 -m venv .venv`)
- **Packages (`requirements.txt`):** All pinned versions in `requirements.txt` installed cleanly with no substitutions:
  - `numpy==2.5.3`
  - `torch==2.15.0`
  - `pyserial==3.5`
  - `fastapi==0.162.2`
  - `uvicorn==0.54.0`
  - `requests==2.34.2`
  - `matplotlib==3.11.2`
  - `pydantic==2.13.5`
  - `jupyter` (installed `1.1.1`)

## Assignment 1 Separate Virtual Environment (`assignments/a1/.venv`)
- **Python:** 3.13.1 (separate venv because A1 uses the PyTorch CPU wheel index and newer unpinned packages).
- **Installed key packages (`assignments/a1/requirements.txt`):**
  - `torch==2.16.0+cpu`
  - `numpy==2.5.5`
  - `pandas==3.1.2`
  - `scikit-learn==1.10.0`
  - `matplotlib==3.11.2`
  - `fastapi==0.168.3`
  - `uvicorn==0.58.0`
  - `pydantic==2.14.4`
  - `requests==2.34.2`
- **Known A1 limitation (not modified):** In `assignments/a1/app/main.py`, the `Reading` Pydantic model has no `Field(ge=..., le=...)` range limits (the Mission 3 TODO is unfinished), so glitch values (e.g., `battery_v=-5.0, temp_c=500.0`) are not rejected with HTTP 422 and instead return HTTP 200. Per instructions, the A1 code was not edited.
