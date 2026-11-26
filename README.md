# Follow the Money — source code

This is the code and data snapshot used for the Follow the Money S&P 500
shareholder explorer and Concentration of Power section. It is a static
prototype, not a live data service. The included source data was gathered in
June 2026; constituent membership and positions may now be outdated.

## Open the app

Open `netlify-publish/index.html` in a modern browser. It includes the dataset and analysis
inside the file. Internet access is needed for the ECharts and SheetJS libraries
loaded from a CDN, and for the optional web fonts. The Excel download button
requires SheetJS to load.

## Regenerate the app from the included data

Requires Python 3. From this folder run:

```sh
python3 ftm_analysis.py
python3 generate_app2.py
```

The first command overwrites `ftm_analysis.json` using `ftm_data.json`; the
second overwrites `netlify-publish/index.html`. Edit the Python files to change the analysis
or the HTML/CSS/JavaScript app. Make backup copies first if you want to retain
the supplied versions.

## Optional: regenerate the Excel workbook

Install the dependency and run:

```sh
python3 -m pip install openpyxl
python3 build_excel.py
```

This writes `Follow_the_Money_SP500.xlsx`. The app's Excel button independently
creates a workbook in the browser; it may differ in formatting and precision.

## Data collection scripts (experimental)

`ftm_lib.py` and `ftm_run.py` parse the included saved Wikipedia constituent
page and query Nasdaq's institutional-holdings endpoint. `patch_bfb.py`
tries a Yahoo Finance request for Brown-Forman and changes the local dataset.
They need `beautifulsoup4`, `lxml`, and the `curl` executable. The included
constituent page is a historical snapshot, so running the collector unchanged
does not refresh S&P 500 membership. External endpoints can change or block
requests; data availability, terms, and reliability have not been verified
for future use. Running the collector overwrites `ftm_data.json`, and its
output may differ from the included data. Work on copies.

## Important interpretation and limitations

* The figures are a snapshot of reported positions with mixed report dates,
  not real-time holdings. Most companies include only the top 25 listed
  institutional positions; Brown-Forman includes ten from Yahoo Finance.
* The parent-company grouping is a name-based heuristic. For each company, it
  chooses the largest reported position among matched names to try to reduce
  duplicate counting. This does **not** establish that positions overlap,
  fully remove double counting, or represent a definitive consolidated stake.
  Shares, percentages, rankings, aggregate values, and common-ownership
  metrics therefore need independent validation before relying on them.
* Missing holdings are not necessarily zero; the top-25 cutoff can omit a
  position. Share classes and differences in filing dates may also affect totals.
* Fund managers may manage shares for clients; reported shareholdings do not
  establish beneficial ownership, unified voting control, or actual influence.
  The original interface uses stronger wording in places; treat its claims as
  provisional rather than independently verified facts.

## Files

- `netlify-publish/index.html`: self-contained app content and embedded data (external CDN libraries).
- `generate_app2.py`: HTML, styles, JavaScript, and app-generation script.
- `ftm_data.json`: original holdings dataset.
- `ftm_analysis.py`, `ftm_analysis.json`: concentration calculations and output.
- `ftm_lib.py`, `ftm_run.py`, `patch_bfb.py`: original data collection scripts.
- `sp500_wiki.html`: saved constituent page used by the collector.
- `build_excel.py`: standalone workbook generator.

No browser cookies or credentials are included.
