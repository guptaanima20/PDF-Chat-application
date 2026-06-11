"use client";
import { useState, useRef, useCallback, useEffect } from "react";
import Message from "./Message";

export default function ChatBox() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hello! I've read your PDF. Ask me anything about it! 😊",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = useCallback(async () => {
    if (!input.trim() || loading) return;

    const userMessage = { role: "user", content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    // await new Promise((resolve) => setTimeout(resolve, 1000));
    // setMessages((prev) => [
    //   ...prev,
    //   {
    //     role: "assistant",
    //     content: `You asked: "${input}" — Backend coming soon!`,
    //   },
    // ]);
    // setLoading(false);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: input,
          history: messages,
        }),
      });

      const data = await response.json();

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Sorry, something went wrong. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }, [input, loading, messages]);

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };
  return (
    <div className="flex flex-col h-150">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-6">
        {messages.map((msg, index) => (
          <Message key={index} message={msg} />
        ))}

        {/* Loading indicator */}
        {loading && (
          <div className="flex justify-start mb-4">
            <div
              className="bg-gray-100 rounded-2xl rounded-bl-sm 
                            px-4 py-3"
            >
              <div className="flex gap-1">
                <div
                  className="w-2 h-2 bg-gray-400 rounded-full 
                                animate-bounce"
                />
                <div
                  className="w-2 h-2 bg-gray-400 rounded-full 
                                animate-bounce delay-100"
                />
                <div
                  className="w-2 h-2 bg-gray-400 rounded-full 
                                animate-bounce delay-200"
                />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Area */}
      <div className="border-t p-4">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your PDF..."
            className="flex-1 resize-none border border-gray-200 rounded-xl px-4 py-3 
                       text-sm focus:outline-none focus:ring-2 
                       focus:ring-blue-300 max-h-32 text-black"
            rows={1}
            disabled={loading}
          />
          <button
            onClick={sendMessage}
            disabled={loading || !input.trim()}
            className="bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 
                       text-white rounded-xl px-4 py-3 transition-colors
                       flex items-center gap-1"
          >
            {loading ? "..." : "Send →"}
          </button>
        </div>
        <p className="text-xs text-gray-400 mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}
