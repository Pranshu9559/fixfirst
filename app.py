import html
import sqlite3
import subprocess

import pandas as pd
import streamlit as st

import fixfirst as fx

st.set_page_config(page_title="FixFirst", layout="wide")

SAMPLES = [
    ("pallets/click (Python)", "https://github.com/pallets/click"),
    ("google/gson (Java)", "https://github.com/google/gson"),
    ("expressjs/express (JavaScript)", "https://github.com/expressjs/express"),
]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&display=swap');
.stApp, .stApp *:not([data-testid="stIconMaterial"]):not([class*="material"]) { font-family: 'Manrope', 'Segoe UI', sans-serif; }
.stApp { background: #0a0c0f; color: #e8ecf1; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1080px; }

section[data-testid="stSidebar"] { background: #0e1114; border-right: 1px solid #1b2128; }
.brand { font-size: 1.3rem; font-weight: 700; letter-spacing: -0.01em; padding: .3rem .4rem 1.2rem; }
section[data-testid="stSidebar"] div[role="radiogroup"] { gap: .15rem; }
section[data-testid="stSidebar"] div[role="radiogroup"] label { padding: .5rem .75rem; border-radius: 10px; width: 100%; }
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: #161b21; }
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child { display: none; }

.hero { text-align: center; margin: 2.6rem 0 1.4rem; }
.hero h1 { font-size: 2.4rem; font-weight: 650; letter-spacing: -0.025em; margin: 0; }
.hero p { color: #8a94a3; margin: .6rem 0 0; font-size: 1.02rem; }

[data-testid="stForm"] { border: none; padding: 0; }
[data-testid="stTextInput"] div[data-baseweb="input"] { border-radius: 999px; background: #11151a; border: 1px solid #232a33; }
[data-testid="stTextInput"] input { padding: .75rem 1.2rem; }
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
  border-radius: 999px; background: #11151a; border: 1px solid #232a33; color: #e8ecf1; padding: .45rem 1.1rem; }
div.stButton > button:hover { border-color: #38bdf8; color: #38bdf8; }
div[data-testid="stFormSubmitButton"] > button { background: #38bdf8; color: #04141c; border: none; font-weight: 650; padding: .75rem 1rem; }

.panel { background: #11151a; border: 1px solid #1f262e; border-radius: 14px; padding: 1.05rem 1.25rem; }
.panel .label { color: #8a94a3; font-size: .85rem; }
.panel .value { font-size: 1.8rem; font-weight: 650; margin-top: .15rem; letter-spacing: -0.02em; }
.panel .sub { color: #8a94a3; font-size: .82rem; margin-top: .1rem; }
.banner { border-radius: 18px; padding: 2.3rem 1.5rem; text-align: center; margin: 1.6rem 0;
  background: linear-gradient(120deg, #0d2433 0%, #15203d 60%, #231a3d 100%); border: 1px solid #1f262e; }
.banner h3 { margin: 0; font-size: 1.35rem; font-weight: 650; }
.banner p { color: #aab4c3; margin: .45rem 0 0; }
h2, h3 { letter-spacing: -0.015em; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------- helpers ----------
def panel(label, value, sub=""):
    return (f'<div class="panel"><div class="label">{html.escape(str(label))}</div>'
            f'<div class="value">{html.escape(str(value))}</div>'
            f'<div class="sub">{html.escape(str(sub))}</div></div>')


def nice_name(repo):
    clean = repo.rstrip("/\\").replace("\\", "/")
    if clean.endswith(".git"):
        clean = clean[:-4]
    return "/".join(clean.split("/")[-2:])


def load_results():
    try:
        con = sqlite3.connect("results.db")
        df = pd.read_sql_query("SELECT * FROM results", con)
        con.close()
        return df
    except Exception:
        return pd.DataFrame()


def latest_scans(df):
    if df.empty:
        return df
    newest = df.groupby("repo")["scan_date"].transform("max")
    return df[df["scan_date"] == newest]


def run_scan(source, months):
    """Clone (if needed), measure, score and save one repo. Returns file count."""
    repo, temp = fx.get_repo(source)
    try:
        changes, authors = fx.read_history(repo, months)
        files = fx.measure_code(repo, changes, authors)
        if not files:
            return 0
        fx.add_scores(files)
        fx.save(files, source)
        return len(files)
    finally:
        if temp:
            fx.remove_folder(temp)


def pick_sample(url):
    st.session_state["repo_input"] = url


def open_repo(repo):
    st.session_state["res_repo"] = repo
    st.session_state["goto"] = "Results"


# ---------- pages ----------
def page_home(df):
    st.markdown('<div class="hero"><h1>Which files should you fix first?</h1>'
                '<p>Paste a repository and FixFirst ranks its riskiest files, in any language.</p></div>',
                unsafe_allow_html=True)

    with st.form("scan"):
        c1, c2 = st.columns([6, 1])
        source = c1.text_input("Repository", key="repo_input", label_visibility="collapsed",
                               placeholder="Paste a GitHub URL or a local folder path")
        go = c2.form_submit_button("Scan")

    chip_cols = st.columns(len(SAMPLES))
    for col, (label, url) in zip(chip_cols, SAMPLES):
        col.button(label, key=f"sample_{label}", on_click=pick_sample, args=(url,))

    with st.expander("Options"):
        months = st.slider("History to read (months)", 6, 240, 24)

    if go:
        src = (source or "").strip()
        done = False
        if not src:
            st.warning("Paste a repository URL or a folder path first.")
        else:
            try:
                with st.spinner("Scanning. Large repositories can take a minute or two."):
                    count = run_scan(src, months)
                if count == 0:
                    st.error("No supported code files found in that repository.")
                else:
                    st.session_state["res_repo"] = src
                    done = True
            except subprocess.CalledProcessError:
                st.error("Could not download that repository. Check the URL and make sure it is public.")
            except Exception as exc:
                st.error(f"The scan failed: {exc}")
        if done:
            st.session_state["goto"] = "Results"
            st.rerun()

    st.markdown(
        '<div class="banner"><h3>Test files are scored on their own</h3>'
        '<p>They are hidden from the ranking by default, so real code is not pushed down by large tests.</p></div>',
        unsafe_allow_html=True)

    latest = latest_scans(df)
    if latest.empty:
        st.info("No scans yet. Paste a repository above, or pick one of the examples.")
        return
    st.subheader("Recent scans")
    order = (latest.groupby("repo")["scan_date"].max().sort_values(ascending=False).head(6).index)
    cols = st.columns(3)
    for i, repo in enumerate(order):
        scan = latest[latest["repo"] == repo]
        code = scan[~scan["file"].map(fx.is_test_file)].sort_values("score", ascending=False)
        top = code.iloc[0]["file"].split("/")[-1] if not code.empty else "no code files"
        with cols[i % 3]:
            st.markdown(panel(nice_name(repo), f"{len(scan)} files",
                              f"Riskiest: {top}"), unsafe_allow_html=True)
            st.button("Open results", key=f"open_{i}", on_click=open_repo, args=(repo,))


def page_results(df):
    latest = latest_scans(df)
    if latest.empty:
        st.info("No scans yet. Go to Home and scan a repository.")
        return
    repos = sorted(latest["repo"].unique())
    if st.session_state.get("res_repo") not in repos:
        st.session_state["res_repo"] = repos[0]

    st.title("Results")
    f1, f2, f3, f4 = st.columns([3, 2, 2, 2])
    repo = f1.selectbox("Repository", repos, key="res_repo", format_func=nice_name)
    min_score = f2.slider("Minimum score", 0, 100, 0)
    search = f3.text_input("File name contains")
    include_tests = f4.checkbox("Include test files", value=False)

    scan = latest[latest["repo"] == repo].copy()
    scan["is_test"] = scan["file"].map(fx.is_test_file)
    view = scan if include_tests else scan[~scan["is_test"]]
    view = view[view["score"] >= min_score]
    if search:
        view = view[view["file"].str.contains(search, case=False, regex=False)]
    view = view.sort_values("score", ascending=False)

    k = st.columns(4)
    k[0].markdown(panel("Files scanned", len(scan)), unsafe_allow_html=True)
    k[1].markdown(panel("Files shown", len(view)), unsafe_allow_html=True)
    k[2].markdown(panel("Highest score", f"{scan['score'].max():.1f}"), unsafe_allow_html=True)
    k[3].markdown(panel("Scan date", str(scan["scan_date"].max())[:10]), unsafe_allow_html=True)

    if view.empty:
        st.info("No files match these filters. Lower the minimum score or clear the search.")
        return

    st.subheader("Riskiest files")
    chart = view.head(12).copy()
    parts = chart["file"].str.split("/")
    chart["name"] = parts.str[-1]
    dup = chart["name"].duplicated(keep=False)
    chart.loc[dup, "name"] = parts[dup].str[-2:].str.join("/")
    st.bar_chart(chart, x="name", y="score", horizontal=True, sort="-score", color="#38bdf8")

    st.subheader("All matching files")
    table = view[["score", "file", "max_ccn", "loc", "changes", "authors"]].rename(
        columns={"max_ccn": "complexity", "loc": "lines"})
    st.dataframe(table, hide_index=True)

    st.subheader("Why is this file risky?")
    chosen = st.selectbox("Pick a file", view["file"].head(50))
    row = view[view["file"] == chosen].iloc[0]
    cols = st.columns(4)
    for col, (label, key) in zip(cols, [("Complexity", "max_ccn"), ("Lines of code", "loc"),
                                        ("Changes", "changes"), ("Authors", "authors")]):
        col.markdown(panel(label, int(row[key]), f"repo median: {scan[key].median():.0f}"),
                     unsafe_allow_html=True)


def page_about():
    st.title("About FixFirst")
    st.write("FixFirst reads a repository's code and its Git history, then ranks files by how "
             "risky they are to leave alone. Each measure is turned into a rank within the "
             "repository, and the ranks are combined with these weights:")
    names = {"max_ccn": "Highest function complexity", "changes": "Number of changes",
             "loc": "Lines of code", "authors": "Number of authors"}
    st.table(pd.DataFrame({"Measure": [names[k] for k in fx.WEIGHTS],
                           "Weight": [f"{int(w * 100)}%" for w in fx.WEIGHTS.values()]}))
    st.subheader("Limits")
    st.markdown(
        "- The weights are a first guess and are not yet checked against real bug data.\n"
        "- Test files are detected by name and folder, so unusual names can be missed.\n"
        "- Benchmarks and example code are not detected yet.\n"
        "- Only files that Lizard can parse are scored.")


# ---------- layout ----------
if "goto" in st.session_state:
    st.session_state["page"] = st.session_state.pop("goto")

with st.sidebar:
    st.markdown('<div class="brand">FixFirst</div>', unsafe_allow_html=True)
    page = st.radio("Navigate", ["Home", "Results", "About"], key="page",
                    label_visibility="collapsed")

data = load_results()
if page == "Home":
    page_home(data)
elif page == "Results":
    page_results(data)
else:
    page_about()
