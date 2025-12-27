import type { Metadata } from 'next';
import Link from 'next/link';
import './globals.css';
import { MessageSquare, Upload, Settings, Sparkles } from 'lucide-react';

export const metadata: Metadata = {
    title: 'Advanced RAG System',
    description: 'Production-grade Agentic RAG with multi-document support',
};

export default function RootLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <html lang="en">
            <head>
                <link
                    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
                    rel="stylesheet"
                />
            </head>
            <body>
                <div className="min-h-screen flex">
                    {/* Sidebar */}
                    <aside className="w-64 glass-card m-4 mr-0 p-6 flex flex-col">
                        {/* Logo */}
                        <div className="flex items-center gap-3 mb-8">
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                                <Sparkles className="w-6 h-6 text-white" />
                            </div>
                            <div>
                                <h1 className="font-bold text-lg">Advanced RAG</h1>
                                <p className="text-xs text-slate-400">Agentic AI System</p>
                            </div>
                        </div>

                        {/* Navigation */}
                        <nav className="flex-1 space-y-2">
                            <Link href="/" className="nav-link flex items-center gap-3">
                                <MessageSquare className="w-5 h-5" />
                                <span>Chat</span>
                            </Link>
                            <Link href="/upload" className="nav-link flex items-center gap-3">
                                <Upload className="w-5 h-5" />
                                <span>Documents</span>
                            </Link>
                            <Link href="/settings" className="nav-link flex items-center gap-3">
                                <Settings className="w-5 h-5" />
                                <span>Settings</span>
                            </Link>
                        </nav>

                        {/* Footer */}
                        <div className="pt-6 border-t border-white/10">
                            <p className="text-xs text-slate-500">
                                Powered by LangGraph & FAISS
                            </p>
                        </div>
                    </aside>

                    {/* Main Content */}
                    <main className="flex-1 p-4">
                        {children}
                    </main>
                </div>
            </body>
        </html>
    );
}
