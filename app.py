import os
import pandas as pd
import plotly.express as px
from dash import Dash, html, dcc, Input, Output

HERE = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(HERE, "power.csv"), parse_dates=["date"])
sv = pd.read_csv(os.path.join(HERE, "survey.csv"))
df["day"] = df["date"].dt.day_name()
LOCS = sorted(df["location"].unique())
DATES = sorted(df["date"].unique())
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

app = Dash(__name__, title="Beyond the Blackout")
server = app.server


def style(fig):
    fig.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=30, b=10), legend_title_text="")
    return fig


def card(question, finding, graph_id):
    return html.Div([
        html.H3(question),
        html.P(finding, style={"background": "#fff4d6", "padding": "10px"}),
        dcc.Graph(id=graph_id),
    ], style={"background": "white", "padding": "16px", "margin": "16px 0", "borderRadius": "8px"})


def kpi(value, label):
    return html.Div([html.H2(value, style={"margin": 0}), html.Span(label)],
                    style={"background": "white", "padding": "16px", "flex": "1 1 180px", "borderRadius": "8px"})


items = sv["experienced"].dropna().str.split(r"\., ", regex=True).explode().str.rstrip(".")
impact = (items[items != "Other"].value_counts() / len(sv) * 100).sort_values()
postponed = sv["postponed"].str.startswith("Yes").sum() / len(sv) * 100

app.layout = html.Div([
    html.H1("Beyond the Blackout: Power Supply at Veritas University"),
    html.P("SEN 381 Group 4. Daily logs for 8 locations, 16 Nov to 6 Dec 2026, and 80 student responses."),
    html.Div([
        kpi(f"{df['total supply hours'].mean():.1f} h", "average supply per day"),
        kpi(f"{df['outage hours'].mean():.1f} h", "average outage per day"),
        kpi(f"{postponed:.0f}%", "of respondents have postponed academic work"),
    ], style={"display": "flex", "gap": "12px", "flexWrap": "wrap"}),
    html.H4("Filters (apply to the power log charts; findings describe the full dataset)"),
    dcc.Dropdown(LOCS, LOCS, multi=True, id="locs"),
    dcc.DatePickerRange(id="dates", start_date=DATES[0], end_date=DATES[-1],
                        min_date_allowed=DATES[0], max_date_allowed=DATES[-1], display_format="DD MMM"),
    card("Q1. How many hours of power do locations get, and what predicts outages?",
         "Locations averaged 8.9 hours a day. Pa Etos Hostel had the most outage (17.2 h) and the Auditorium the least (10.9 h). The date accounts for about 63% of the variation in outage hours and location for 32%. There was no rain, so rainfall could not be tested.",
         "q1"),
    card("Q2. How does availability vary by location and source?",
         "Grid hours were almost the same everywhere (3.7 to 3.8 h), so the gaps between locations come mainly from generator hours. No solar hours were recorded.",
         "q2"),
    card("Q3. How do outages vary by day of the week?",
         "Sunday had the longest average outage (19.0 h) and Thursday the shortest (13.2 h), based on three of each day.",
         "q3"),
    card("Q4. How do interruptions affect students?",
         "56% of respondents have had to find somewhere else to charge, and 56% have had a device die when needed.",
         "q4"),
], style={"maxWidth": "1000px", "margin": "auto", "padding": "16px", "fontFamily": "Arial", "background": "#eef1f5"})


@app.callback(Output("q1", "figure"), Output("q2", "figure"), Output("q3", "figure"),
              Input("locs", "value"), Input("dates", "start_date"), Input("dates", "end_date"))
def update(locs, start, end):
    sel = df[df["location"].isin(locs or []) & df["date"].between(start or DATES[0], end or DATES[-1])]
    if sel.empty:
        empty = style(px.bar(title="No data for this selection"))
        return empty, empty, empty
    by_loc = sel.groupby("location", as_index=False)[["grid hours", "generator hours", "outage hours"]].mean()
    q1 = px.bar(by_loc.sort_values("outage hours"), x="outage hours", y="location", orientation="h",
                labels={"outage hours": "Average outage (hours per day)", "location": ""})
    q2 = px.bar(by_loc, x="location", y=["grid hours", "generator hours"],
                labels={"value": "Average hours per day", "location": ""})
    by_day = sel.groupby("day")["outage hours"].mean().reindex(DAYS).reset_index()
    q3 = px.bar(by_day, x="day", y="outage hours",
                labels={"outage hours": "Average outage (hours per day)", "day": ""})
    return style(q1), style(q2), style(q3)


@app.callback(Output("q4", "figure"), Input("locs", "value"))
def survey_chart(_):
    fig = px.bar(x=impact.values, y=impact.index, orientation="h",
                 labels={"x": "% of 70 respondents", "y": ""})
    return style(fig)


if __name__ == "__main__":
    app.run(debug=True)
