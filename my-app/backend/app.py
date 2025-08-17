from flask import Flask, request, send_file, jsonify
from flask_pymongo import PyMongo
from flask_cors import CORS
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.impute import SimpleImputer
import io
from datetime import datetime
import traceback
import json
from pymongo.errors import ServerSelectionTimeoutError, OperationFailure
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
mongo = PyMongo(app)
CORS(app, resources={r"/api/*": {"origins": Config.ALLOWED_ORIGINS}})

def clean_dataset(df, options=None):
    print("Starting clean_dataset with options:", options)  # Debug log
    if df.empty:
        return df
    df_cleaned = df.copy()
    options = options or {
        "missing_method": "ml",
        "missing_constant": 0,
        "outlier_method": "iqr",
        "outlier_threshold": 1.5,
        "remove_duplicates": True,
        "transform_numeric": True,
        "transform_text": True
    }

    # Initial imputation for NaN values to prepare for ML
    for column in df_cleaned.columns:
        if df_cleaned[column].isnull().sum() > 0:
            if df_cleaned[column].dtype in ['int64', 'float64']:
                imputer = SimpleImputer(strategy='mean')
                df_cleaned[column] = imputer.fit_transform(df_cleaned[[column]]).ravel()
            else:
                imputer = SimpleImputer(strategy='constant', fill_value='unknown')
                df_cleaned[column] = imputer.fit_transform(df_cleaned[[column]]).ravel()

    # Missing Values with ML or other methods
    for column in df_cleaned.columns:
        if df_cleaned[column].isnull().sum() > 0:
            print(f"Processing column {column} with method: {options['missing_method']}")  # Debug log
            if options["missing_method"] == "ml":
                if df_cleaned[column].dtype in ['int64', 'float64']:
                    non_null = df_cleaned[df_cleaned[column].notnull()]
                    null = df_cleaned[df_cleaned[column].isnull()]
                    if len(non_null) > 1 and len(null) > 0:
                        X_train = non_null.select_dtypes(include=['int64', 'float64']).drop(columns=[column], errors='ignore')
                        y_train = non_null[column]
                        X_test = null.select_dtypes(include=['int64', 'float64']).drop(columns=[column], errors='ignore')
                        if not X_train.empty and not X_test.empty and X_train.shape[1] > 0:
                            model = RandomForestRegressor(n_estimators=100, random_state=42)
                            model.fit(X_train, y_train)
                            predicted = model.predict(X_test)
                            df_cleaned.loc[df_cleaned[column].isnull(), column] = predicted
                        else:
                            df_cleaned[column].fillna(0, inplace=True)
                    else:
                        df_cleaned[column].fillna(0, inplace=True)
                else:
                    non_null = df_cleaned[df_cleaned[column].notnull()]
                    null = df_cleaned[df_cleaned[column].isnull()]
                    if len(non_null) > 1 and len(null) > 0:
                        le = LabelEncoder()
                        non_null[column] = le.fit_transform(non_null[column].astype(str))
                        X_train = non_null.select_dtypes(include=['int64', 'float64'])
                        y_train = non_null[column]
                        X_test = null.select_dtypes(include=['int64', 'float64'])
                        if not X_train.empty and not X_test.empty and X_train.shape[1] > 0:
                            model = RandomForestClassifier(n_estimators=100, random_state=42)
                            model.fit(X_train, y_train)
                            predicted = model.predict(X_test)
                            df_cleaned.loc[df_cleaned[column].isnull(), column] = le.inverse_transform(predicted)
                        else:
                            df_cleaned[column].fillna("unknown", inplace=True)
                    else:
                        df_cleaned[column].fillna("unknown", inplace=True)
            elif options["missing_method"] == "mean":
                if df_cleaned[column].dtype in ['int64', 'float64']:
                    df_cleaned[column].fillna(df_cleaned[column].mean(), inplace=True)
                else:
                    df_cleaned[column].fillna("unknown", inplace=True)
            elif options["missing_method"] == "median":
                if df_cleaned[column].dtype in ['int64', 'float64']:
                    df_cleaned[column].fillna(df_cleaned[column].median(), inplace=True)
                else:
                    df_cleaned[column].fillna("unknown", inplace=True)
            elif options["missing_method"] == "mode":
                df_cleaned[column].fillna(df_cleaned[column].mode()[0] if not df_cleaned[column].mode().empty else "unknown", inplace=True)
            elif options["missing_method"] == "constant":
                df_cleaned[column].fillna(options["missing_constant"], inplace=True)

    # Outliers
    print(f"Applying outlier method: {options['outlier_method']} with threshold: {options['outlier_threshold']}")  # Debug log
    if options["outlier_method"] == "iqr":
        for column in df_cleaned.select_dtypes(include=['int64', 'float64']).columns:
            Q1 = df_cleaned[column].quantile(0.25)
            Q3 = df_cleaned[column].quantile(0.75)
            IQR = Q3 - Q1
            if pd.notna(IQR) and IQR != 0:
                lower_bound = Q1 - options["outlier_threshold"] * IQR
                upper_bound = Q3 + options["outlier_threshold"] * IQR
                df_cleaned[column] = df_cleaned[column].clip(lower=lower_bound, upper=upper_bound)
    elif options["outlier_method"] == "manual":
        for column in df_cleaned.select_dtypes(include=['int64', 'float64']).columns:
            df_cleaned[column] = df_cleaned[column].clip(lower=df_cleaned[column].quantile(0.05, interpolation='nearest'),
                                                      upper=df_cleaned[column].quantile(0.95, interpolation='nearest'))

    # Duplicates
    if options["remove_duplicates"]:
        print("Removing duplicates...")  # Debug log
        df_cleaned = df_cleaned.drop_duplicates()

    # Transformations
    if options["transform_numeric"]:
        print("Normalizing numeric columns...")  # Debug log
        for column in df_cleaned.select_dtypes(include=['int64', 'float64']).columns:
            min_val = df_cleaned[column].min()
            max_val = df_cleaned[column].max()
            if max_val > min_val:
                df_cleaned[column] = (df_cleaned[column] - min_val) / (max_val - min_val)
            else:
                df_cleaned[column] = 0
    if options["transform_text"]:
        print("Standardizing text columns...")  # Debug log
        for column in df_cleaned.select_dtypes(include=['object']).columns:
            if column in df_cleaned and df_cleaned[column].dtype == 'object':
                df_cleaned[column] = df_cleaned[column].str.lower().str.strip()

    return df_cleaned

@app.route('/')
def index():
    return jsonify({'message': 'Data Cleaning Tool API'})

@app.route('/api/preview', methods=['POST'])
def preview():
    print("Starting preview request...")
    try:
        print("Checking file in request...")
        if 'file' not in request.files:
            print("No file uploaded")
            return jsonify({'error': 'No file uploaded'}), 400
        file = request.files['file']
        print(f"File received: {file.filename}, size: {file.content_length}")
        if not file.filename.endswith('.csv'):
            print("Invalid file type")
            return jsonify({'error': 'Please upload a CSV file'}), 400
        if file.content_length and file.content_length > Config.MAX_FILE_SIZE:
            print("File size exceeds limit")
            return jsonify({'error': 'File size exceeds 10MB limit'}), 400

        print("Reading CSV file...")
        df = pd.read_csv(file, nrows=5)
        print(f"Preview DataFrame shape: {df.shape}")
        return jsonify({'preview': df.to_dict(orient='records')})
    except Exception as e:
        print(f"Preview failed: {str(e)}")
        return jsonify({'error': f'Preview failed: {str(e)}'}), 400

@app.route('/api/eda', methods=['POST'])
def eda():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Please upload a CSV file'}), 400
        if file.content_length and file.content_length > Config.MAX_FILE_SIZE:
            return jsonify({'error': 'File size exceeds 10MB limit'}), 400
        df = pd.read_csv(file)
        if df.empty:
            return jsonify({'error': 'Uploaded file is empty'}), 400
        eda_info = {
            'columns': df.columns.tolist(),
            'stats': df.describe().to_dict() if not df.empty else {},
            'missing': (df.isnull().sum() / len(df) * 100).to_dict() if not df.empty else {},
            'dtypes': df.dtypes.astype(str).to_dict()
        }
        return jsonify(eda_info)
    except Exception as e:
        return jsonify({'error': f'EDA failed: {str(e)}'}), 400

@app.route('/api/upload', methods=['POST'])
def upload_file():
    print("Starting upload_file...")
    try:
        print("Checking file in request...")
        if 'file' not in request.files:
            print("No file uploaded")
            return jsonify({'error': 'No file uploaded'}), 400
        file = request.files['file']
        print(f"File received: {file.filename}, size: {file.content_length}")
        if not file.filename.endswith('.csv'):
            print("Invalid file type")
            return jsonify({'error': 'Please upload a CSV file'}), 400
        if file.content_length and file.content_length > Config.MAX_FILE_SIZE:
            print("File size exceeds limit")
            return jsonify({'error': 'File size exceeds 10MB limit'}), 400

        print("Reading CSV file...")
        df = pd.read_csv(file)
        print(f"DataFrame shape: {df.shape}, columns: {df.columns.tolist()}")
        if df.empty:
            print("Empty DataFrame")
            return jsonify({'error': 'Uploaded file is empty'}), 400

        print("Processing options...")
        options = request.form.get('options')
        default_options = {
            "missing_method": "ml",
            "missing_constant": 0,
            "outlier_method": "iqr",
            "outlier_threshold": 1.5,
            "remove_duplicates": True,
            "transform_numeric": True,
            "transform_text": True
        }
        if options:
            try:
                options = json.loads(options)
                print(f"Parsed options: {options}")
            except json.JSONDecodeError as e:
                print(f"Invalid JSON options: {str(e)}")
                return jsonify({'error': 'Invalid options format, expected JSON'}), 400
            options = {k: options.get(k, v) for k, v in default_options.items()}
            if not isinstance(options["outlier_threshold"], (int, float)) or options["outlier_threshold"] <= 0:
                options["outlier_threshold"] = 1.5
            if options["missing_method"] not in ["ml", "mean", "median", "mode", "constant"]:
                options["missing_method"] = "ml"
        else:
            options = default_options
            print("Using default options")

        print("Cleaning dataset...")
        df_cleaned = clean_dataset(df, options)
        print(f"Cleaned DataFrame shape: {df_cleaned.shape}")
        if df_cleaned.empty:
            print("Cleaned dataset is empty")
            return jsonify({'error': 'Data cleaning resulted in an empty dataset'}), 400

        print("Validating output format...")
        output_format = request.form.get('format', 'csv').lower()
        print(f"Requested format: {output_format}")
        if output_format not in ['csv', 'json', 'excel']:
            print("Invalid format")
            return jsonify({'error': 'Invalid format selected, use csv, json, or excel'}), 400

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'cleaned_data_{timestamp}'

        print("Testing MongoDB connection...")
        try:
            mongo.db.command('ping')
            print("MongoDB ping successful")
        except ServerSelectionTimeoutError as e:
            print(f"MongoDB connection error: {str(e)}")
            return jsonify({'error': 'Failed to connect to MongoDB'}), 503

        print("Inserting document into MongoDB...")
        result = mongo.db.datasets.insert_one({
            'original_filename': file.filename,
            'cleaned_filename': f'{filename}.{output_format}',
            'upload_time': datetime.utcnow(),
            'format': output_format
        })
        print(f"Inserted document with ID: {result.inserted_id}")

        print(f"Preparing {output_format} output...")
        if output_format == 'csv':
            output = io.StringIO()
            df_cleaned.to_csv(output, index=False)
            output.seek(0)
            return send_file(
                io.BytesIO(output.getvalue().encode('utf-8')),
                mimetype='text/csv',
                as_attachment=True,
                download_name=f'{filename}.csv'
            )
        elif output_format == 'json':
            output = io.StringIO()
            df_cleaned.to_json(output, orient='records', lines=True)
            output.seek(0)
            return send_file(
                io.BytesIO(output.getvalue().encode('utf-8')),
                mimetype='application/json',
                as_attachment=True,
                download_name=f'{filename}.json'
            )
        elif output_format == 'excel':
            try:
                output = io.BytesIO()
                df_cleaned.to_excel(output, index=False, engine='openpyxl')
                output.seek(0)
                return send_file(
                    output,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    as_attachment=True,
                    download_name=f'{filename}.xlsx'
                )
            except Exception as e:
                print(f"Excel export error: {str(e)}")
                return jsonify({'error': 'Excel export failed, ensure openpyxl is installed'}), 400
    except ServerSelectionTimeoutError as e:
        print(f"MongoDB connection error: {str(e)}")
        return jsonify({'error': f'MongoDB connection failed: {str(e)}'}), 503
    except OperationFailure as e:
        print(f"MongoDB operation error: {str(e)}")
        return jsonify({'error': f'MongoDB operation failed: {str(e)}'}), 503
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as e:
        print(f"CSV parsing error: {str(e)}")
        return jsonify({'error': f'Invalid CSV file: {str(e)}'}), 400
    except ValueError as e:
        print(f"Data processing error: {str(e)}")
        return jsonify({'error': f'Data processing error: {str(e)}'}), 400
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        traceback.print_exc()
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)