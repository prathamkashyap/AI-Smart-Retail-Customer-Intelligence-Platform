import React, { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import {
  Bot,
  BotMessageSquare,
  Download,
  HelpCircle,
  Mic,
  MicOff,
  Send,
  Sparkles,
  User,
  Volume2,
  VolumeX,
} from 'lucide-react';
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
  latencyMs?: number;
  time: string;
}

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  0: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<SpeechRecognitionResultLike>;
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === 'undefined') return null;
  const win = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return win.SpeechRecognition || win.webkitSpeechRecognition || null;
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
  const [speakReplies, setSpeakReplies] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const feedRef = useRef<HTMLDivElement | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => {
    if (messages.length <= 1) return;
    const el = feedRef.current;
    if (el) {
      el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    }
  }, [messages]);

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const speakText = (text: string) => {
    if (!speakReplies || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.02;
    window.speechSynthesis.speak(utterance);
  };

  const mutation = useMutation<{ data: ChatbotResponse; latencyMs: number }, Error, { text: string; previousIntent?: string }>({
    mutationFn: async ({ text, previousIntent }) => {
      const t0 = performance.now();
      const data = await api.sendChatMessage(text, previousIntent);
      return { data, latencyMs: Math.max(1, Math.round(performance.now() - t0)) };
    },
    onSuccess: ({ data, latencyMs }) => {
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
          latencyMs,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
      speakText(data.bot_response);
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
    const lastResolvedBot = [...messages]
      .reverse()
      .find((m) => m.sender === 'bot' && !m.abstained && m.intent && m.intent !== 'greeting' && m.intent !== 'error');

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
    setVoiceNote(null);
    mutation.mutate({ text, previousIntent: lastResolvedBot?.intent });
  };

  const toggleVoiceInput = () => {
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }

    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      setVoiceNote('Voice input requires a browser with Web Speech API support (e.g., Chrome or Edge).');
      return;
    }

    const recognition = new Ctor();
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognitionRef.current = recognition;
    setVoiceNote(null);
    setListening(true);

    let finalTranscript = '';
    recognition.onresult = (event) => {
      let combined = '';
      for (let i = 0; i < event.results.length; i += 1) {
        const res = event.results[i];
        combined += res[0].transcript;
        if (res.isFinal) {
          finalTranscript = combined.trim();
        }
      }
      setInputText(combined);
    };

    recognition.onerror = () => {
      setListening(false);
      setVoiceNote('Could not capture audio. Check microphone permissions or type your question.');
    };

    recognition.onend = () => {
      setListening(false);
      if (finalTranscript) {
        handleSendMessage(finalTranscript);
      }
    };

    recognition.start();
  };

  const exportMarkdown = () => {
    const lines = [
      '# Smart Retail FAQ Session Transcript',
      '',
      ...messages.map((m) => {
        const role = m.sender === 'user' ? 'User' : 'Assistant';
        const meta =
          m.sender === 'bot'
            ? ` *(intent: ${m.intent || 'unknown'}${m.latencyMs ? `, ${m.latencyMs} ms` : ''})*`
            : '';
        return `- **${role}** (${m.time})${meta}: ${m.text}`;
      }),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `smart_retail_chat_${Date.now()}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const chatbotReady = health?.components?.chatbot_faq;
  const userTurns = messages.filter((m) => m.sender === 'user').length;

  return (
    <div className="p-4 lg:p-8 max-w-6xl mx-auto min-h-[34rem] h-[calc(100vh-7rem)] flex flex-col space-y-5">
      <div className="p-5 rounded-2xl glass-panel shrink-0 relative overflow-hidden">
        <div className="prism-hairline absolute top-0 left-0 right-0" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
              <BotMessageSquare className="w-6 h-6 text-sky-400" />
              Smart Retail FAQ Assistant (BM25 Knowledge Base + Abstention)
            </h2>
            <p className="text-xs text-[var(--text-secondary)] mt-1">
              Answers fictional-store FAQs with kb_id citations, multi-turn context, voice input, and abstention.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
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
            <button
              type="button"
              onClick={() => setSpeakReplies((s) => !s)}
              className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition ${
                speakReplies
                  ? 'prism-active text-[var(--text-primary)]'
                  : 'bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-secondary)]'
              }`}
              aria-label={speakReplies ? 'Mute spoken replies' : 'Speak replies aloud'}
              title="Toggle Web SpeechSynthesis spoken replies"
            >
              {speakReplies ? <Volume2 className="w-3.5 h-3.5 text-sky-400" /> : <VolumeX className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{speakReplies ? 'Voice On' : 'Voice Off'}</span>
            </button>
            <button
              type="button"
              onClick={exportMarkdown}
              className="px-2.5 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)] text-xs font-semibold flex items-center gap-1.5 transition"
              title="Export chat transcript as Markdown"
            >
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Export MD</span>
            </button>
          </div>
        </div>
      </div>

      <div className="flex-1 glass-panel rounded-2xl p-6 flex flex-col overflow-hidden">
        <div data-tour="chatbot-feed" ref={feedRef} className="flex-1 overflow-y-auto space-y-4 pr-2">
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
                      ? 'prism-active text-[var(--text-primary)] rounded-tr-none'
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
                  {typeof m.latencyMs === 'number' && (
                    <span className="px-2 py-0.5 rounded-md bg-white/5 border border-[var(--border-color)] font-mono">
                      {m.latencyMs} ms · turns: {userTurns}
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

        {voiceNote && (
          <p className="text-xs text-amber-400 mb-2 shrink-0">{voiceNote}</p>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSendMessage();
          }}
          data-tour="chatbot-controls"
          className="mt-2 flex items-center gap-2.5 shrink-0"
        >
          <button
            type="button"
            onClick={toggleVoiceInput}
            className={`p-3.5 rounded-xl border transition shrink-0 ${
              listening
                ? 'prism-active text-rose-400 animate-pulse'
                : 'bg-[var(--bg-input)] hover:bg-white/10 border-[var(--border-color)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
            aria-label={listening ? 'Stop voice input' : 'Start voice input'}
            title={listening ? 'Stop listening' : 'Speak your question (Web Speech API)'}
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>

          <input
            type="text"
            value={inputText}
            maxLength={2000}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={listening ? 'Listening… speak your question' : "Type your question (e.g. 'What is your return policy?')..."}
            className="flex-1 p-3.5 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] text-[var(--text-primary)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-sky-400/60 text-sm transition"
          />
          <button
            type="submit"
            disabled={mutation.isPending || !inputText.trim()}
            className="px-6 py-3.5 prism-btn disabled:opacity-50 font-bold text-sm rounded-xl flex items-center gap-2 transition"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatbotPage;
