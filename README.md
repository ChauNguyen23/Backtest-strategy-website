# Trading Strategy Backtester & Live Simulator

A free, no-code website for beginners to test, compare and paper-trade 12 classic trading strategies, with zero financial risk.

**Live version (no setup needed):** https://backtest-strategy-website-5300.streamlit.app

The instructions below are for running the website on your own Windows computer with Anaconda.

---

## Setup Instructions 

You don't need any coding experience. Follow the steps in order and copy each command exactly as written. The setup takes about 15 minutes, and you only do it once.

### Step 1: Install Anaconda

Anaconda is a free program that installs Python and manages project environments for you.

1. Go to https://www.anaconda.com/download and download the **Windows** installer. You can skip the email sign-up by choosing to skip registration.
2. Open the downloaded file and click **Next** through each screen, keeping the default options ("Just Me" is fine).
3. Click **Finish** when it is done.

### Step 2: Extract the project ZIP file

1. Find the project ZIP file you downloaded (usually in your **Downloads** folder).
2. Right-click the ZIP file → **Extract All** → **Extract**.
3. A new folder with the same name as the ZIP file appears. Open it and check that you can see `stream_app.py` and `requirements.txt` inside. If you only see one folder, open that folder: the project files are inside it.
4. Move the project folder to your **Desktop** so it's easy to find.

### Step 3: Open Anaconda Prompt in the project folder

Anaconda Prompt is a window where you type commands.

1. Click the **Start** menu, type `Anaconda Prompt`, and open it.
2. In File Explorer, open the project folder (the one that contains `stream_app.py`), click the address bar at the top, and copy the folder path (**Ctrl + C**).
3. In Anaconda Prompt, type `cd ` (with a space after it), paste the path (**Ctrl + V**, or right-click), wrap it in quotes, and press **Enter**. For example, if the folder is called `Final project` and sits on your Desktop:

```
cd "C:\Users\YourName\Desktop\Final project"
```

To check you're in the right place, type `dir` and press **Enter**. You should see `stream_app.py` and `requirements.txt` in the list.

### Step 4: Create the project environment

An environment is a private box for this project's Python version and libraries, so they don't interfere with anything else on your computer. The project needs **Python 3.12**. Run:

```
conda create -n backtest python=3.12 -y
```

This takes a minute or two. Wait until the blinking cursor comes back.

### Step 5: Turn on the environment

```
conda activate backtest
```

The start of the line changes from `(base)` to `(backtest)`. Do this step every time you open Anaconda Prompt to run the project.

### Step 6: Install the required libraries

```
pip install -r requirements.txt
```

This downloads the libraries listed in `requirements.txt`: Streamlit, yfinance, pandas-ta, Plotly, pandas and NumPy. It can take a few minutes. Wait until the text stops scrolling and the blinking cursor comes back.

### Final Step: Start the website

```
streamlit run stream_app.py
```

After a few seconds, your web browser opens the website automatically. If it doesn't, open your browser and go to **http://localhost:8501**.

The first time, Streamlit may ask for your email address in the window. You can skip it by pressing **Enter**. If Windows asks whether to allow Python through the firewall, click **Allow**.

**To stop the website:** click the Anaconda Prompt window and press **Ctrl + C**.

### Running it again later

You don't need to repeat the installation. Next time:
1. Open Anaconda Prompt and go to the project folder (Step 3).
2. Turn on the environment: `conda activate backtest` (Step 5).
3. Run `streamlit run stream_app.py` (Final Step).

## Team Contributions

| Name | Contribution |
| --- | --- |
| Jason Nguyen | Built the **Backtest page** (`app_pages/strat_display.py`) and the **Compare Strategies page** (`app_pages/compare.py`). This covers the sidebar inputs and input checks, downloading and cleaning the data, connecting the strategies to the backtest engine, the six metric cards, the candlestick, equity and drawdown charts, the trade log and CSV downloads, and ranking all 12 strategies side by side on the same data. |
| Thi Quyen Vo | Designed the **Introduction page** (`app_pages/introduction.py`), the welcome page that presents the project, the team and the platform's three goals: Backtest, Simulate and Manage Risk. |
| Thanh Liem Huynh | Created the **trading strategies** (`strategies.py`): the 12 strategies across five families, their indicator calculations with pandas-ta, their buy and sell rules, their sidebar inputs and their default settings. |
| Vo Hoang Dang | Built the **Live Simulator page** (`app_pages/live_sim.py`) for paper trading on recent intraday data, with Live and Replay modes, Start, Stop and Reset controls, automatic refresh, a live dashboard and a trade log. |

Each member wrote the section of the report covering the part they worked on.

---

## Dataset

The project uses market data from **Yahoo Finance**, downloaded with the free **yfinance** Python library. There is no fixed data file: the app downloads data live each time a user runs a backtest, so it works with any ticker available on Yahoo Finance (stocks, ETFs, indexes and cryptocurrencies such as `BTC-USD`). No account or API key is needed.

| Property | Details |
| --- | --- |
| Source | Yahoo Finance, through the `yfinance` library |
| Default period | The last **15 years**, counted back from today |
| Default interval | Daily bars (`1d`); weekly, monthly and intraday intervals are also available |
| Prices | **Adjusted** for dividends and stock splits, so returns compare fairly over time |
| Columns used | `Date`, `Open`, `High`, `Low`, `Close`, `Volume` (one row per bar) |
| Size | About 3,770 rows for 15 years of daily data on a US stock |

**What each column means**

| Column | Meaning |
| --- | --- |
| Date | The trading day (or time, for intraday bars) |
| Open | First price of the bar |
| High | Highest price of the bar |
| Low | Lowest price of the bar |
| Close | Last price of the bar |
| Volume | Number of shares (or units) traded during the bar |

**How the data is cleaned.** The raw download has 8 columns. The app cleans it in three steps before any strategy runs:
1. Keep only Open, High, Low, Close and Volume, and drop the Dividends, Stock Splits and Capital Gains columns, which are already built into the adjusted prices.
2. Remove the timezone from the dates, so they match the date pickers and charts.
3. Drop any row with a missing price.

**Interval limits.** Yahoo Finance keeps only recent history for short intervals: 1-minute data covers the last 7 days, 2- to 90-minute data the last 59 days, and hourly data the last 729 days. The app checks these limits before downloading.

**Live Simulator data.** The Live Simulator downloads only recent intraday data (the last 5 days of 1-minute bars, or the last month of 5- and 15-minute bars) and refreshes it every few seconds.
