# AgriSource stakeholder demo (Streamlit)

1. Put `app.py`, `agrisource_demo.html`, `requirements.txt` and `.streamlit/` in one folder.
2. `pip install -r requirements.txt`
3. `streamlit run app.py`

Optional access password: set `AGRISOURCE_ACCESS_PASSWORD` (Streamlit secrets or environment variable).
To use a different HTML file, either rename it to `agrisource_demo.html` or set `AGRISOURCE_HTML=<filename>`.

Demo only: accounts, orders and payments are simulated and stored in the visitor's browser.
