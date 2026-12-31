"""Read-only display helpers. Only fixed UI text and escaped values enter HTML."""
from html import escape
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from engine import ACTIONS

COLORS = ["#128579", "#E4A839", "#D45B58"]
PALES = ["#E2F5EF", "#FFF2D7", "#FDE9E7"]
INKS = ["#09685D", "#855205", "#A43434"]
LOGO = """<div class="brand"><div><b>DeepGuard AI</b><small>NETWORK ANALYSIS</small></div></div>"""


def text(value):
    return escape(str(value), quote=True)


def dot(color):
    return f'<i class="dot" style="--dot:{color}"></i>'


def chip(action):
    i = ACTIONS.index(action)
    return (f'<span class="chip" style="color:{INKS[i]};background:{PALES[i]}">'
            f'{dot(COLORS[i])}{action}</span>')


def title(name, subtitle=""):
    st.html(f'<div class="panel-title">{text(name)}</div>' +
            (f'<div class="muted" style="margin-top:4px">{text(subtitle)}</div>' if subtitle else ""))


def tiles(items):
    cards = []
    for name, value, detail, color in items:
        cards.append(f'<div class="tile"><div class="label">{dot(color)}{text(name)}</div>'
                     f'<strong>{text(value)}</strong><small>{text(detail)}</small></div>')
    st.html('<div class="quick">' + "".join(cards) + '</div>')


def simple_table(header, rows, chosen=None):
    body = "".join('<th>'+text(k)+'</th>' for k in header)
    out = []
    for i, cells in enumerate(rows):
        active = "here" if chosen == i else ""
        out.append(f'<tr class="{active}">' + "".join(
            '<td>' + (chip(v) if v in ACTIONS else text(v)) + '</td>' for v in cells) + '</tr>')
    st.html('<div class="preview"><table><thead><tr>'+body+'</tr></thead><tbody>'+
            ''.join(out)+'</tbody></table></div>')


def distribution(actions):
    """Each stack is one contiguous group of rows, independent of labels."""
    n = len(actions)
    k = min(52, n)
    bounds = np.linspace(0, n, k+1, dtype=int)
    data = []
    for j, (a,b) in enumerate(zip(bounds, bounds[1:])):
        for ix, action in enumerate(ACTIONS):
            c = int(np.sum(actions[a:b] == action))
            data.append({"Order":j+1, "Rows":f"{a+1:,} – {b:,}" if b-a>1 else str(a+1),
                         "Decision":action,"Count":c,"Share":c/(b-a),"rank":ix})
    df = pd.DataFrame(data)
    st.html('<div class="legend">'+''.join(f'<span>{dot(c)}{v}</span>' for c,v in zip(COLORS,ACTIONS))+'</div>')
    chart = (alt.Chart(df).mark_bar().encode(
        x=alt.X('Order:O',title=None,axis=None,scale=alt.Scale(paddingInner=0.13)),
        y=alt.Y("Share:Q",stack="zero",title=None,scale=alt.Scale(domain=[0,1]),
                axis=alt.Axis(values=[0,.25,.5,.75,1],format=".0%",ticks=False,domain=False,
                              gridColor="#e6edf1",labelColor="#566d81",labelPadding=8)),
        color=alt.Color("Decision:N",scale=alt.Scale(domain=list(ACTIONS),range=COLORS),legend=None),
        order=alt.Order('rank:Q'),
        tooltip=["Rows:N","Decision:N",alt.Tooltip("Count:Q",format=","),alt.Tooltip("Share:Q",format=".2%")]
    ).properties(height=190,background="white").configure_view(stroke=None))
    st.altair_chart(chart,theme=None,width="stretch")
    st.html(f'<div class="muted">Row 1 to {n:,} · {k} groups · Hover for counts.</div>')


def scored(value, name):
    return f"{value:.8g}" if name == "Autoencoder" else f"{value:.6f}"


def pct(v):
    return "N/A" if pd.isna(v) else f"{v:.2%}"


def review_rows(run, model, indexes, reviewed):
    rows = []
    for i in indexes:
        r = run.frame.iloc[i]
        action = run.actions[model][i]
        state = "—" if action == ACTIONS[0] else ("Reviewed" if r.id in reviewed else "Open")
        rows.append([str(r.id), r.proto.upper(), r.service, scored(run.scores[model][i],model), action, state])
    simple_table(["Flow ID","Protocol","Service","Model score","Decision","Status"],rows)
