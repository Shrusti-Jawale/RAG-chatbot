import { useState, useEffect, useRef } from "react";
import axios from "axios";
import {
  FaPaperclip,
  FaPaperPlane,
  FaHistory,
  FaTimes,
  FaRobot,
  FaUser,
} from "react-icons/fa";
import "../App.css";

function Chatbot() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [files, setFiles] = useState([]);
  const [history, setHistory] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleFileSelect = async (e) => {
    const selectedFiles = Array.from(e.target.files);

    for (let file of selectedFiles) {
      if (files.find((f) => f.name === file.name)) continue;

      const formData = new FormData();
      formData.append("file", file);

      try {
        await axios.post("http://127.0.0.1:8000/upload", formData);
        setFiles((prev) => [...prev, file]);
      } catch (err) {
        console.error("Upload failed for:", file.name);
      }
    }
  };

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMsg = { sender: "user", text: input };
    setMessages((prev) => [...prev, userMsg]);
    const currentInput = input;
    setInput(""); 
    setLoading(true);

    try {
      const selectedDocs = files.map((f) => f.name);

      const res = await axios.post("http://127.0.0.1:8000/ask", null, {
        params: {
          query: currentInput,
          selected_docs: selectedDocs.length > 0 ? selectedDocs : null,
        },
      });

      const botMsg = { sender: "bot", text: res.data.answer };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          sender: "bot",
          text: "Sorry, I encountered an error processing that request.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const loadHistory = async () => {
    try {
      const res = await axios.get("http://127.0.0.1:8000/history");
      setHistory(res.data || []);
      setSidebarOpen(true);
    } catch (err) {
      console.error("Could not load history");
    }
  };

  return (
    <div className="container">
      {sidebarOpen && (
        <div className="sidebar">
          <div className="sidebar-header">
            <h3>Recent Activity</h3>
            <FaTimes
              className="close-sidebar"
              onClick={() => setSidebarOpen(false)}
            />
          </div>

          {history.length === 0 && (
            <p className="no-history">No recent chats</p>
          )}

          <div className="history-list">
            {history.map((h, i) => (
              <div key={i} className="history-item">
                <div className="hist-q">
                  <strong>Q:</strong> {h.question}
                </div>
                <div className="hist-a">{h.answer.substring(0, 60)}...</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="chat-area">
        <FaHistory className="history-toggle" onClick={loadHistory} />

        <div className="messages-container">
          {messages.length === 0 && (
            <div className="empty-state">
              <div className="bot-icon-large">
                <FaRobot />
              </div>
              <h2>Resume Intelligence</h2>
              <p>
                Upload PDFs to analyze candidates, compare skills, and query
                experience.
              </p>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`message-row ${msg.sender}`}>
              <div className="avatar">
                {msg.sender === "user" ? <FaUser /> : <FaRobot />}
              </div>
              <div className="message-bubble">{msg.text}</div>
            </div>
          ))}

          {loading && (
            <div className="message-row bot">
              <div className="avatar">
                <FaRobot />
              </div>
              <div className="message-bubble typing-dots">
                <span>.</span>
                <span>.</span>
                <span>.</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="input-wrapper">
          <div className="file-chips-container">
            {files.map((f, i) => (
              <div key={i} className="file-chip">
                <span className="file-name">{f.name}</span>
                <FaTimes
                  className="remove-file"
                  onClick={() => removeFile(i)}
                />
              </div>
            ))}
          </div>

          <div className="input-card">
            <div className="input-row">
              <label className="icon-btn">
                <FaPaperclip />
                <input
                  type="file"
                  multiple
                  hidden
                  onChange={handleFileSelect}
                  accept=".pdf"
                />
              </label>

              <input
                placeholder="Ask about candidates (e.g., 'What is his Python experience?')..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
              />

              <div
                className={`send-btn ${input.trim() ? "active" : ""}`}
                onClick={sendMessage}
              >
                <FaPaperPlane />
              </div>
            </div>
          </div>
          <div className="disclaimer">
            AI can make mistakes. Verify important details.
          </div>
        </div>
      </div>
    </div>
  );
}

export default Chatbot;
