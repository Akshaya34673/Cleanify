import React, { useState } from 'react';
import 'bootstrap/dist/css/bootstrap.min.css';
import './App.css';
import { autoCleanFile, manualCleanFile, getPreview, getEDA } from './api';

function App() {
  const [file, setFile] = useState(null);
  const [format, setFormat] = useState('csv');
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [message, setMessage] = useState('');
  const [preview, setPreview] = useState(null);
  const [eda, setEda] = useState(null);
  const [options, setOptions] = useState({
    missing_method: 'ml',
    missing_constant: 0,
    outlier_method: 'iqr',
    outlier_threshold: 1.5,
    remove_duplicates: true,
    transform_numeric: true,
    transform_text: true
  });

  const handlePreview = async () => {
    if (!file) {
      setMessage('Please select a file');
      return;
    }
    try {
      const formData = new FormData();
      formData.append('file', file);
      const response = await getPreview(formData);
      setPreview(response.data.preview);
      setMessage('Preview loaded');
    } catch (error) {
      setMessage(`Error: ${error.response?.data?.error || error.message}`);
    }
  };

  const handleEDA = async () => {
    if (!file) {
      setMessage('Please select a file');
      return;
    }
    try {
      const formData = new FormData();
      formData.append('file', file);
      const response = await getEDA(formData);
      setEda(response.data);
      setMessage('EDA loaded');
    } catch (error) {
      setMessage(`Error: ${error.response?.data?.error || error.message}`);
    }
  };

  const handleAutoClean = async () => {
    if (!file) {
      setMessage('Please select a file');
      return;
    }
    try {
      const response = await autoCleanFile(file, format);
      const blob = response.data;
      const url = window.URL.createObjectURL(blob);
      setDownloadUrl(url);
      setMessage('✅ File auto-cleaned successfully!');
    } catch (error) {
      setMessage(`Error: ${error.response?.data?.error || error.message}`);
    }
  };

  const handleManualClean = async () => {
    if (!file) {
      setMessage('Please select a file');
      return;
    }
    try {
      const response = await manualCleanFile(file, options, format);
      const blob = response.data;
      const url = window.URL.createObjectURL(blob);
      setDownloadUrl(url);
      setMessage('✅ File manually cleaned successfully!');
    } catch (error) {
      setMessage(`Error: ${error.response?.data?.error || error.message}`);
    }
  };

  return (
    <div className="container py-4">
      <h1 className="text-center mb-4">Data Cleaning Tool - Cleanify</h1>

      {/* Upload Section */}
      <div className="card shadow-sm p-3 mb-4">
        <h5 className="card-title">Upload Dataset</h5>
        <div className="d-flex align-items-center gap-3">
          <input
            type="file"
            className="form-control"
            accept=".csv"
            onChange={(e) => setFile(e.target.files[0])}
          />
          <button className="btn btn-primary" onClick={handlePreview}>Preview</button>
          <button className="btn btn-secondary" onClick={handleEDA}>Run EDA</button>
        </div>
      </div>

      {/* Preview */}
      {preview && (
        <div className="card shadow-sm p-3 mb-4">
          <h5 className="card-title">Preview</h5>
          <div className="table-responsive">
            <table className="table table-striped table-bordered">
              <thead className="table-light">
                <tr>
                  {Object.keys(preview[0]).map((col) => (
                    <th key={col}>{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {preview.map((row, idx) => (
                  <tr key={idx}>
                    {Object.values(row).map((val, i) => (
                      <td key={i}>{String(val)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* EDA */}
      {eda && (
        <div className="card shadow-sm p-3 mb-4">
          <h5 className="card-title">Exploratory Data Analysis (EDA)</h5>
          <p><strong>Columns:</strong> {eda.columns.join(', ')}</p>

          <h6>Missing Values (%)</h6>
          <ul className="list-group mb-3">
            {Object.entries(eda.missing).map(([col, val]) => (
              <li className="list-group-item" key={col}>
                {col}: {val.toFixed(2)}%
              </li>
            ))}
          </ul>

          <h6>Data Types</h6>
          <ul className="list-group mb-3">
            {Object.entries(eda.dtypes).map(([col, type]) => (
              <li className="list-group-item" key={col}>
                {col}: {type}
              </li>
            ))}
          </ul>

          <h6>Statistics</h6>
          <pre className="bg-light p-3 rounded">{JSON.stringify(eda.stats, null, 2)}</pre>
        </div>
      )}

      {/* Manual Cleaning Options */}
      <div className="card shadow-sm p-3 mb-4">
        <h5 className="card-title">Manual Cleaning Options</h5>

        <div className="row g-3">
          <div className="col-md-6">
            <label className="form-label">Missing Values Method</label>
            <select
              className="form-select"
              value={options.missing_method}
              onChange={(e) => setOptions({ ...options, missing_method: e.target.value })}
            >
              <option value="ml">ML (RandomForest)</option>
              <option value="mean">Mean</option>
              <option value="median">Median</option>
              <option value="mode">Mode</option>
              <option value="constant">Constant</option>
            </select>
            {options.missing_method === 'constant' && (
              <input
                type="number"
                className="form-control mt-2"
                value={options.missing_constant}
                onChange={(e) => setOptions({ ...options, missing_constant: parseFloat(e.target.value) || 0 })}
                placeholder="Constant value"
              />
            )}
          </div>

          <div className="col-md-6">
            <label className="form-label">Outlier Method</label>
            <select
              className="form-select"
              value={options.outlier_method}
              onChange={(e) => setOptions({ ...options, outlier_method: e.target.value })}
            >
              <option value="iqr">IQR</option>
              <option value="manual">Percentile (5th-95th)</option>
            </select>
            {options.outlier_method === 'iqr' && (
              <input
                type="number"
                className="form-control mt-2"
                value={options.outlier_threshold}
                onChange={(e) => setOptions({ ...options, outlier_threshold: parseFloat(e.target.value) || 1.5 })}
                placeholder="IQR Threshold"
                step="0.1"
                min="0.1"
              />
            )}
          </div>
        </div>

        <div className="form-check mt-3">
          <input
            className="form-check-input"
            type="checkbox"
            checked={options.remove_duplicates}
            onChange={(e) => setOptions({ ...options, remove_duplicates: e.target.checked })}
          />
          <label className="form-check-label">Remove Duplicates</label>
        </div>

        <div className="form-check">
          <input
            className="form-check-input"
            type="checkbox"
            checked={options.transform_numeric}
            onChange={(e) => setOptions({ ...options, transform_numeric: e.target.checked })}
          />
          <label className="form-check-label">Normalize Numeric Columns</label>
        </div>

        <div className="form-check">
          <input
            className="form-check-input"
            type="checkbox"
            checked={options.transform_text}
            onChange={(e) => setOptions({ ...options, transform_text: e.target.checked })}
          />
          <label className="form-check-label">Standardize Text Columns</label>
        </div>
      </div>

      {/* Download Options */}
      <div className="card shadow-sm p-3 mb-4">
        <h5 className="card-title">Download Options</h5>
        <div className="d-flex gap-3 align-items-center">
          <label className="form-label mb-0">Format:</label>
          <select
            className="form-select w-auto"
            value={format}
            onChange={(e) => setFormat(e.target.value)}
          >
            <option value="csv">CSV</option>
            <option value="json">JSON</option>
            <option value="excel">Excel</option>
          </select>
        </div>
      </div>

      {/* Actions */}
      <div className="d-flex gap-3 mb-4">
        <button className="btn btn-success" onClick={handleAutoClean}>Auto Clean</button>
        <button className="btn btn-warning" onClick={handleManualClean}>Manual Clean</button>
      </div>

      {/* Download Link */}
      {downloadUrl && (
        <a className="btn btn-outline-primary" href={downloadUrl} download={`cleaned_data.${format}`}>
          Download Cleaned File
        </a>
      )}

      {/* Status Message */}
      {message && <div className="alert alert-info mt-3">{message}</div>}
    </div>
  );
}

export default App;
