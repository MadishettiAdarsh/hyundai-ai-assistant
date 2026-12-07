import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import {
  Send,
  Plus,
  Trash2,
  MessageSquare,
  Bot,
  User,
  Loader2,
  AlertCircle,
  BookOpen,
  Sparkles,
} from 'lucide-react';
import { chatApi, documentsApi, extractErrorMessage } from '../services/api';
import CitationBadge from '../components/CitationBadge';

const SUGGESTED_QUESTIONS = [
  'List all features of Hyundai Alcazar.',
  'Compare Hyundai Alcazar and Hyundai Creta.',
  'Compare the available Hyundai Alcazar variants.',
  'Should I choose Hyundai i20 or Hyundai Aura?',
  'What are the engine specifications of Hyundai Alcazar?',
  'Which vehicle is suitable for a family requiring more seating capacity?',
];

export default function ChatPage() {
  const { conversationId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [conversations, setConversations] = useState([]);
  const [availableModels, setAvailableModels] = useState([]);
  const [selectedModels, setSelectedModels] = useState(() => {
    const m = searchParams.get('model');
    return m ? [m] : [];
  });
  const [messages, setMessages] = useState([]);
  const [activeConvId, setActiveConvId] = useState(conversationId || null);

  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [loadingConv, setLoadingConv] = useState(false);
  const [error, setError] = useState('');

  const bottomRef = useRef(null);

  const loadSidebar = async () => {
    try {
      const [convRes, docRes] = await Promise.all([
        chatApi.listConversations(),
        documentsApi.list({ status: 'completed' }),
      ]);
      setConversations(convRes.conversations || []);
      setAvailableModels(docRes.available_models || []);
    } catch (err) {
      // Surface only if critical
    }
  };

  useEffect(() => {
    loadSidebar();
  }, []);

  useEffect(() => {
    setActiveConvId(conversationId || null);
    if (!conversationId) {
      setMessages([]);
      return;
    }

    let active = true;
    setLoadingConv(true);
    setError('');
    chatApi
      .getConversation(conversationId)
      .then((res) => {
        if (!active) return;
        setMessages(res.messages || []);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err, 'Failed to load conversation history.'));
      })
      .finally(() => {
        if (active) setLoadingConv(false);
      });

    return () => {
      active = false;
    };
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const toggleModelFilter = (model) => {
    setSelectedModels((prev) =>
      prev.includes(model) ? prev.filter((m) => m !== model) : [...prev, model]
    );
  };

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([]);
    setError('');
    navigate('/chat');
  };

  const handleClearOrDeleteConversation = async () => {
    if (!activeConvId) {
      setMessages([]);
      return;
    }
    if (!window.confirm('Clear and delete this conversation history?')) return;
    try {
      await chatApi.deleteConversation(activeConvId);
      setMessages([]);
      setActiveConvId(null);
      await loadSidebar();
      navigate('/chat');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete conversation.'));
    }
  };

  const sendMessageText = async (textToSend) => {
    const trimmed = textToSend.trim();
    if (!trimmed || sending) return;

    setError('');
    setSending(true);
    setInput('');

    // Optimistic user bubble
    const tempId = `temp-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      {
        id: tempId,
        role: 'user',
        content: trimmed,
        citations: [],
        created_at: new Date().toISOString(),
      },
    ]);

    try {
      const res = await chatApi.sendMessage({
        message: trimmed,
        conversation_id: activeConvId,
        vehicle_models: selectedModels.length > 0 ? selectedModels : null,
      });

      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempId),
        res.user_message,
        res.assistant_message,
      ]);

      if (!activeConvId && res.conversation_id) {
        setActiveConvId(res.conversation_id);
        navigate(`/chat/${res.conversation_id}`, { replace: true });
      }
      await loadSidebar();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setInput(trimmed);
      setError(extractErrorMessage(err, 'Failed to get AI response.'));
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessageText(input);
  };

  return (
    <div className="h-[calc(100vh-8rem)] lg:h-[calc(100vh-4rem)] flex flex-col lg:flex-row gap-4">
      {/* Conversation History Sidebar */}
      <div className="lg:w-72 shrink-0 bg-navy-900 border border-navy-700/80 rounded-2xl p-4 flex flex-col max-h-56 lg:max-h-none">
        <button
          type="button"
          onClick={handleNewChat}
          className="w-full py-2.5 px-3 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover text-white text-xs font-semibold flex items-center justify-center gap-2 transition-colors mb-3"
        >
          <Plus className="w-4 h-4" />
          New Consultation
        </button>

        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 px-1 mb-2">
          Conversation History
        </p>

        <div className="flex-1 overflow-y-auto space-y-1.5">
          {conversations.length === 0 ? (
            <p className="text-xs text-slate-500 px-2 py-4 text-center">
              No saved conversations yet
            </p>
          ) : (
            conversations.map((conv) => {
              const isSelected = conv.id === activeConvId;
              return (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => navigate(`/chat/${conv.id}`)}
                  className={`w-full text-left px-3 py-2.5 rounded-xl text-xs flex items-center gap-2.5 transition-colors ${
                    isSelected
                      ? 'bg-navy-800 border border-hyundai-red/40 text-white font-medium'
                      : 'text-slate-300 hover:bg-navy-800/60 border border-transparent'
                  }`}
                >
                  <MessageSquare className="w-3.5 h-3.5 text-blue-400 shrink-0" />
                  <span className="truncate">{conv.title}</span>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Main Chat Panel */}
      <div className="flex-1 bg-navy-900 border border-navy-700/80 rounded-2xl flex flex-col min-w-0 overflow-hidden">
        {/* Top Bar: Filters & Clear */}
        <div className="px-5 py-3.5 border-b border-navy-700/70 flex flex-wrap items-center justify-between gap-3 bg-navy-950/40">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-slate-400 mr-1">Filter Models:</span>
            {availableModels.length === 0 ? (
              <span className="text-xs text-amber-400">
                No processed brochures yet — upload PDFs in Documents
              </span>
            ) : (
              availableModels.map((model) => {
                const active = selectedModels.includes(model);
                return (
                  <button
                    key={model}
                    type="button"
                    onClick={() => toggleModelFilter(model)}
                    className={`px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
                      active
                        ? 'bg-hyundai-red/20 border-hyundai-red text-white'
                        : 'bg-navy-900 border-navy-700 text-slate-300 hover:border-slate-500'
                    }`}
                  >
                    {model}
                  </button>
                );
              })
            )}
          </div>

          <button
            type="button"
            onClick={handleClearOrDeleteConversation}
            disabled={messages.length === 0 && !activeConvId}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:text-red-300 bg-navy-800 hover:bg-red-500/15 border border-navy-700 disabled:opacity-40 transition-colors"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear Conversation
          </button>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {loadingConv ? (
            <div className="h-full flex items-center justify-center">
              <Loader2 className="w-6 h-6 animate-spin text-hyundai-red" />
            </div>
          ) : messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center max-w-2xl mx-auto text-center py-8">
              <div className="w-14 h-14 rounded-2xl bg-hyundai-red/15 border border-hyundai-red/30 flex items-center justify-center mb-4">
                <Sparkles className="w-7 h-7 text-hyundai-red" />
              </div>
              <h2 className="text-xl font-bold text-white mb-2">
                Hyundai Automotive RAG Consultant
              </h2>
              <p className="text-sm text-slate-400 mb-6">
                Ask any question about your uploaded Hyundai brochures. Every answer is retrieved from pgvector and grounded with document and page number citations.
              </p>

              <div className="w-full grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-left">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => sendMessageText(q)}
                    className="p-3 rounded-xl bg-navy-950/80 hover:bg-navy-800 border border-navy-700/80 hover:border-hyundai-red/50 text-xs text-slate-200 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user';
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-xl bg-hyundai-red/20 border border-hyundai-red/40 flex items-center justify-center shrink-0 mt-1">
                      <Bot className="w-4 h-4 text-hyundai-red" />
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] sm:max-w-[78%] rounded-2xl px-4 py-3 ${
                      isUser
                        ? 'bg-hyundai-red text-white rounded-tr-sm'
                        : 'bg-navy-950/90 border border-navy-700/80 text-slate-100 rounded-tl-sm'
                    }`}
                  >
                    {isUser ? (
                      <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                    ) : (
                      <div className="ai-markdown text-sm">
                        <ReactMarkdown>{msg.content}</ReactMarkdown>
                      </div>
                    )}

                    {/* Source Citations */}
                    {!isUser && msg.citations && msg.citations.length > 0 && (
                      <div className="mt-4 pt-3 border-t border-navy-800 space-y-2">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                          <BookOpen className="w-3.5 h-3.5 text-blue-400" />
                          Source Brochure References ({msg.citations.length})
                        </p>
                        <div className="space-y-1.5">
                          {msg.citations.slice(0, 6).map((citation, idx) => (
                            <CitationBadge
                              key={`${citation.document_id}-${citation.chunk_number}-${idx}`}
                              citation={citation}
                              index={idx}
                            />
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="w-8 h-8 rounded-xl bg-navy-800 border border-navy-600 flex items-center justify-center shrink-0 mt-1">
                      <User className="w-4 h-4 text-slate-200" />
                    </div>
                  )}
                </div>
              );
            })
          )}

          {sending && (
            <div className="flex gap-3 items-start">
              <div className="w-8 h-8 rounded-xl bg-hyundai-red/20 border border-hyundai-red/40 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4 text-hyundai-red" />
              </div>
              <div className="bg-navy-950/90 border border-navy-700/80 rounded-2xl rounded-tl-sm px-4 py-3 flex items-center gap-2.5 text-xs text-slate-300">
                <Loader2 className="w-4 h-4 animate-spin text-hyundai-red" />
                Searching brochure vectors and drafting cited response...
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Input Form */}
        <form
          onSubmit={handleSubmit}
          className="p-4 border-t border-navy-700/70 bg-navy-950/50 flex gap-3 items-center"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about Hyundai Alcazar, Creta, i20, Aura, variants, or follow-up details..."
            disabled={sending}
            className="flex-1 px-4 py-3 rounded-xl bg-navy-900 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="px-5 py-3 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover disabled:opacity-50 text-white text-sm font-semibold flex items-center gap-2 transition-colors"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
