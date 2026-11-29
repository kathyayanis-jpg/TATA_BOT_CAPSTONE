# Tata Play Capstone Project
This project checks raw CSV data for mistekes and cleans it up , and saves the clean data into a SQLite database (`data/tataplay.db`).

## Files in Tata_bot_capstone folder
- `generate_data.py` - creates the raw CSV files inside `data/raw/`
- `mock_llm.py` - helper file for bot responses
- `pipeln/Audit_.py` - finds problems in the raw CSV files
- `pipeln/build_db.py` - cleans the CSV files and saves them into SQLite
- `requirements.txt` - lists the Python libraries needed to run the code.

## What Problems Found & Fixed
1. **Duplicate rows** - remove repeated rows in `subscribers` and `recharges`.
2. **Messy city names** - fixed old/short names like `madras`, `bombay`, `hyd`, and `bangalore` into proper city names.
3. **Yes/No values** - made `auto_renew` clean (`Yes` or `No`).
4. **Wrong ages & blanks** - removed ages `<= 0` or `> 120` and filled blank `payment_mode` values with `"Unknown"`.
5. **Recharge amounts & IDs** - removed `"INR "` from `amount_inr`, made `status` lowercase, and kept only valid `subscriber_id` rows.

## Final Row Counts in SQLite
- `plans`: 6 rows
- `subscribers`: 2400 rows
- `recharges`: 12985 rows
- `tickets`: 150 rows

## How to Run This Project
1. Open terminal in this folder and turn on your virtual environment:
   `.\venv\Scripts\Activate.ps1`
2. Install required libraries:
   `pip install -r requirements.txt`
3. Run the audit script:
   `python pipeln/Audit_.py`
4. Build the database:
   `python pipeln/build_db.py`
