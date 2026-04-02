"""Chart generation utilities."""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Rappi brand palette
RAPPI_COLORS = ["#ff5931", "#ff433c", "#d9f1ff", "#f4dff6", "#e5dcff", "#f5e5ce", "#ffb347"]

RAPPI_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font={"family": "Inter, sans-serif"},        # color omitted → Plotly inherits from template
    title_font={"size": 16, "color": "#ff5931", "family": "Inter, sans-serif"},
    legend={"bgcolor": "rgba(128,128,128,0.12)", "bordercolor": "rgba(128,128,128,0.2)", "borderwidth": 1},
    xaxis={"gridcolor": "rgba(128,128,128,0.15)", "linecolor": "rgba(128,128,128,0.2)"},
    yaxis={"gridcolor": "rgba(128,128,128,0.15)", "linecolor": "rgba(128,128,128,0.2)"},
)


def make_trend_chart(df: pd.DataFrame, zone_col="zone", title="Evolución semanal"):
    week_cols = [c for c in df.columns if c.startswith("l") and c.endswith("w")]
    if not week_cols or zone_col not in df.columns:
        return None

    week_labels = [f"Semana -{c[1:-1]}" if c != "l0w" else "Actual" for c in week_cols]
    melted = df.melt(id_vars=[zone_col], value_vars=week_cols,
                     var_name="week", value_name="value")
    melted["week"] = melted["week"].map(dict(zip(week_cols, week_labels)))

    fig = px.line(
        melted, x="week", y="value", color=zone_col,
        title=title, markers=True,
        color_discrete_sequence=RAPPI_COLORS,
    )
    fig.update_layout(**RAPPI_LAYOUT, xaxis_title="Semana", yaxis_title="Valor")
    fig.update_traces(line=dict(width=2.5))
    return fig


def make_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, title="Comparación"):
    fig = px.bar(
        df, x=x_col, y=y_col, title=title, text_auto=True,
        color_discrete_sequence=RAPPI_COLORS,
    )
    fig.update_layout(**RAPPI_LAYOUT, xaxis_title=x_col, yaxis_title=y_col)
    fig.update_traces(marker_line_width=0)
    return fig


def make_scatter_chart(df: pd.DataFrame, x_col: str, y_col: str,
                       color_col: str = None, title="Dispersión"):
    fig = px.scatter(
        df, x=x_col, y=y_col, color=color_col, title=title,
        hover_data=df.columns.tolist(),
        color_discrete_sequence=RAPPI_COLORS,
    )
    fig.update_layout(**RAPPI_LAYOUT)
    return fig
