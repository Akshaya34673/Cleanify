import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

export const uploadFile = async (formData) => {
  return await axios.post(`${API_URL}/api/upload`, formData, {
    responseType: 'blob',
  });
};

// 🔹 Auto Clean
export const autoCleanFile = async (file, format = "csv") => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("format", format);

  // no options => backend uses defaults (ML, IQR, normalization, etc.)
  return await axios.post(`${API_URL}/api/upload`, formData, {
    responseType: "blob",
  });
};

// 🔹 Manual Clean
export const manualCleanFile = async (file, options, format = "csv") => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("format", format);

  // send JSON options
  formData.append("options", JSON.stringify(options));

  return await axios.post(`${API_URL}/api/upload`, formData, {
    responseType: "blob",
  });
};

export const getPreview = async (formData) => {
  return await axios.post(`${API_URL}/api/preview`, formData);
};

export const getEDA = async (formData) => {
  return await axios.post(`${API_URL}/api/eda`, formData);
};
