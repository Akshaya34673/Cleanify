Data Cleaning Tool

A machine learning-based data cleaning tool with a React frontend, Flask backend, and MongoDB database.

Features





Upload & Preview: Upload CSV files and view a preview.



EDA: Display basic statistics and missing value percentages.



Missing Values: Auto (ML) or manual (mean, median, mode, constant) fill.



Transformation: Normalize numeric columns, standardize text.



Outliers: Handle via IQR or percentile-based clipping.



Duplicates: Remove duplicates automatically or manually.



Export: Download in CSV, JSON, or Excel.



Auto/Manual Clean: One-click cleaning or customized options.

Setup

Backend





Navigate to backend/.



Create a virtual environment: python -m venv venv.



Activate it: source venv/bin/activate (Linux/Mac) or venv\Scripts\activate (Windows).



Install dependencies: pip install -r requirements.txt.



Run: python app.py.

Frontend





Navigate to frontend/.



Install dependencies: npm install.



Start: npm start.

MongoDB





Uses MongoDB Atlas with the provided connection string.



Database: data_cleaning_db, Collection: datasets.

Usage





Open http://localhost:3000.



Upload a CSV file, view preview/EDA, configure cleaning options, and download the cleaned dataset.