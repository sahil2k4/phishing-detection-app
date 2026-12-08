"""
New interface for the Phishing Detection App (Streamlit).

app.py is NOT modified. This file imports the existing Flask app and calls its
/predict route through Flask's built-in test client, so the model, feature
extraction and indicator logic stay exactly the same.

Run locally:   streamlit run streamlit_app.py
"""
import html
import re
from urllib.parse import urlparse

import streamlit as st

from app import app as flask_app  # existing backend, unchanged

st.set_page_config(page_title="URL Phishing Checker", page_icon="🛡️", layout="centered")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap');

html, body, .stApp, [class*="css"] { font-family: 'Manrope', sans-serif; }
.stApp { background: #F4F6F8; }
.block-container { max-width: 720px; padding-top: 3rem; }
#MainMenu, footer, header { visibility: hidden; }

.title { font-size: 2.2rem; font-weight: 800; color: #1B2A41; margin: 0; }
.lede  { color: #5B6B7F; margin: .25rem 0 1.5rem 0; }

.verdict { border-radius: 10px; padding: 1.1rem 1.3rem; margin: 1.5rem 0 1rem 0;
           background: #fff; border-left: 8px solid #999; }
.verdict.bad  { border-left-color: #C23B22; background: #FDF3F1; }
.verdict.good { border-left-color: #1F7A6B; background: #EFF8F6; }
.verdict .head { font-size: 1.35rem; font-weight: 800; color: #1B2A41; }
.verdict .sub  { color: #5B6B7F; margin-top: .15rem; }

.anatomy { background: #1B2A41; color: #cfd8e3; border-radius: 10px; padding: 1rem 1.2rem;
           font-family: ui-monospace, Menlo, Consolas, monospace; font-size: .95rem;
           overflow-x: auto; white-space: nowrap; }
.anatomy .scheme { color: #8FA3BA; }
.anatomy .host   { color: #FFD166; font-weight: 700; }
.anatomy .rest   { color: #cfd8e3; }
.anatomy-note { color: #5B6B7F; font-size: .85rem; margin: .4rem 0 1.2rem 0; }

.meter-row { display: flex; justify-content: space-between; font-weight: 600; color: #1B2A41;
             margin-top: .6rem; }
.meter { height: 10px; background: #E1E6EB; border-radius: 6px; overflow: hidden; margin-top: .25rem; }
.meter span { display: block; height: 100%; border-radius: 6px; }
.meter .red   { background: #C23B22; }
.meter .green { background: #1F7A6B; }

.section { font-weight: 800; color: #1B2A41; margin: 1.4rem 0 .4rem 0; }
.flag { background: #fff; border: 1px solid #E1E6EB; border-radius: 8px;
        padding: .55rem .8rem; margin-bottom: .4rem; color: #1B2A41; }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown('<p class="title">Is this link safe?</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="lede">Paste a website address. A machine learning model checks its structure '
    "and tells you how likely it is to be phishing.</p>",
    unsafe_allow_html=True,
)

with st.form("check"):
    url = st.text_input("Website address", placeholder="https://example.com/login")
    submitted = st.form_submit_button("Check link", use_container_width=True)


def url_anatomy(raw: str) -> str:
    has_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw))
    p = urlparse(raw if has_scheme else "http://" + raw)
    scheme = f"{p.scheme}://" if has_scheme else ""
    rest = p.path + (f"?{p.query}" if p.query else "") + (f"#{p.fragment}" if p.fragment else "")
    return (
        '<div class="anatomy">'
        f'<span class="scheme">{html.escape(scheme)}</span>'
        f'<span class="host">{html.escape(p.netloc)}</span>'
        f'<span class="rest">{html.escape(rest)}</span></div>'
        '<div class="anatomy-note">The highlighted part is the real domain. '
        "Phishing links often hide behind a familiar name placed elsewhere in the address.</div>"
    )


if submitted:
    if not url.strip():
        st.warning("Enter a website address to check.")
    else:
        with st.spinner("Checking…"):
            resp = flask_app.test_client().post("/predict", json={"url": url})
            data = resp.get_json() or {}

        if resp.status_code != 200:
            st.error(data.get("error", "Something went wrong. Try again."))
        else:
            phishing = data["prediction"] == "Phishing"
            p_phish = data["phishing_probability"]
            p_legit = data["legitimate_probability"]

            if phishing:
                head, sub, cls = "Likely phishing", "Do not enter passwords or personal details on this site.", "bad"
            else:
                head, sub, cls = "Looks legitimate", "No strong phishing signs found. Stay careful with unexpected links.", "good"

            st.markdown(
                f'<div class="verdict {cls}"><div class="head">{head}</div>'
                f'<div class="sub">{sub}</div></div>',
                unsafe_allow_html=True,
            )

            st.markdown(url_anatomy(data["url"]), unsafe_allow_html=True)

            st.markdown(
                f'<div class="meter-row"><span>Phishing likelihood</span><span>{p_phish}%</span></div>'
                f'<div class="meter"><span class="red" style="width:{p_phish}%"></span></div>'
                f'<div class="meter-row"><span>Legitimate likelihood</span><span>{p_legit}%</span></div>'
                f'<div class="meter"><span class="green" style="width:{p_legit}%"></span></div>',
                unsafe_allow_html=True,
            )

            st.markdown('<div class="section">What the checker noticed</div>', unsafe_allow_html=True)
            for item in data["indicators"]:
                st.markdown(f'<div class="flag">{html.escape(item)}</div>', unsafe_allow_html=True)

            with st.expander("See all extracted features"):
                st.dataframe(
                    {"feature": list(data["features"].keys()), "value": list(data["features"].values())},
                    use_container_width=True,
                    hide_index=True,
                )
