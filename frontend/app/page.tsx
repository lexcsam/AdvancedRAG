'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, RefreshCw, FileText, AlertCircle } from 'lucide-react';
import { sendMessage, Citation } from '@/lib/api';

interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    citations?: Citation[];
    queryRewritten?: boolean;
    sourcesUsed?: number;
    isLoading?: boolean;
}

function formatCitation(citation: Citation): string {
    const page = citation.page_number ?? 'N/A';
    return `(${citation.document_name}, Page ${page}, ${citation.chunk_id})`;
}

function CitationBadge({ citation }: { citation: Citation }) {
    return (
        <span className="citation-badge" title={formatCitation(citation)}>
            <FileText className="inline w-3 h-3 mr-1" />
            {citation.document_name}
            {citation.page_number && `, p.${citation.page_number}`}
        </span>
    );
}

function TypingIndicator() {
    return (
        <div className="flex items-center gap-1 p-3">
            <div className="typing-dot"></div>
            <div className="typing-dot"></div>
            <div className="typing-dot"></div>
        </div>
    );
}

export default function ChatPage() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSend = async () => {
        if (!input.trim() || isLoading) return;

        const userMessage: Message = {
            id: Date.now().toString(),
            role: 'user',
            content: input.trim(),
        };

        setMessages((prev) => [...prev, userMessage]);
        setInput('');
        setIsLoading(true);
        setError(null);

        // Add loading message
        const loadingId = (Date.now() + 1).toString();
        setMessages((prev) => [
            ...prev,
            { id: loadingId, role: 'assistant', content: '', isLoading: true },
        ]);

        try {
            const response = await sendMessage(userMessage.content);

            // Replace loading message with response
            setMessages((prev) =>
                prev.map((msg) =>
                    msg.id === loadingId
                        ? {
                            ...msg,
                            content: response.answer,
                            citations: response.citations,
                            queryRewritten: response.query_rewritten,
                            sourcesUsed: response.sources_used,
                            isLoading: false,
                        }
                        : msg
                )
            );
        } catch (err: any) {
            setError(err.message);
            // Remove loading message
            setMessages((prev) => prev.filter((msg) => msg.id !== loadingId));
        } finally {
            setIsLoading(false);
        }
    };

    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    return (
        <div className="glass-card h-[calc(100vh-2rem)] flex flex-col">
            {/* Header */}
            <div className="p-6 border-b border-white/10">
                <h1 className="text-2xl font-bold gradient-text">Chat with Your Documents</h1>
                <p className="text-slate-400 text-sm mt-1">
                    Ask questions and get answers with citations from your uploaded documents
                </p>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-6 space-y-4">
                {messages.length === 0 && (
                    <div className="text-center py-20">
                        <Bot className="w-16 h-16 mx-auto text-slate-500 mb-4" />
                        <h2 className="text-xl font-semibold text-slate-300 mb-2">
                            Start a Conversation
                        </h2>
                        <p className="text-slate-500 max-w-md mx-auto">
                            Upload documents first, then ask questions. The AI will provide
                            answers with citations from your documents.
                        </p>
                    </div>
                )}

                {messages.map((message) => (
                    <div
                        key={message.id}
                        className={`flex gap-3 animate-slide-up ${message.role === 'user' ? 'justify-end' : 'justify-start'
                            }`}
                    >
                        {message.role === 'assistant' && (
                            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center flex-shrink-0">
                                <Bot className="w-5 h-5 text-white" />
                            </div>
                        )}

                        <div
                            className={`max-w-[70%] rounded-2xl p-4 ${message.role === 'user' ? 'message-user' : 'message-assistant'
                                }`}
                        >
                            {message.isLoading ? (
                                <TypingIndicator />
                            ) : (
                                <>
                                    <p className="whitespace-pre-wrap">{message.content}</p>

                                    {/* Query rewritten indicator */}
                                    {message.queryRewritten && (
                                        <div className="mt-3 pt-3 border-t border-white/10 flex items-center gap-2 text-xs text-amber-400">
                                            <RefreshCw className="w-3 h-3" />
                                            Query was rewritten for better results
                                        </div>
                                    )}

                                    {/* Citations */}
                                    {message.citations && message.citations.length > 0 && (
                                        <div className="mt-3 pt-3 border-t border-white/10">
                                            <p className="text-xs text-slate-400 mb-2">
                                                Sources ({message.sourcesUsed} documents used):
                                            </p>
                                            <div className="flex flex-wrap gap-1">
                                                {message.citations.map((citation, idx) => (
                                                    <CitationBadge key={idx} citation={citation} />
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </>
                            )}
                        </div>

                        {message.role === 'user' && (
                            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                                <User className="w-5 h-5 text-white" />
                            </div>
                        )}
                    </div>
                ))}

                <div ref={messagesEndRef} />
            </div>

            {/* Error message */}
            {error && (
                <div className="mx-6 mb-4 p-4 rounded-xl bg-red-500/20 border border-red-500/30 flex items-center gap-3">
                    <AlertCircle className="w-5 h-5 text-red-400" />
                    <p className="text-red-300 text-sm">{error}</p>
                </div>
            )}

            {/* Input */}
            <div className="p-6 border-t border-white/10">
                <div className="flex gap-4">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyPress={handleKeyPress}
                        placeholder="Ask a question about your documents..."
                        className="input-field flex-1"
                        disabled={isLoading}
                    />
                    <button
                        onClick={handleSend}
                        disabled={!input.trim() || isLoading}
                        className="btn-primary flex items-center gap-2"
                    >
                        <Send className="w-5 h-5" />
                        Send
                    </button>
                </div>
            </div>
        </div>
    );
}
