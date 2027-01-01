
import { useEffect, useState } from "react";
import {
  CloudSun,
  Cloud,
  Sun,
  CloudRain,
  Send,
  Plus,
  MessageSquare,
  History,
  Settings,
  MapPin,
  Sparkles,
  Menu,
  X,
  ArrowUpRight,
  Code2,
  UserRound,
  Wind,
  ThermometerSun,
} from "lucide-react";
import "./App.css";

const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const suggestions = [
  {
    icon: Sun,
    title: "Current weather",
    description: "What's the weather like in Hyderabad?",
    color: "sun",
  },
  {
    icon: CloudRain,
    title: "Rain forecast",
    description: "Will it rain in Vijayawada tomorrow?",
    color: "rain",
  },
  {
    icon: CloudSun,
    title: "7-day forecast",
    description: "Show me the weather for London next week.",
    color: "forecast",
  },
  {
    icon: Wind,
    title: "Weather conditions",
    description: "Tell me about wind and humidity in Mumbai.",
    color: "wind",
  },
];

function App() {
  const [question, setQuestion] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [showPromptSuggestions, setShowPromptSuggestions] =
    useState(false);

  const [conversations, setConversations] = useState([]);
  const [isLoadingConversations, setIsLoadingConversations] =
    useState(false);
  const [isOpeningConversation, setIsOpeningConversation] =
    useState(false);

  // Fetch saved conversations from the backend.
  const fetchConversations = async () => {
    setIsLoadingConversations(true);

    try {
      const response = await fetch(
        `${API_BASE_URL}/conversations?limit=20`
      );

      if (!response.ok) {
        throw new Error("Could not load conversations.");
      }

      const data = await response.json();

      setConversations(data.conversations || []);
    } catch (error) {
      console.error("Failed to load conversations:", error);
    } finally {
      setIsLoadingConversations(false);
    }
  };

  // Load conversation history when the app starts.
  useEffect(() => {
    fetchConversations();
  }, []);

  // Send a new message or continue an existing conversation.
  const handleSend = async () => {
    const trimmedQuestion = question.trim();

    if (
      !trimmedQuestion ||
      isLoading ||
      isOpeningConversation
    ) {
      return;
    }

    setMessages((previous) => [
      ...previous,
      { role: "user", text: trimmedQuestion },
    ]);

    setQuestion("");
    setShowPromptSuggestions(false);
    setIsLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: trimmedQuestion,
          session_id: sessionId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || "Unable to get a response."
        );
      }

      setSessionId(data.session_id);

      setMessages((previous) => [
        ...previous,
        { role: "assistant", text: data.answer },
      ]);

      // Refresh recent conversations after a successful response.
      await fetchConversations();
    } catch (error) {
      console.error("Chat request failed:", error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text:
            error.message ||
            "Something went wrong. Please check your connection and try again.",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  // Fill the input with a suggested question.
  const handleSuggestion = (prompt) => {
    setQuestion(prompt);
    setShowPromptSuggestions(false);
  };

  // Start a new conversation without deleting saved history.
  const handleNewConversation = () => {
    if (isLoading || isOpeningConversation) return;

    setMessages([]);
    setQuestion("");
    setSessionId(null);
    setSidebarOpen(false);
    setShowPromptSuggestions(false);
  };

  // Open a previously saved conversation.
  const handleOpenConversation = async (selectedSessionId) => {
    if (
      isLoading ||
      isOpeningConversation ||
      selectedSessionId === sessionId
    ) {
      setSidebarOpen(false);
      return;
    }

    setIsOpeningConversation(true);
    setSidebarOpen(false);
    setShowPromptSuggestions(false);
    setQuestion("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/conversations/${selectedSessionId}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not open this conversation."
        );
      }

      setSessionId(data.session_id);
      setMessages(data.messages || []);
    } catch (error) {
      console.error("Failed to open conversation:", error);
      window.alert(error.message);
    } finally {
      setIsOpeningConversation(false);
    }
  };

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <div
          className="mobile-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-top">
          <div className="brand">
            <div className="brand-icon">
              <img src="/atmos-mark.svg" alt="Atmos AI logo" />
            </div>
            <div>
              <h2>Atmos AI</h2>
              <span>WEATHER INTELLIGENCE</span>
            </div>
          </div>

          <button
            className="icon-button mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>
        </div>

        <button
          className="new-chat-button"
          onClick={handleNewConversation}
          disabled={isLoading || isOpeningConversation}
        >
          <Plus size={19} />
          <span>New conversation</span>
        </button>

        <div className="sidebar-section">
          <div className="sidebar-label">
            <span>WORKSPACE</span>
          </div>

          <button
            className="sidebar-link active"
            onClick={handleNewConversation}
          >
            <MessageSquare size={17} />
            <span>Weather assistant</span>
          </button>

          <button
            className="sidebar-link"
            onClick={fetchConversations}
            disabled={isLoadingConversations}
          >
            <History size={17} />
            <span>Recent conversations</span>
          </button>
        </div>

        <div className="sidebar-history">
          <div className="sidebar-label">
            <span>RECENT</span>
          </div>

          {isLoadingConversations ? (
            <div className="empty-history">
              <History size={18} />
              <p>Loading conversations...</p>
            </div>
          ) : conversations.length === 0 ? (
            <div className="empty-history">
              <MessageSquare size={18} />
              <p>Your conversations will appear here.</p>
            </div>
          ) : (
            <div className="sidebar-history-list">
              {conversations.map((conversation) => (
                <button
                  key={conversation.session_id}
                  className={`sidebar-link history-item ${
                    sessionId === conversation.session_id
                      ? "active"
                      : ""
                  }`}
                  onClick={() =>
                    handleOpenConversation(conversation.session_id)
                  }
                  disabled={isLoading || isOpeningConversation}
                  title={conversation.title}
                >
                  <MessageSquare size={16} />
                  <span>{conversation.title}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-profile">
            <div className="profile-avatar">R</div>
            <div className="profile-info">
              <strong>Weather Explorer</strong>
              <span>Personal workspace</span>
            </div>
            <Settings size={17} className="profile-settings" />
          </div>
          <div className="sidebar-version">POWERED BY GEMINI AI</div>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button menu-button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <Menu size={21} />
            </button>
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-divider">/</span>
              <strong>Weather Assistant</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="status-indicator">
              <span className="status-dot" />
              AI ASSISTANT
            </div>
            <a
              className="topbar-icon"
              href="https://github.com/yedupatirohan/ai-weather-assistant"
              target="_blank"
              rel="noreferrer"
              aria-label="GitHub repository"
            >
              <Code2 size={19} />
            </a>
            <a
              className="topbar-icon"
              href="https://www.linkedin.com/in/yedupatirohan/"
              target="_blank"
              rel="noreferrer"
              aria-label="LinkedIn profile"
            >
              <UserRound size={19} />
            </a>
          </div>
        </header>

        <section className="workspace">
          {isOpeningConversation ? (
            <div className="welcome-content">
              <div className="welcome-pill">
                <History size={14} />
                <span>LOADING CONVERSATION</span>
              </div>
              <h1>Restoring your conversation...</h1>
            </div>
          ) : messages.length === 0 && !isLoading ? (
            <div className="welcome-content">
              <div className="welcome-pill">
                <Sparkles size={14} />
                <span>YOUR PERSONAL AI WEATHER COMPANION</span>
              </div>

              <div className="hero-illustration">
                <div className="hero-glow" />
                <div className="hero-orbit orbit-one" />
                <div className="hero-orbit orbit-two" />
                <div className="hero-cloud">
                  <Sun className="hero-sun" size={72} />
                  <Cloud className="hero-cloud-icon" size={100} />
                </div>
                <div className="floating-card floating-temp">
                  <ThermometerSun size={17} />
                  <span>Weather insights</span>
                </div>
                <div className="floating-card floating-location">
                  <MapPin size={16} />
                  <span>Any location</span>
                </div>
              </div>

              <h1>
                Weather, made
                <br />
                <span>intelligent.</span>
              </h1>

              <p className="welcome-description">
                Ask about any city, explore forecasts, and get clear weather
                insights through a simple conversation with AI.
              </p>

              <div className="suggestion-heading">
                <div>
                  <Sparkles size={16} />
                  <span>TRY ASKING</span>
                </div>
                <span className="suggestion-caption">
                  Choose a prompt to get started
                </span>
              </div>

              <div className="suggestion-grid">
                {suggestions.map((item) => {
                  const Icon = item.icon;

                  return (
                    <button
                      className="suggestion-card"
                      key={item.title}
                      onClick={() => handleSuggestion(item.description)}
                    >
                      <div className={`suggestion-icon ${item.color}`}>
                        <Icon size={20} />
                      </div>
                      <div className="suggestion-copy">
                        <strong>{item.title}</strong>
                        <span>{item.description}</span>
                      </div>
                      <ArrowUpRight
                        className="suggestion-arrow"
                        size={17}
                      />
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="conversation-content">
              <div className="conversation-heading">
                <span className="conversation-eyebrow">CONVERSATION</span>
                <h2>Let's explore the weather.</h2>
              </div>

              {messages.map((message, index) => (
                <div
                  className={`message-row ${message.role}`}
                  key={`${index}-${message.role}`}
                >
                  <div className="message-avatar">
                    {message.role === "assistant" ? (
                      <CloudSun size={19} />
                    ) : (
                      "R"
                    )}
                  </div>
                  <div className="message-content">
                    <span className="message-author">
                      {message.role === "assistant" ? "Atmos AI" : "You"}
                    </span>
                    <p>{message.text}</p>
                  </div>
                </div>
              ))}

              {isLoading && (
                <div className="message-row assistant">
                  <div className="message-avatar">
                    <CloudSun size={19} />
                  </div>
                  <div className="message-content">
                    <span className="message-author">Atmos AI</span>
                    <p aria-live="polite">Checking the weather...</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        <footer className="composer-area">
          <div className="composer">
            <div className="composer-input-row">
              <button
                type="button"
                className="composer-sparkle"
                onClick={() =>
                  setShowPromptSuggestions((previous) => !previous)
                }
                aria-label="Show suggested prompts"
                aria-expanded={showPromptSuggestions}
                title="Suggested prompts"
              >
                <Sparkles size={19} />
              </button>

              <input
                type="text"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") handleSend();
                }}
                placeholder="Ask about weather anywhere in the world..."
                aria-label="Ask a weather question"
                disabled={isLoading || isOpeningConversation}
              />

              <button
                className="send-button"
                onClick={handleSend}
                disabled={
                  !question.trim() ||
                  isLoading ||
                  isOpeningConversation
                }
                aria-label="Send message"
              >
                <Send size={18} />
              </button>
            </div>

            {showPromptSuggestions && (
              <div
                style={{
                  display: "grid",
                  gap: "8px",
                  padding: "12px",
                  borderTop: "1px solid rgba(255,255,255,0.08)",
                }}
              >
                <span
                  style={{
                    fontSize: "11px",
                    letterSpacing: "1px",
                    color: "#9ba9bd",
                    fontWeight: 600,
                  }}
                >
                  SUGGESTED QUESTIONS
                </span>

                {suggestions.map((item) => (
                  <button
                    key={item.title}
                    type="button"
                    onClick={() => handleSuggestion(item.description)}
                    style={{
                      background: "rgba(255,255,255,0.04)",
                      border: "1px solid rgba(255,255,255,0.08)",
                      borderRadius: "8px",
                      padding: "10px 12px",
                      color: "#e2e8f0",
                      textAlign: "left",
                      cursor: "pointer",
                      fontSize: "13px",
                    }}
                  >
                    {item.description}
                  </button>
                ))}
              </div>
            )}

            <div className="composer-bottom">
              <span>
                <span className="composer-dot" />
                Gemini AI Â· Open-Meteo
              </span>
              <span>AI can make mistakes. Verify important information.</span>
            </div>
          </div>

          <div className="footer-note">
            Designed for clearer weather decisions.
          </div>
        </footer>
      </main>
    </div>
  );
}

export default App;

