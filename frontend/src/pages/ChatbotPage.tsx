import React, { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Bot, BotMessageSquare, HelpCircle, Send, Sparkles, User } from 'lucide-react';
import { api } from '../services/api';
import type { ChatCitation, ChatbotResponse, HealthResponse } from '../types/api';

interface ChatMessage {
  id: number;
  sender: 'user' | 'bot';
  text: string;
  intent?: string;
  confidence: number;
  citations?: ChatCitation[];
  abstained?: boolean;
  time: string;
}

const QUICK_QUESTIONS = [
  'What are your store hours?',
  'What is your return policy?',
  'Where is my order tracking link?',
  'What payment methods do you accept?',
  'Are there any special discounts for returning loyalty customers?',
];

interface ChatbotPageProps {
  health?: HealthResponse;
}

const ChatbotPage: React.FC<ChatbotPageProps> = ({ health }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 1,
      sender: 'bot',
      text: 'Hello! Welcome to Smart Retail Customer Support. How can I assist your shopping today?',
      intent: 'greeting',
      confidence: 1.0,
      time: 'Just now',
    },
  ]);
  const [inputText, setInputText] = useState('');
  const feedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (messages.length <= 1) return;
    const el = feedRef.current;
    if (el) {
      el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    }
  }, [messages]);

  const mutation = useMutation<ChatbotResponse, Error, string>({
    mutationFn: (text: string) => api.sendChatMessage(text),
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'bot',
          text: data.bot_response,
          intent: data.intent,
          confidence: data.confidence,
          citations: data.citations || [],
          abstained: Boolean(data.abstained),
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    },
    onError: () => {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'bot',
          text: 'Sorry, I ran into a network error while connecting to the server. Please try again.',
          intent: 'error',
          confidence: 0.0,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    },
  });

  const handleSendMessage = (customText?: string) => {
    const text = (customText ?? inputText).trim();
    if (!text) return;
    setMessages((prev) => [
      ...prev,
      {
        id: Date.now(),
        sender: 'user',
        text,
        confidence: 1.0,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
    if (!customText) setInputText('');
    mutation.mutate(text);
  };

  const chatbotReady = health?.components?.chatbot_faq;

  return (
    <div className="p-4 lg:p-8 max-w-6xl mx-auto min-h-[34rem] h-[calc(100vh-7rem)] flex flex-col space-y-5">
      <div className="p-5 rounded-2xl glass-panel shrink-0 relative overflow-hidden">
        <div className="prism-hairline absolute top-0 left-0 right-0" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <BotMessageSquare className="w-6 h-6 text-sky-400" />
            Smart Retail FAQ Assistant (BM25 Knowledge Base + Abstention)
          </h2>
          {typeof chatbotReady === 'boolean' && (
            <span
              className={`px-2.5 py-1 rounded-lg text-xs font-mono ${
                chatbotReady
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
              }`}
            >
              chatbot: {chatbotReady ? 'ready' : 'unavailable (503)'}
            </span>
          )}
        </div>
        <p className="text-xs text-[var(--text-secondary)] mt-1">
          Answers fictional-store FAQs with kb_id citations and abstains when evidence is below threshold.
        </p>
      </div>

      <div className="flex-1 glass-panel rounded-2xl p-6 flex flex-col overflow-hidden">
        <div ref={feedRef} className="flex-1 overflow-y-auto space-y-4 pr-2">
          {messages.map((m) => (
            <div key={m.id} className={`flex items-start gap-3 ${m.sender === 'user' ? 'flex-row-reverse' : ''}`}>
              <div
                className={`p-2.5 rounded-full shrink-0 ${
                  m.sender === 'user'
                    ? 'bg-sky-500/20 text-sky-300 border border-sky-400/30'
                    : 'bg-purple-500/15 text-purple-300 border border-purple-500/30'
                }`}
              >
                {m.sender === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              <div className={`max-w-xl space-y-1.5 ${m.sender === 'user' ? 'text-right' : ''}`}>
                <div
                  className={`p-4 rounded-2xl text-sm leading-relaxed ${
                    m.sender === 'user'
                      ? 'bg-[#121625] border border-sky-400/35 text-white rounded-tr-none'
                      : 'bg-[var(--bg-input)] text-[var(--text-primary)] border border-[var(--border-color)] rounded-tl-none'
                  }`}
                >
                  {m.text}
                </div>

                <div
                  className={`flex items-center flex-wrap gap-2 text-[10px] text-[var(--text-secondary)] ${
                    m.sender === 'user' ? 'justify-end' : ''
                  }`}
                >
                  <span>{m.time}</span>
                  {m.sender === 'bot' && m.abstained && (
                    <span className="px-2 py-0.5 rounded-md bg-amber-500/10 text-amber-400 border border-amber-500/20 font-mono">
                      abstained
                    </span>
                  )}
                  {m.intent && m.sender === 'bot' && !m.abstained && (
                    <span className="px-2 py-0.5 rounded-md bg-sky-500/10 text-sky-400 border border-sky-500/20 font-mono">
                      Intent: {m.intent} ({Math.round(m.confidence * 100)}%)
                    </span>
                  )}
                  {m.citations && m.citations.length > 0 && (
                    <span className="px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-mono">
                      {m.citations.map((c) => c.kb_id).join(', ')}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}

          {mutation.isPending && (
            <div className="flex items-center gap-3 text-xs text-sky-400 font-medium p-3 rounded-xl bg-[var(--bg-input)] w-max">
              <Sparkles className="w-4 h-4 animate-spin" /> Assistant is searching the knowledge base...
            </div>
          )}
        </div>

        <div className="py-3 border-t border-[var(--border-color)] flex items-center gap-2 overflow-x-auto shrink-0">
          <span className="text-xs font-semibold text-[var(--text-secondary)] shrink-0 flex items-center gap-1">
            <HelpCircle className="w-3.5 h-3.5 text-indigo-400" /> Try a sample:
          </span>
          {QUICK_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => handleSendMessage(q)}
              className="px-3 py-1.5 rounded-full bg-[var(--bg-input)] hover:opacity-80 border border-[var(--border-color)] text-xs text-[var(--text-primary)] whitespace-nowrap transition"
            >
              {q}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSendMessage();
          }}
          className="mt-3 flex items-center gap-3 shrink-0"
        >
          <input
            type="text"
            value={inputText}
            maxLength={2000}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Type your question (e.g. 'What is your return policy?')..."
            className="flex-1 p-3.5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-[var(--text-primary)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-indigo-500 text-sm transition"
          />
          <button
            type="submit"
            disabled={mutation.isPending || !inputText.trim()}
            className="px-6 py-3.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 text-white font-bold text-sm rounded-xl shadow-lg shadow-indigo-600/30 flex items-center gap-2 transition"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatbotPage;
