# Trucking Fuel Price

Retail diesel 0.05S-II and gasoline RON 95-III prices in Vietnam, from Petrolimex. This is an independent page, not run by Petrolimex.

**Open the page: https://trucking-fuel-price.github.io**

- `index.html`: the page and its price data, one line per price change
- `backup/`: Excel exports, one per update
- `.github/workflows/update.yml`: checks for new prices every day
- `tools/fetch.py`: reads the Petrolimex price list
- `tools/news.py`: collects recent headlines from news feeds
- `tools/update.py`: adds a price change or records a check
- `tools/backup.py`: saves the Excel export into `backup/`
- `lib/`: ExcelJS and JSZip, used by the export, with their licences
