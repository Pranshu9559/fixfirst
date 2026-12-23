import sqlite3

import pandas as pd
import streamlit as st

from fixfirst import is_test_file

st.set_page_config(page_title="FixFirst", layout="wide")
st.title("FixFirst")
st.caption("Which files should you fix first?")

# Load every saved scan from the database
try:
    con = sqlite3.connect("results.db")
    df = pd.read_sql_query("SELECT * FROM results", con)
    con.close()
except Exception:
    df = pd.DataFrame()

if df.empty:
    st.warning("No results yet. Run this first:  python fixfirst.py <repo>")
    st.stop()

# Sidebar: choose a repo and filters
repo = st.sidebar.selectbox("Repository", sorted(df["repo"].unique()))
min_score = st.sidebar.slider("Minimum score", 0, 100, 0)
top_n = st.sidebar.slider("Files in chart", 5, 30, 10)
search = st.sidebar.text_input("File name contains")
include_tests = st.sidebar.checkbox("Include test files", value=False)

# Use only the most recent scan of the chosen repo
repo_df = df[df["repo"] == repo]
scan = repo_df[repo_df["scan_date"] == repo_df["scan_date"].max()]

scan = scan.assign(is_test=scan["file"].map(is_test_file))
view = scan if include_tests else scan[~scan["is_test"]]
view = view[view["score"] >= min_score]
if search:
    view = view[view["file"].str.contains(search, case=False, regex=False)]
view = view.sort_values("score", ascending=False)

# Summary numbers
a, b, c = st.columns(3)
a.metric("Files scanned", len(scan))
b.metric("Files shown", len(view))
c.metric("Highest score", f"{scan['score'].max():.1f}")
st.caption(f"Scan date: {scan['scan_date'].max()}")

if view.empty:
    st.info("No files match these filters.")
    st.stop()

# Chart of the riskiest files
st.subheader("Riskiest files")
chart = view.head(top_n).copy()
parts = chart["file"].str.split("/")
chart["name"] = parts.str[-1]
dup = chart["name"].duplicated(keep=False)          # same file name in two folders
chart.loc[dup, "name"] = parts[dup].str[-2:].str.join("/")
st.bar_chart(chart, x="name", y="score", horizontal=True, sort="-score")

# Full table
st.subheader("All matching files")
table = view[["score", "file", "max_ccn", "loc", "changes", "authors"]].rename(
    columns={"max_ccn": "complexity", "loc": "lines"})
st.dataframe(table, hide_index=True)

# Explain one file by comparing it with the repo's typical file
st.subheader("Why is this file risky?")
chosen = st.selectbox("Pick a file", view["file"].head(50))
row = view[view["file"] == chosen].iloc[0]
cols = st.columns(4)
for col, (label, key) in zip(cols, [("Complexity (CCN)", "max_ccn"),
                                    ("Lines of code", "loc"),
                                    ("Changes", "changes"),
                                    ("Authors", "authors")]):
    median = scan[key].median()
    col.metric(label, int(row[key]), f"repo median: {median:.0f}", delta_color="off")