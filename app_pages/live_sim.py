"""
Live paper-trading simulation of one strategy on the newest market data.

Every refresh downloads the latest intraday bars and reruns the chosen strategy
with the same trading rules as the Backtest page. No real money is used.

Replay mode plays recent bars back one at a time, so the simulation can be shown
even when the market is closed.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

from backtest import compute_metrics, run_backtest
from strategies import strategy_registry

st.title("Live Strategy Simulator")
st.caption("Paper trading on the latest market data, using the same rules as the backtest. "
           "No real money is used.")

# How much history to download for each interval (Yahoo keeps little intraday data)
history_by_interval = {"1m": "5d", "5m": "1mo", "15m": "1mo"}
replay_bars = 200  # bars played back in Replay mode; older bars warm up the indicators

with st.sidebar:
    st.header("Market")
    tick = st.selectbox(label="Stock", options=["BTC-USD", "ETH-USD", "SPY", "AAPL", "NVDA"],
                        accept_new_options=True,
                        help="Crypto trades 24/7. Stocks only update during market hours.")
    data_interval = st.selectbox(label="Interval", options=list(history_by_interval), index=1)
    mode = st.radio("Mode", ["Live", "Replay"], horizontal=True,
                    help="Live waits for real new bars. Replay plays back recent bars quickly.")
    if mode == "Live":
        refresh = st.select_slider("Check for new data every (seconds)", [30, 60, 120, 300], value=60)
    else:
        refresh = st.select_slider("Seconds per replayed bar", [0.5, 1, 2, 5], value=1)

    st.divider()

    st.header("Strategy")
    strat = st.selectbox(label="Choose your strategy", options=list(strategy_registry))
    params = strategy_registry[strat][0]()

    st.divider()

    st.header("Capital & Risk")
    capital = st.number_input("Initial capital ($)", min_value=100.0,
                              value=10000.0, step=1000.0, format="%.2f")
    risk_pct = st.number_input("Risk per trade Z (% of account)", min_value=0.1,
                               max_value=100.0, value=1.0, step=0.5)
    l2, r2 = st.columns(2)
    atr_mult = l2.number_input("Stop loss = X × ATR", min_value=0.5,
                               max_value=10.0, value=2.0, step=0.5)
    atr_len = r2.number_input("ATR period (stop)", min_value=2, max_value=100, value=14)

settings = {"tick": (tick or "").strip().upper(), "interval": data_interval, "mode": mode,
            "refresh": refresh, "strat": strat, "params": params,
            "capital": capital, "risk_pct": risk_pct, "atr_mult": atr_mult, "atr_len": atr_len}



# Download the most recent intraday bars for the ticker and clean them (cached 20 seconds so each refresh can see new bars)
@st.cache_data(ttl=20)
# Download the latest bars (short cache so each refresh can see new data)
def load_recent(t, i):
    df = yf.Ticker(t).history(period=history_by_interval[i], interval=i, auto_adjust=True)
    if df.empty:
        return df
    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.index = pd.to_datetime(df.index).tz_convert("UTC").tz_localize(None).as_unit("ns")
    return df.dropna(subset=["Open", "High", "Low", "Close"])


# Start / Stop / Reset (the settings are frozen when Start is pressed)
sim = st.session_state.setdefault("live_sim", {"running": False})
b1, b2, b3 = st.columns(3)
if b1.button("▶ Start", type="primary", width="stretch"):
    if not settings["tick"]:
        st.error("Please select or enter a stock.", icon="🚨")
        st.stop()
    data = load_recent(settings["tick"], data_interval)
    if data.empty:
        st.error(f"No intraday data found for {settings['tick']}.", icon="🚨")
        st.stop()
    sim = {"running": True, "settings": settings,
           "start_time": pd.Timestamp.now(tz="UTC").tz_localize(None),
           "data": data,  # Replay uses this fixed snapshot so it doesn't change halfway
           "replay_start": max(len(data) - replay_bars, 1)}
    sim["shown"] = sim["replay_start"] + 1  # bars visible so far in Replay mode
    st.session_state["live_sim"] = sim
if b2.button("⏸ Stop", width="stretch"):
    sim["running"] = False
if b3.button("↺ Reset", width="stretch"):
    sim = st.session_state["live_sim"] = {"running": False}

if "settings" not in sim:
    st.info("Choose a market, strategy and risk settings in the sidebar, then press **Start**. "
            "Tip: use BTC-USD (trades 24/7) or Replay mode when the stock market is closed.",
            icon="ℹ️")
    st.stop()
if sim["running"] and sim["settings"] != settings:
    st.caption("Sidebar changes apply the next time you press Start.")

s = sim["settings"]


# Everything below refreshes automatically while the simulation is running
# Redraw the live dashboard, chart and trade log; reruns automatically on a timer while the simulation is running
@st.fragment(run_every=s["refresh"] if sim["running"] else None)
def live_panel():
    if s["mode"] == "Replay":
        visible = sim["data"].iloc[:sim["shown"]]
        start_time = sim["data"].index[sim["replay_start"]]
        finished = sim["shown"] >= len(sim["data"])
        if sim["running"] and not finished:
            sim["shown"] += 1
        state = ("✅ Replay finished" if finished
                 else "🟢 Replaying" if sim["running"] else "⏸ Paused")
        progress = (f"bar {len(visible) - sim['replay_start']} "
                    f"of {len(sim['data']) - sim['replay_start']}")
    else:
        visible = load_recent(s["tick"], s["interval"])
        start_time = sim["start_time"]
        finished = False
        state = "🟢 Running" if sim["running"] else "⏸ Stopped"
        progress = f"checks every {s['refresh']} s"

    if visible.empty:
        st.error(f"No intraday data found for {s['tick']}.", icon="🚨")
        return
    st.markdown(f"**{state} · {progress}** · {s['tick']} · {s['interval']} · {s['strat']} · "
                f"last bar {visible.index[-1]:%Y-%m-%d %H:%M} UTC")

    # Same signal and trade rules as the Backtest page; no trades before Start
    try:
        result = strategy_registry[s["strat"]][1](visible, **s["params"])
    except Exception as err:
        st.error(f"Could not calculate {s['strat']}: {err}", icon="🚨")
        return
    result.loc[result.index < start_time, "position"] = 0
    equity, trades = run_backtest(result, s["capital"], s["risk_pct"], s["atr_mult"], s["atr_len"])
    equity = equity[equity.index >= start_time].copy()
    if equity.empty:
        st.info(f"Waiting for the first new bar after Start ({start_time:%H:%M} UTC). "
                "Stock markets only update 9:30–16:00 ET on weekdays; "
                "try BTC-USD or Replay mode outside those hours.",
                icon="⏳")
        return
    if not trades.empty:
        trades = trades[trades["Entry date"] >= start_time]

    # Live numbers, all measured from the first bar after Start
    close = visible["Close"]
    first_close = close.loc[equity.index[0]]
    equity["Buy & Hold"] = s["capital"] * close / first_close
    m = compute_metrics(equity, trades, s["capital"])

    row1 = st.columns(2, gap="medium")
    row1[0].metric("Current Price", f"{close.iloc[-1]:,.2f}",
                   f"{(close.iloc[-1] / first_close - 1) * 100:.2f}%", border=True)
    row1[1].metric("Equity", f"${m['final_equity']:,.2f}", f"{m['total_return']:.2f}%", border=True)
    row2 = st.columns(2, gap="medium")
    row2[0].metric("Buy & Hold", f"{m['benchmark']:.2f}%", border=True)
    row2[1].metric("Trades", f"{m['n_trades']}", border=True)
    st.caption("Changes are measured from the moment you pressed Start.")

    # (was holding, now holding) decides the signal badge
    position = result["position"]
    signal_text = {(False, True): ":green-badge[BUY signal: entering at the next bar]",
                   (True, False): ":red-badge[SELL signal: exiting at the next bar]",
                   (True, True): ":gray-badge[HOLD: in the market]",
                   (False, False): ":gray-badge[HOLD: in cash]"}
    st.markdown(f"**Latest signal:** {signal_text[(position.iloc[-2] == 1, position.iloc[-1] == 1)]}")

    # Recent candles with trades since Start
    recent = result.iloc[-150:]
    fig = go.Figure(go.Candlestick(x=recent.index, open=recent["Open"], high=recent["High"],
                                   low=recent["Low"], close=recent["Close"], name="Price",
                                   increasing_line_color="#26A69A",
                                   decreasing_line_color="#EF5350"))
    if not trades.empty:
        fig.add_trace(go.Scatter(x=trades["Entry date"], y=trades["Entry price"],
                                 mode="markers", name="Buy",
                                 marker=dict(symbol="triangle-up", size=11, color="#00B386",
                                             line=dict(width=1, color="white"))))
        fig.add_trace(go.Scatter(x=trades["Exit date"], y=trades["Exit price"],
                                 mode="markers", name="Sell",
                                 marker=dict(symbol="triangle-down", size=11, color="#E74C3C",
                                             line=dict(width=1, color="white")),
                                 customdata=trades["Exit reason"],
                                 hovertemplate="Sell: %{y:.2f}<br>%{customdata}<extra></extra>"))
    if start_time >= recent.index[0]:
        fig.add_vline(x=start_time, line_dash="dot", line_color="#1ABC9C",
                      annotation_text="Start", annotation_position="top left")
    fig.update_layout(height=480, xaxis_rangeslider_visible=False, hovermode="x unified",
                      margin=dict(l=60, r=20, t=40, b=20),
                      legend=dict(orientation="h", y=1.06, x=0))
    st.plotly_chart(fig, width="stretch")

    with st.expander(f"Trade log ({m['n_trades']} trades since start)"):
        if trades.empty:
            st.info("No trades yet.")
        else:
            st.dataframe(trades, width="stretch", hide_index=True,
                         column_config={
                             "Entry date": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
                             "Exit date": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
                             "Entry price": st.column_config.NumberColumn(format="%.2f"),
                             "Exit price": st.column_config.NumberColumn(format="%.2f"),
                             "Shares": st.column_config.NumberColumn(format="%.4f"),
                             "PnL ($)": st.column_config.NumberColumn(format="$%.2f"),
                             "Return (%)": st.column_config.NumberColumn(format="%.2f%%"),
                         })
        st.caption("The last trade may show “End of data”: "
                   "it is still open and valued at the latest price.")

    # A finished replay stops the timer (full rerun so the auto-refresh switches off)
    if finished and sim["running"]:
        sim["running"] = False
        st.rerun()


live_panel()
