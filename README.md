# Healthcare digital twin assessment

Streamlit dashboard for the healthcare digital twin multicriteria evaluation framework (§§4.1–4.2), with free LLM guidance (Groq):

1. **DT profile summary** — plain-language overview  
2. **Score explanations** — why each T1–T5 / V/R/E result is met, partly met, or not  
3. **Prioritized next steps** — 3–5 improvements with check IDs  

Each evidence check can be marked **Not met**, **Reported by developers**, or **Independently verified** (paper §4.2).

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add GROQ_API_KEY
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Open [share.streamlit.io](https://share.streamlit.io) → **New app**.
3. Settings:
   - **Repository:** this repo  
   - **Branch:** `main`  
   - **Main file path:** `app.py`
4. **Secrets:**

```toml
GROQ_API_KEY = "gsk_..."
```

5. Deploy.
