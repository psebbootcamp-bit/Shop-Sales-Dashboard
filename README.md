# Shop Sales Analysis Project

A beginner-friendly Python project that cleans customer/order CSV files, stores cleaned records in SQLite, creates charts, and displays an interactive Streamlit dashboard.

## 1. Open in VS Code
Open this project folder (the folder containing `pipeline.py` and `app.py`) in VS Code.

## 2. Create and activate a virtual environment (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, run this for the current terminal and activate again:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Install packages
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run the data-cleaning pipeline
Make sure `data/raw/customers.csv` and `data/raw/orders.csv` exist, then run:
```powershell
python pipeline.py
```
This creates `data/clean/orders_clean.csv`, `data/clean/rejected_orders.csv`, `data/shop.db`, `charts/`, and `quality_report.txt`.

## 5. Start the dashboard
```powershell
streamlit run app.py
```
Streamlit will print a local URL (usually http://localhost:8501). Open it in your browser.

## Required CSV columns
`customers.csv`: `customer_id`, `city` (other customer columns are retained).

`orders.csv`: `order_id`, `customer_id`, `category`, `qty`, `price`, `rating`, `order_date`, `delivery_days`.

The included sample data is for testing. Replace it with your own CSVs while keeping these column names.
