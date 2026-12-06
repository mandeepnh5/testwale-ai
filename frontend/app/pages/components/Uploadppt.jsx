import React, { useState } from 'react';
import Navbar2 from './Navbar2';
import Footer from './Footer';
import ReactMarkdown from 'react-markdown';

function Uploadppt() {
  const [file, setFile] = useState(null);
  const [userId, setUserId] = useState(null);
  const [chatHistory, setChatHistory] = useState([
    { sender: 'bot', text: 'Hi! Upload a PPT and ask me anything about it.' }
  ]);
  const [userInput, setUserInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const handleFileChange = async (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;

    const allowedTypes = [
      "application/vnd.ms-powerpoint", // .ppt
      "application/vnd.openxmlformats-officedocument.presentationml.presentation", // .pptx
      "application/pdf" // .pdf
    ];

    if (!allowedTypes.includes(selectedFile.type)) {
      alert("⚠️ Only PPT, PPTX, or PDF files are allowed.");
      return;
    }

    setFile(selectedFile);
    setUploading(true); // Start upload loading

    const formData = new FormData();
    formData.append("ppt", selectedFile);
    if (userId) formData.append("user_id", userId);

    try {
      console.log("📤 Starting file upload...");
      const res = await fetch("/api/proxy/api/upload", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        alert("Upload failed");
        setUploading(false);
        return;
      }

      const data = await res.json();
      setUserId(data.userId);
      console.log("✅ Uploaded:", data.filename);
      console.log("🆔 Received userId:", data.userId);
      
      // Show success message in chat
      setChatHistory((prev) => [...prev, { 
        sender: 'bot', 
        text: `✅ Successfully uploaded "${data.filename}"! You can now ask me questions about it.` 
      }]);
      
    } catch (error) {
      console.error("Upload error:", error);
      alert("Upload failed. Please try again.");
    } finally {
      setUploading(false); // End upload loading
    }
  };

  const handleSend = async () => {
    if (!file) {
      alert("⚠️ Please upload a PPT before starting the chat.");
      return;
    }

    if (uploading) {
      alert("⚠️ Please wait for the file upload to complete.");
      return;
    }

    if (!userId) {
      alert("⚠️ User ID not found. Please re-upload your file.");
      return;
    }

    if (!userInput.trim()) return;

    setChatHistory((prev) => [...prev, { sender: 'user', text: userInput }]);
    setLoading(true);

    const requestBody = {
      user_id: userId,
      message: userInput,
    };

    console.log('Sending chat request:', requestBody);
    console.log('🆔 Current userId:', userId);

    try {
      const res = await fetch("/api/proxy/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(requestBody),
      });

      console.log('Chat response status:', res.status);

      if (!res.ok) {
        const errorText = await res.text();
        console.error('Chat error response:', errorText);
        throw new Error(`Server error: ${res.status}`);
      }

      const data = await res.json();
      console.log('Chat response data:', data);
      setChatHistory((prev) => [...prev, { sender: 'bot', text: data.response }]);
    } catch (error) {
      console.error("Chat error:", error);
      setChatHistory((prev) => [...prev, { sender: 'bot', text: "⚠️ Failed to get a response from server." }]);
    }

    setUserInput('');
    setLoading(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSend();
  };

  return (
    <>
      <Navbar2 />
      <div className="flex flex-col bg-[#F4F8FB] min-h-screen items-center px-4 py-6">
        <div className="w-full max-w-5xl flex flex-col md:flex-row justify-between items-center mb-8 m-20">
          <div>
            <h1 className="text-3xl md:text-4xl font-bold text-[#001E32] mb-2">Talking PPT</h1>
            <p className="text-[#333] text-sm md:text-base max-w-xl">
              Upload a PPT and ask any questions related to it.
            </p>
            <p className="text-[#001E32] font-semibold text-2xl mt-6">Hello</p>
          </div>
          <img src="/images/pptask.png" alt="PPT" className="w-[200px] mt-6 md:mt-0" />
        </div>

        <hr className="w-full max-w-5xl border-t-[2px] border-[#000000] my-6" />

        <div className="flex flex-col items-center mt-6">
          <label htmlFor="file-upload" className={`cursor-pointer border border-white rounded-lg w-[200px] h-[180px] flex flex-col items-center justify-center transition hover:scale-105 ${
            uploading ? 'bg-blue-500 opacity-75 cursor-not-allowed' : 
            file && userId ? 'bg-green-600' : 'bg-[#001E32]'
          }`}>
            {uploading ? (
              <>
                <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-white mb-2"></div>
                <p className="text-white text-sm text-center px-2">Uploading...</p>
              </>
            ) : file && userId ? (
              <>
                <svg xmlns="http://www.w3.org/2000/svg" className="h-10 w-10 text-white mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <p className="text-white text-xs text-center px-2">
                  ✅ {file.name}
                </p>
                <p className="text-white text-xs text-center px-2 mt-1 opacity-75">
                  Click to upload new file
                </p>
              </>
            ) : (
              <>
                <svg xmlns="http://www.w3.org/2000/svg" className="h-10 w-10 text-white mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
                <p className="text-white text-sm text-center px-2">Upload your PPT Here</p>
              </>
            )}
            <input 
              id="file-upload" 
              type="file" 
              className="hidden" 
              onChange={handleFileChange} 
              disabled={uploading}
            />
          </label>
          
          {uploading && (
            <div className="mt-4 text-center">
              <p className="text-[#001E32] text-sm">Please wait while your file is being uploaded...</p>
              <p className="text-gray-600 text-xs mt-1">Do not refresh the page</p>
            </div>
          )}
          
          {file && userId && !uploading && (
            <div className="mt-4 text-center">
              <p className="text-green-600 text-sm font-semibold">✅ File uploaded successfully!</p>
              <p className="text-gray-600 text-xs mt-1">You can now chat with your document</p>
            </div>
          )}
        </div>

        {/* Chatbox UI */}
        <div className="w-full max-w-full md:max-w-2xl bg-white rounded-lg shadow-md mt-10 p-2 md:p-4 flex flex-col items-stretch">
          <h2 className="text-lg md:text-xl font-bold mb-2 text-[#001E32]">Chat with your PPT</h2>
          <div className="flex-1 overflow-y-auto h-48 md:h-80 border rounded p-2 mb-2 bg-[#F4F8FB]">
            {chatHistory.map((msg, idx) => (
              <div key={idx} className={`mb-2 flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`px-3 py-2 rounded-lg max-w-xs ${msg.sender === 'user' ? 'bg-[#001E32] text-white' : 'bg-gray-200 text-gray-900'}`}>
                  <ReactMarkdown>{msg.text}</ReactMarkdown>
                </div>
              </div>
            ))}
            {loading && (
              <div className="mb-2 flex justify-start">
                <div className="px-3 py-2 rounded-lg bg-gray-200 text-gray-900 animate-pulse">Thinking...</div>
              </div>
            )}
            {uploading && (
              <div className="mb-2 flex justify-start">
                <div className="px-3 py-2 rounded-lg bg-blue-100 text-blue-900 flex items-center">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-900 mr-2"></div>
                  Uploading your file...
                </div>
              </div>
            )}
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              className={`flex-1 border rounded px-3 py-2 focus:outline-none focus:ring text-[#001E32] placeholder-[#001E32] ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
              placeholder={uploading ? "Please wait for upload to complete..." : "Ask something about your PPT..."}
              value={userInput}
              onChange={e => setUserInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={loading || uploading}
            />
            <button
              className={`bg-[#001E32] text-white px-4 py-2 rounded hover:bg-[#003366] ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
              onClick={handleSend}
              disabled={loading || uploading || !userInput.trim()}
            >
              {uploading ? "Uploading..." : "Send"}
            </button>
          </div>
        </div>
      </div>
      <Footer />
    </>
  );
}

export default Uploadppt;
