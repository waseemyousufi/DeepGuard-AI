"""DeepGuard AI • Offline flow review. Run with python -m streamlit run app.py."""
import json
import numpy as np
import pandas as pd
import streamlit as st
import torch

from engine import ROOT, ACTIONS, MODEL_FILES, InputError, load_bundle, run_csv, counts, evaluate, export_log
from views import (LOGO, COLORS, chip, distribution, pct, review_rows, scored,
                   simple_table, text, tiles, title)

st.set_page_config(page_title="DeepGuard AI", layout="wide", page_icon="🛡️")
st.html(ROOT / "design.css")
state = st.session_state
MODEL_NAMES = {"DNN":"Deep neural network", "Logistic":"Logistic regression", "Autoencoder":"Autoencoder"}
PAGES = {"Overview":"dashboard", "Alert review":"fact_check", "Evaluation":"analytics", "Exports":"download"}
SOURCES = {"UNSW-NB15 test set":"UNSW_NB15_testing-set.csv", "12-flow sample":"sample-flows.csv",
           "Upload CSV":None}


@st.cache_resource(show_spinner=False)
def frozen_models():
    torch.set_num_threads(1)
    return load_bundle()


def download(title_text, item, filename, key):
    st.download_button(title_text, data=item, file_name=filename, mime="text/csv", key=key,
                       icon=":material/download:", on_click="ignore", width="stretch")


def make_csv(df, index=False):
    return df.to_csv(index=index).encode("utf-8-sig")


def move(key, index):
    state[key] = str(int(run.frame.id.iloc[index]))


def mark(key, flow_id):
    state[key].symmetric_difference_update({flow_id})


def inspector():
    key = "flow_id"
    title("Flow inspector")
    request = st.text_input("Flow ID", key=key, placeholder="Enter a numeric ID")
    if not request.isascii() or not request.isdigit() or len(request) > 15:
        st.info("Enter a numeric ID from this file.")
        return
    idx = np.flatnonzero(run.frame.id.to_numpy() == int(request))
    if not idx.size:
        st.info("ID not found in this file. Choose one from the table.")
        return
    i = int(idx[0])
    flow_id = int(run.frame.id.iloc[i])
    v = run.scores[model][i]
    action = decisions[i]
    kind = "Reconstruction MSE" if model == "Autoencoder" else "Sigmoid score"
    reason = {"Allow":"Below the alert threshold T1.", "Review":"At or above T1 and below T2.",
              "Simulate block":"At or above the stricter threshold T2."}[action]
    st.html(f'<div class="muted">{kind}</div><div class="hero"><span class="big-score">'
            f'{scored(v,model)}</span>{chip(action)}</div><div class="muted">{reason}</div>')
    prev, nex = st.columns(2)
    with prev:
        st.button("Previous", key="prev_flow", on_click=move, args=(key, i-1),
                  disabled=i==0, width="stretch")
    with nex:
        st.button("Next", key="next_flow", on_click=move, args=(key, i+1),
                  disabled=i==n-1, width="stretch")
    if "label" in run.frame:
        if st.toggle("Reveal label", key=f"reveal_{fingerprint}_{model}_{i}"):
            truth = int(run.frame.label.iloc[i])
            correct = (action != "Allow") == bool(truth)
            result = ("Correct alert" if truth else "Correct allow") if correct else (
                "Missed attack" if truth else "False alert")
            st.html(f'<div class="reveal"><b>{"Attack" if truth else "Normal"}</b> · {result} at T1</div>')
    if page == "Alert review":
        if action != "Allow":
            st.button("Reopen alert" if flow_id in reviewed else "Mark reviewed", key="mark_status",
                      on_click=mark, args=(status_key,flow_id),type="primary",width="stretch")
        else:
            st.caption("Only alerts can be marked reviewed.")
        record = run.frame.iloc[i]
        st.html(f'<div class="kv">Protocol <b>{text(record.proto)}</b></div>'
                f'<div class="kv">Service <b>{text(record.service)}</b></div>'
                f'<div class="kv">State <b>{text(record.state)}</b></div>')


def records(alerts_only):
    title("Alert queue" if alerts_only else "Decision log")
    if alerts_only:
        options = ["All alerts","Open","Reviewed","Review","Simulate block"]
    else:
        options = ["All flows",*ACTIONS]
    chooser, pager = st.columns([3,1], vertical_alignment="bottom")
    with chooser:
        choice = st.selectbox("Filter decisions", options, key="alert_filter" if alerts_only else "log_filter")
    mask = decisions != "Allow" if alerts_only else np.ones(n,dtype=bool)
    if choice in ACTIONS:
        mask &= decisions == choice
    if choice in ["Open","Reviewed"]:
        mask &= run.frame.id.isin(reviewed).to_numpy() == (choice == "Reviewed")
    indices = np.flatnonzero(mask)
    if not len(indices):
        st.info("No rows match this filter.")
        return
    pages = (len(indices)+9)//10
    page_idx = pager.number_input("Page", min_value=1, max_value=pages, step=1, value=1,
                               key=f"pg_{model}_{fingerprint}_{choice}_{pages}", width="stretch")
    start = (page_idx-1)*10
    shown = indices[start:start+10]
    st.caption(f"{start+1:,}–{start+len(shown):,} of {len(indices):,}  ·  Enter a flow ID in the inspector to examine it.")
    review_rows(run, model, shown, reviewed)
    if alerts_only:
        st.button("Inspect first match", on_click=move, args=("flow_id",int(shown[0])),
                  key="first_match",icon=":material/search:")


def overview():
    tiles([("Flows analyzed",f"{n:,}", "Recorded connections","#425e87")] +
          [(act,f"{c:,}",f"{c/n:.1%} of flows",color) for act,c,color in zip(ACTIONS,totals,COLORS)])
    chart, inspect = st.columns([1.9,1], gap="medium")
    with chart:
        with st.container(border=True):
            title("Decision mix", "Share of each decision across consecutive rows")
            distribution(decisions)
    with inspect:
        with st.container(border=True):
            inspector()
    with st.container(border=True):
        records(False)


def review():
    st.html(f'<div class="subline"><b>{totals[1]+totals[2]-len(reviewed):,}</b>&nbsp;open alerts · '
            f'{len(reviewed):,} reviewed. Review status is kept in this session for the selected model and file.</div>')
    left, right = st.columns([1.8,1],gap="medium")
    with left:
        with st.container(border=True):
            records(True)
    with right:
        with st.container(border=True):
            inspector()
    with st.container(border=True):
        title("Compare the selected flow", "Scores use each model’s own scale. The thresholds are fixed.")
        choice = state.flow_id
        found = (np.flatnonzero(run.frame.id.to_numpy()==int(choice))
                 if choice.isascii() and choice.isdigit() and len(choice)<=15 else [])
        if len(found):
            i = found[0]
            simple_table(["Model","Score","T1","T2","Decision"],
                         [[MODEL_NAMES[m],scored(run.scores[m][i],m),
                           *[scored(v,m) for v in bundle.cuts[m]],run.actions[m][i]] for m in MODEL_NAMES],
                         list(MODEL_NAMES).index(model))
        else:
            st.caption("Choose a valid ID in the inspector.")


def evaluation():
    if "label" not in run.frame:
        st.info("This file has no label column. Predictions are available. Evaluation requires 0 for normal and 1 for attack.")
        return
    report = evaluate(run)
    r = report.loc[model]
    tiles([("Recall",pct(r.recall),"Attacks detected","#128579"),
           ("Precision",pct(r.precision),"Alerts that were attacks","#425e87"),
           ("False positive rate",pct(r.fpr),"Normal flows flagged","#D45B58"),
           ("False block rate",pct(r.false_block_rate),"Normal flows at T2","#E4A839")])
    if (r.fpr > .05) or (r.false_block_rate > .01):
        st.html('<div class="note">The selected model exceeds at least one validation target on this file. '
                'Targets were 5% for false alerts and 1% for false simulated blocks. No thresholds were changed.</div>')
    a, b = st.columns(2)
    with a:
        with st.container(border=True):
            title("Confusion matrix", "T1 counts Review and Simulate block as alerts.")
            simple_table(["Actual","No alert","Alert"],
                         [["Normal",f"{r.TN:,.0f} TN",f"{r.FP:,.0f} FP"],
                          ["Attack",f"{r.FN:,.0f} FN",f"{r.TP:,.0f} TP"]])
    with b:
        with st.container(border=True):
            title("Simulated prevention", "T2 is the stricter decision threshold.")
            simple_table(["Actual","Below T2","At or above T2"],[
                ["Normal",f"{r.TN+r.FP-r.normal_blocks:,.0f}",f"{r.normal_blocks:,.0f}"],
                ["Attack",f"{r.TP+r.FN-r.attack_blocks:,.0f}",f"{r.attack_blocks:,.0f}"]])
    with st.container(border=True):
        title("Model comparison","All three models use the same file. N/A means that a required class or denominator is missing.")
        simple_table(["Model","Accuracy","Recall","Precision","F1","FPR","ROC-AUC"],[
            [MODEL_NAMES[k],pct(v.accuracy),pct(v.recall),pct(v.precision),pct(v.f1),pct(v.fpr),
             f"{v.roc_auc:.5f}" if pd.notna(v.roc_auc) else "N/A"] for k,v in report.iterrows()],
            list(MODEL_NAMES).index(model))
    if "attack_cat" in run.frame and run.frame.label.eq(1).any():
        with st.container(border=True):
            title("Detection by recorded category", "Categories come from the label file and are never model inputs.")
            groups = run.frame.loc[run.frame.label.eq(1),["attack_cat"]].copy()
            groups["detected"] = (decisions[groups.index] != "Allow").astype(int)
            data = groups.groupby("attack_cat").detected.agg(["sum","size","mean"]).sort_values("mean")
            data.columns=["Detected","Attacks","Recall"]
            data["Recall"] *= 100
            st.dataframe(data.rename_axis("Category"),width="stretch",column_config={
                "Recall":st.column_config.ProgressColumn("Recall",min_value=0,max_value=100,format="%.2f%%")})


def exports():
    rows = export_log(run,model,reviewed)
    with st.container(border=True):
        title("Decision log", "Model, numeric flow ID, score, action, threshold rule and review status. No labels or raw traffic.")
        a,b = st.columns(2)
        with a:
            download("All decisions",make_csv(rows),f"{model}-decisions.csv","all_export")
        with b:
            download("Open alerts",make_csv(rows[rows.review_status=="Open"]),f"{model}-open.csv","open_export")
    with st.container(border=True):
        title("Evaluation report","Aggregate counts and rates for the three models. Rates are stored as fractions.")
        if "label" in run.frame:
            report = evaluate(run)
            report[["T1","T2"]] = pd.DataFrame.from_dict(bundle.cuts,orient="index")
            download("Model comparison",make_csv(report,True),"DeepGuard-models.csv","export_metrics")
        else:
            st.info("Evaluation requires a label column.")
    with st.container(border=True):
        title("Input samples", "Choose Upload CSV in the sidebar to try either example.")
        download("12 labeled flows",(ROOT/"data/sample-flows.csv").read_bytes(),"sample-flows.csv","demo_out")
        download("42 features only",(ROOT/"data/features-only.csv").read_bytes(),"features-only.csv","unlabeled_out")


with st.sidebar:
    st.html(LOGO)
    page = st.radio("Workspace", list(PAGES), format_func=lambda p:f":material/{PAGES[p]}:  {p}",
                    key="nav", label_visibility="collapsed")
    st.html('<div class="rule"></div><div class="section-tag">ANALYSIS SETTINGS</div>')
    source = st.selectbox("Flow source", list(SOURCES), key="source")
    if SOURCES[source] is None:
        upload = st.file_uploader("Upload a flow table",type=["csv"],max_upload_size=36,
                                  help="UTF-8 CSV with 42 UNSW-NB15 fields. Optional id, label, attack_cat.")
        download("CSV template",(ROOT/"data/features-only.csv").read_bytes(),"features-only.csv","template")
        raw = upload.getvalue() if upload is not None else None
    else:
        raw = (ROOT/"data"/SOURCES[source]).read_bytes()
    preferred = json.loads((ROOT / "run.json").read_text(encoding="utf-8"))["primary"]
    model = st.selectbox("Detection model", list(MODEL_FILES), format_func=MODEL_NAMES.get,
                         index=list(MODEL_FILES).index(preferred), key="chosen_model")
    bundle = frozen_models()
    t1, t2 = bundle.cuts[model]
    st.html(f'<div class="policy"><div class="section-tag">FIXED THRESHOLDS</div>'
            f'<div class="kv">T1 · Review <b>{scored(t1,model)}</b></div>'
            f'<div class="kv">T2 · Simulate block <b>{scored(t2,model)}</b></div></div>')
    st.html('<div class="rule"></div><div class="muted"><b>Offline simulation</b><br>'
            'Recorded flows only. No traffic is captured or blocked.</div>')

if raw is None:
    st.info("Choose a UTF-8 CSV with the 42 raw UNSW-NB15 fields. Optional columns are id, label and attack_cat.")
    st.stop()
if state.get("file_bytes") != raw or "current_run" not in state:
    state.pop("current_run",None)
    state.pop("file_bytes",None)
    try:
        with st.spinner("Scoring recorded flows with all three models…"):
            state.current_run = run_csv(raw,bundle)
    except InputError as exc:
        st.error(str(exc))
        st.stop()
    state.file_bytes = raw
    state.file_number = state.get("file_number", 0) + 1
    state.active_id = str(int(state.current_run.frame.id.iloc[0]))
fingerprint = str(state.file_number)
run = state.current_run
if page in ["Overview","Alert review"]:
    if "flow_id" not in state or state.get("id_key") != fingerprint:
        state.flow_id = state.active_id
        state.id_key = fingerprint
    state.active_id = state.flow_id
n = len(run.frame)
decisions = run.actions[model]
totals = counts(decisions)
status_key = "reviewed_"+model+"_"+fingerprint
reviewed = state.setdefault(status_key, set())
headings = {"Overview":"Traffic overview", "Alert review":"Alert review",
            "Evaluation":"Model evaluation", "Exports":"Reports & exports"}
st.html(f'<div class="heading"><div><div class="eyebrow">DEEPGUARD &nbsp; / &nbsp; FLOW ANALYSIS</div>'
        f'<div class="title">{headings[page]}</div><div class="subline">{source} &nbsp; / &nbsp; '
        f'{MODEL_NAMES[model]} &nbsp; / &nbsp; {n:,} flows</div></div>'
        f'<span class="chip soft">{"Labels available" if "label" in run.frame else "Unlabeled data"}</span></div>')
if source=="Upload CSV" and (sum(run.unknown.values()) or run.outside):
    st.caption(f"Input checks · {sum(run.unknown.values()):,} unknown categorical values encoded as zero blocks. "
               f"{run.outside:,} rows outside the training range, kept without clipping.")
{"Overview":overview,"Alert review":review,"Evaluation":evaluation,"Exports":exports}[page]()
with st.expander("Input checks & model details"):
    st.write("42 raw fields → 39 scaled values + 154 indicators. The original feature order and cutoffs are fixed.")
    st.write(f"Unseen categories per field: {run.unknown}. Rows outside the training range: {run.outside:,}.")
    st.write(f"T1 = {t1!r}  ·  T2 = {t2!r}. Displayed scores are rounded. Decisions use stored precision.")
    st.write("Models use the saved UNSW-NB15 transformations. Only records with this schema are supported.")
