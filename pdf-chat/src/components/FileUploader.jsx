"use client";
import { useState } from "react";

export default function FileUploader({ onUploadSuccess }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    if (file.type !== "application/pdf") {
      setError("Please upload pdf file only");
      return;
    }
    setLoading(true);
    setError("");

    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await fetch("/api/upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) throw new Error("Upload failed");

      onUploadSuccess(file.name);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fileupload-section">
      <label className="cursor-pointer inline-block">
        <div
          className="border-2 border-dashed border-blue-300 
                        rounded-xl p-8 hover:border-blue-500 
                        hover:bg-blue-50 transition-all"
        >
          {loading ? (
            <div className="text-blue-500">Uploading...</div>
          ) : (
            <div>
              <div className="text-4xl mb-2">☁️</div>
              <p className="text-blue-600 font-medium">Click to upload PDF</p>
              <p className="text-gray-400 text-sm mt-1">PDF files only</p>
            </div>
          )}
          <input
            type="file"
            accept=".pdf"
            onChange={handleFileChange}
            className="hidden"
            disabled={loading}
          ></input>
        </div>
      </label>
      {error && <p className="text-red-500 text-sm mt-2">{error}</p>}
    </div>
  );
}
