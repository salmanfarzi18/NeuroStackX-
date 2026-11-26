'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ArrowUp, ArrowUpRight, BrainCircuit, MessageSquarePlus } from 'lucide-react';
import { api } from '@/lib/api';
import { type Message, useWorkspaceChatSession } from './chat-session';

const starters = [
  'What problems should I fix in the warehouse?',
  'Give me an executive summary of warehouse stock.',
  'Which stock is low?',
  'What if I add 20 units of Rice?',
];

const actionLinks = {
  inventory: { href: '/inventory', label: 'Review inventory' },
  recommendations: { href: '/recommendations', label: 'Review recommendations' },
  expiry: { href: '/expiry-center', label: 'Review expiry' },
  forecasts: { href: '/forecasts', label: 'Review forecasts' },
  incidents: { href: '/command-center', label: 'Review incidents' },
};

function recentHistory(messages: Message[]) {
  return messages.filter(message => !message.failed).slice(-8)
    .map(message => ({ role: message.role, content: message.text.slice(0, 2000) }));
}

export function WarehouseChat() {
  const { mode, setMode, conversations, setConversations, sending, beginSend, finishSend } = useWorkspaceChatSession();
  const messages = conversations[mode];
  const [input, setInput] = useState('');
  const composer = useRef<HTMLTextAreaElement>(null);
  const transcript = useRef<HTMLDivElement>(null);
  const shouldFollow = useRef(true);

  useEffect(() => {
    if (shouldFollow.current && transcript.current) {
      transcript.current.scrollTop = transcript.current.scrollHeight;
    }
  }, [messages, sending]);

  useEffect(() => {
    const el = transcript.current;
    if (!el) return;
    const observer = new ResizeObserver(() => {
      if (shouldFollow.current) el.scrollTop = el.scrollHeight;
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  async function send(text: string, previous = messages) {
    const question = text.trim();
    if (!question) return;

    const id = beginSend();
    if (id === null) return;
    const turn: Message = { id, role: 'user', text: question };
    const history = recentHistory(previous);

    shouldFollow.current = true;
    setConversations(current => ({ ...current, [mode]: [...previous, turn] }));
    setInput('');
    composer.current?.focus();

    try {
      let response = await api.assistant.chat(question, history, mode);
      const destination = mode === 'general' && response.route === 'warehouse' ? 'warehouse' : mode;
      if (destination !== mode) {
        response = await api.assistant.chat(question, recentHistory(conversations.warehouse), 'warehouse');
      }
      const answer: Message = {
        id: `${id}-answer`, role: 'assistant', text: response.text, sources: response.sources,
        actions: response.actions, provider: response.provider,
      };
      setConversations(current => destination === mode
        ? { ...current, [mode]: [...current[mode], answer] }
        : { ...current, [mode]: previous, warehouse: [...current.warehouse, turn, answer] });
      if (destination !== mode) setMode(destination);
    } catch {
      setConversations(current => ({ ...current, [mode]: [...current[mode], {
        id: `${id}-answer`, role: 'assistant',
        text: 'The request didn’t reach the assistant. Try sending it again.',
        failed: true,
      }] }));
    } finally {
      finishSend();
    }
  }

  function reset() {
    setConversations(current => ({ ...current, [mode]: [] }));
    setInput('');
    composer.current?.focus();
  }

  return (
    <section aria-labelledby="assistant-title" className="flex h-[max(34rem,calc(100dvh-10rem))] flex-col overflow-hidden rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-[var(--shadow-soft)]">
      <header className="flex items-center justify-between gap-3 border-b border-[var(--border-app)] px-4 py-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <div className="shrink-0 rounded-xl bg-[var(--primary-purple-subtle)] p-2.5 text-[var(--primary-purple)]">
            <BrainCircuit size={20} aria-hidden="true" />
          </div>
          <div>
            <h2 id="assistant-title" className="text-sm font-semibold sm:text-base">NeuroStack Assistant</h2>
            <p className="text-xs text-[var(--text-muted)]">{mode === 'warehouse' ? 'Private warehouse records' : 'General chat with Gemini'}</p>
          </div>
        </div>
        <button
          disabled={sending || messages.length === 0}
          onClick={reset}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg border border-[var(--border-app)] px-2.5 py-2 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-45"
        >
          <MessageSquarePlus size={15} aria-hidden="true" /> New chat
        </button>
      </header>
      <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border-app)] px-4 py-2 sm:px-6" role="group" aria-label="Chat mode">
        {(['warehouse', 'general'] as const).map(option => (
          <button
            key={option}
            aria-pressed={mode === option}
            disabled={sending}
            onClick={() => {
              shouldFollow.current = true;
              setInput('');
              setMode(option);
            }}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${mode === option
              ? 'bg-[var(--bg-active)] text-[var(--primary-purple)]'
              : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'}`}
          >
            {option === 'warehouse' ? 'Warehouse' : 'Gemini'}
          </button>
        ))}
        {mode === 'general' && <p className="text-xs text-[var(--text-muted)]">General messages go to Google. Keep private details in Warehouse chat.</p>}
      </div>

      <div
        ref={transcript}
        onScroll={() => {
          const el = transcript.current;
          if (el) shouldFollow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 96;
        }}
        role="log"
        aria-label="Conversation"
        className="flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto overscroll-contain px-4 py-5 sm:px-8"
      >
        {!messages.length && (
          <div className="mx-auto my-auto w-full max-w-xl">
            <h3 className="text-2xl font-semibold tracking-tight sm:text-3xl">{mode === 'warehouse' ? 'What would you like to check?' : 'Ask Gemini a general question'}</h3>
            {mode === 'warehouse' && <p className="mt-2 text-sm text-[var(--text-secondary)]">Check what’s going wrong, see the evidence, and review your next steps.</p>}
            <div className="mt-5 grid gap-2.5 sm:grid-cols-2">
              {(mode === 'warehouse' ? starters : ['Explain how photosynthesis works.', 'Help me write a short team introduction.']).map(question => (
                <button
                  key={question}
                  onClick={() => void send(question)}
                  className="rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] px-3.5 py-3 text-left text-sm text-[var(--text-primary)] transition-colors hover:border-[var(--primary-purple)] hover:bg-[var(--bg-hover)]"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div key={message.id} className={message.role === 'user' ? 'ml-auto max-w-[88%]' : 'mr-auto flex max-w-full items-start gap-2.5 sm:max-w-[90%]'}>
            {message.role === 'assistant' && (
              <BrainCircuit size={18} className="mt-2 shrink-0 text-[var(--primary-purple)]" aria-hidden="true" />
            )}
            <div className="min-w-0 space-y-2">
              <div className={`whitespace-pre-wrap wrap-anywhere rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${message.role === 'user'
                ? 'bg-[var(--btn-primary)] text-white'
                : 'border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--text-primary)]'}`}>
                <span className="sr-only">{message.role === 'user' ? 'You: ' : 'NeuroStack: '}</span>{message.text}
              </div>
              {!!message.sources?.length && (
                <ul aria-label="Answer sources" className="flex flex-wrap gap-1.5 text-xs text-[var(--text-secondary)]">
                  {message.sources.map(source => <li key={source} className="rounded-full border border-[var(--border-app)] px-2.5 py-1">{source}</li>)}
                </ul>
              )}
              {!!message.actions?.length && (
                <ul aria-label="Next steps" className="flex flex-wrap gap-1.5">
                  {message.actions.map(action => (
                    <li key={action}>
                      <Link href={actionLinks[action].href} className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-app)] px-2.5 py-1.5 text-xs font-medium text-[var(--primary-purple)] hover:bg-[var(--bg-hover)]">
                        {actionLinks[action].label}<ArrowUpRight size={13} aria-hidden="true" />
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
              {message.provider?.startsWith('Gemini · ') && (
                <p className="pl-1 text-xs text-[var(--text-muted)]">{message.provider}</p>
              )}
              {message.failed && index === messages.length - 1 && (
                <button
                  onClick={() => void send(messages[index - 1].text, messages.slice(0, index - 1))}
                  className="rounded-lg border border-[var(--border-app)] px-2.5 py-1 text-xs text-[var(--primary-purple)]"
                >
                  Retry
                </button>
              )}
            </div>
          </div>
        ))}
        {sending && <p role="status" className="text-sm text-[var(--text-secondary)]">NeuroStack is preparing a reply…</p>}
      </div>

      <form
        className="border-t border-[var(--border-app)] p-3 sm:px-6 sm:py-4"
        onSubmit={event => {
          event.preventDefault();
          void send(input);
        }}
      >
        <div className="flex items-end gap-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-input)] p-2 focus-within:border-[var(--border-focus)]">
          <textarea
            ref={composer}
            aria-label="Message NeuroStack"
            placeholder="Message NeuroStack…"
            value={input}
            maxLength={1000}
            rows={2}
            onChange={event => setInput(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                void send(input);
              }
            }}
            className="min-w-0 flex-1 resize-none px-2 py-1.5 text-sm text-[var(--text-primary)] focus-visible:outline-none! placeholder:text-[var(--text-placeholder)]"
          />
          <button type="submit" aria-label="Send message" disabled={sending || !input.trim()} className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-[var(--btn-primary)] text-white hover:bg-[var(--btn-primary-hover)] disabled:opacity-40">
            <ArrowUp size={19} aria-hidden="true" />
          </button>
        </div>
      </form>
    </section>
  );
}
