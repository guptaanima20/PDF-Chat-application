// // src/app/page.jsx
"use client";
import { useState } from "react";
import FileUploader from "@/components/FileUploader";
import ChatBox from "@/components/ChatBox";

export default function Home() {
  const [isPdfUploaded, setIsPdfUploaded] = useState(false);
  const [pdfName, setPdfName] = useState("");

  const handleUploadSuccess = (name) => {
    setIsPdfUploaded(true);
    setPdfName(name);
  };

  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <h1 className="text-2xl font-bold text-blue-600">📄 PDF Chat App</h1>
          <p className="text-gray-500 text-sm">
            Upload a PDF and chat with it using AI
          </p>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-4xl mx-auto px-4 py-8">
        {!isPdfUploaded ? (
          /* Upload Section */
          <div className="bg-white rounded-xl shadow p-8 text-center">
            <div className="text-6xl mb-4">📁</div>
            <h2 className="text-xl font-semibold mb-2">Upload your PDF</h2>
            <p className="text-gray-500 mb-6">
              Upload any PDF document and start asking questions
            </p>
            <FileUploader onUploadSuccess={handleUploadSuccess} />
          </div>
        ) : (
          /* Chat Section */
          <div className="bg-white rounded-xl shadow">
            {/* PDF Name Bar */}
            <div
              className="bg-blue-50 px-6 py-3 rounded-t-xl
                            border-b flex items-center gap-2"
            >
              <span className="text-blue-600">📄</span>
              <span className="text-blue-700 font-medium text-sm">
                {pdfName}
              </span>
              <button
                onClick={() => {
                  setIsPdfUploaded(false);
                  setPdfName("");
                }}
                className="ml-auto text-gray-400 hover:text-red-500
                           text-sm"
              >
                ✕ Remove
              </button>
            </div>
            <ChatBox />
          </div>
        )}
      </div>
    </main>
  );
}
