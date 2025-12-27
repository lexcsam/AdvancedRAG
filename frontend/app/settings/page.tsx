'use client';

import { useState, useEffect } from 'react';
import {
    Settings as SettingsIcon,
    Key,
    Check,
    X,
    RefreshCw,
    AlertCircle,
    Zap,
} from 'lucide-react';
import { getSettings, updateSettings, testConnection, Settings } from '@/lib/api';

export default function SettingsPage() {
    const [settings, setSettings] = useState<Settings | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [isTesting, setIsTesting] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);
    const [testResult, setTestResult] = useState<{
        status: string;
        message: string;
    } | null>(null);

    // Form state
    const [provider, setProvider] = useState('openai');
    const [openaiKey, setOpenaiKey] = useState('');
    const [anthropicKey, setAnthropicKey] = useState('');
    const [googleKey, setGoogleKey] = useState('');
    const [openaiModel, setOpenaiModel] = useState('gpt-4o');
    const [anthropicModel, setAnthropicModel] = useState('claude-3-5-sonnet-20241022');
    const [googleModel, setGoogleModel] = useState('gemini-1.5-pro');

    useEffect(() => {
        loadSettings();
    }, []);

    const loadSettings = async () => {
        try {
            const data = await getSettings();
            setSettings(data);
            setProvider(data.llm_provider);
            setOpenaiModel(data.openai_model);
            setAnthropicModel(data.anthropic_model);
            setGoogleModel(data.google_model);
        } catch (err: any) {
            setError(err.message);
        } finally {
            setIsLoading(false);
        }
    };

    const handleSave = async () => {
        setIsSaving(true);
        setError(null);
        setSuccess(null);

        try {
            const updates: any = {
                llm_provider: provider,
                openai_model: openaiModel,
                anthropic_model: anthropicModel,
                google_model: googleModel,
            };

            // Only send API keys if they were changed
            if (openaiKey) updates.openai_api_key = openaiKey;
            if (anthropicKey) updates.anthropic_api_key = anthropicKey;
            if (googleKey) updates.google_api_key = googleKey;

            const updated = await updateSettings(updates);
            setSettings(updated);
            setSuccess('Settings saved successfully');

            // Clear key inputs
            setOpenaiKey('');
            setAnthropicKey('');
            setGoogleKey('');
        } catch (err: any) {
            setError(err.message);
        } finally {
            setIsSaving(false);
        }
    };

    const handleTest = async () => {
        setIsTesting(true);
        setTestResult(null);

        try {
            const result = await testConnection();
            setTestResult(result);
        } catch (err: any) {
            setTestResult({ status: 'error', message: err.message });
        } finally {
            setIsTesting(false);
        }
    };

    if (isLoading) {
        return (
            <div className="glass-card h-[calc(100vh-2rem)] flex items-center justify-center">
                <RefreshCw className="w-8 h-8 animate-spin text-slate-400" />
            </div>
        );
    }

    // Show error state when loading fails
    if (error && !settings) {
        return (
            <div className="glass-card h-[calc(100vh-2rem)] flex flex-col items-center justify-center gap-4 p-6">
                <div className="w-16 h-16 rounded-full bg-red-500/20 flex items-center justify-center">
                    <AlertCircle className="w-8 h-8 text-red-400" />
                </div>
                <h2 className="text-xl font-semibold text-white">Failed to Load Settings</h2>
                <p className="text-slate-400 text-center max-w-md">
                    {error}
                </p>
                <button
                    onClick={() => {
                        setError(null);
                        setIsLoading(true);
                        loadSettings();
                    }}
                    className="btn-primary mt-4"
                >
                    <RefreshCw className="w-5 h-5 inline mr-2" />
                    Retry
                </button>
            </div>
        );
    }

    const providers = [
        {
            id: 'openai',
            name: 'OpenAI',
            color: 'from-emerald-500 to-teal-600',
            keySet: settings?.openai_api_key_set,
        },
        {
            id: 'anthropic',
            name: 'Anthropic',
            color: 'from-orange-500 to-amber-600',
            keySet: settings?.anthropic_api_key_set,
        },
        {
            id: 'google',
            name: 'Google AI',
            color: 'from-blue-500 to-indigo-600',
            keySet: settings?.google_api_key_set,
        },
    ];

    return (
        <div className="glass-card h-[calc(100vh-2rem)] overflow-y-auto p-6">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-2xl font-bold gradient-text">Settings</h1>
                <p className="text-slate-400 text-sm mt-1">
                    Configure your LLM provider and API keys
                </p>
            </div>

            {/* Alerts */}
            {error && (
                <div className="mb-6 p-4 rounded-xl bg-red-500/20 border border-red-500/30 flex items-center gap-3">
                    <AlertCircle className="w-5 h-5 text-red-400" />
                    <p className="text-red-300 text-sm">{error}</p>
                </div>
            )}

            {success && (
                <div className="mb-6 p-4 rounded-xl bg-green-500/20 border border-green-500/30 flex items-center gap-3">
                    <Check className="w-5 h-5 text-green-400" />
                    <p className="text-green-300 text-sm">{success}</p>
                </div>
            )}

            {/* Provider Selection */}
            <div className="mb-8">
                <h2 className="text-lg font-semibold mb-4">LLM Provider</h2>
                <div className="grid grid-cols-3 gap-4">
                    {providers.map((p) => (
                        <button
                            key={p.id}
                            onClick={() => setProvider(p.id)}
                            className={`p-4 rounded-xl border transition-all ${provider === p.id
                                ? 'border-indigo-500 bg-indigo-500/20'
                                : 'border-white/10 bg-white/5 hover:border-white/20'
                                }`}
                        >
                            <div
                                className={`w-10 h-10 rounded-lg bg-gradient-to-br ${p.color} flex items-center justify-center mb-3`}
                            >
                                <Zap className="w-5 h-5 text-white" />
                            </div>
                            <p className="font-semibold">{p.name}</p>
                            <p className="text-sm text-slate-400 mt-1">
                                {p.keySet ? (
                                    <span className="text-green-400">
                                        <Check className="w-3 h-3 inline mr-1" />
                                        Key configured
                                    </span>
                                ) : (
                                    <span className="text-amber-400">
                                        <Key className="w-3 h-3 inline mr-1" />
                                        Key required
                                    </span>
                                )}
                            </p>
                        </button>
                    ))}
                </div>
            </div>

            {/* API Keys */}
            <div className="mb-8">
                <h2 className="text-lg font-semibold mb-4">API Keys</h2>
                <p className="text-sm text-slate-400 mb-4">
                    Enter your API keys below. Keys are stored securely and only sent to the
                    respective providers.
                </p>

                <div className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium mb-2">OpenAI API Key</label>
                        <input
                            type="password"
                            value={openaiKey}
                            onChange={(e) => setOpenaiKey(e.target.value)}
                            placeholder={
                                settings?.openai_api_key_set
                                    ? '••••••••••••••••••••'
                                    : 'sk-...'
                            }
                            className="input-field"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">
                            Anthropic API Key
                        </label>
                        <input
                            type="password"
                            value={anthropicKey}
                            onChange={(e) => setAnthropicKey(e.target.value)}
                            placeholder={
                                settings?.anthropic_api_key_set
                                    ? '••••••••••••••••••••'
                                    : 'sk-ant-...'
                            }
                            className="input-field"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">Google API Key</label>
                        <input
                            type="password"
                            value={googleKey}
                            onChange={(e) => setGoogleKey(e.target.value)}
                            placeholder={
                                settings?.google_api_key_set
                                    ? '••••••••••••••••••••'
                                    : 'AIza...'
                            }
                            className="input-field"
                        />
                    </div>
                </div>
            </div>

            {/* Model Selection */}
            <div className="mb-8">
                <h2 className="text-lg font-semibold mb-4">Model Settings</h2>

                <div className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium mb-2">OpenAI Model</label>
                        <select
                            value={openaiModel}
                            onChange={(e) => setOpenaiModel(e.target.value)}
                            className="input-field"
                        >
                            <option value="gpt-4o">GPT-4o</option>
                            <option value="gpt-4o-mini">GPT-4o Mini</option>
                            <option value="gpt-4-turbo">GPT-4 Turbo</option>
                            <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">Anthropic Model</label>
                        <select
                            value={anthropicModel}
                            onChange={(e) => setAnthropicModel(e.target.value)}
                            className="input-field"
                        >
                            <option value="claude-3-5-sonnet-20241022">Claude 3.5 Sonnet</option>
                            <option value="claude-3-opus-20240229">Claude 3 Opus</option>
                            <option value="claude-3-haiku-20240307">Claude 3 Haiku</option>
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">Google Model</label>
                        <select
                            value={googleModel}
                            onChange={(e) => setGoogleModel(e.target.value)}
                            className="input-field"
                        >
                            <option value="gemini-1.5-pro">Gemini 1.5 Pro</option>
                            <option value="gemini-1.5-flash">Gemini 1.5 Flash</option>
                            <option value="gemini-pro">Gemini Pro</option>
                        </select>
                    </div>
                </div>
            </div>

            {/* Connection Test */}
            <div className="mb-8">
                <h2 className="text-lg font-semibold mb-4">Connection Test</h2>

                <button
                    onClick={handleTest}
                    disabled={isTesting}
                    className="btn-secondary"
                >
                    {isTesting ? (
                        <>
                            <RefreshCw className="w-5 h-5 animate-spin inline mr-2" />
                            Testing...
                        </>
                    ) : (
                        <>
                            <Zap className="w-5 h-5 inline mr-2" />
                            Test Connection
                        </>
                    )}
                </button>

                {testResult && (
                    <div
                        className={`mt-4 p-4 rounded-xl ${testResult.status === 'success'
                            ? 'bg-green-500/20 border border-green-500/30'
                            : 'bg-red-500/20 border border-red-500/30'
                            }`}
                    >
                        <div className="flex items-center gap-3">
                            {testResult.status === 'success' ? (
                                <Check className="w-5 h-5 text-green-400" />
                            ) : (
                                <X className="w-5 h-5 text-red-400" />
                            )}
                            <p
                                className={
                                    testResult.status === 'success'
                                        ? 'text-green-300'
                                        : 'text-red-300'
                                }
                            >
                                {testResult.message}
                            </p>
                        </div>
                    </div>
                )}
            </div>

            {/* Save Button */}
            <div className="flex justify-end">
                <button
                    onClick={handleSave}
                    disabled={isSaving}
                    className="btn-primary"
                >
                    {isSaving ? (
                        <>
                            <RefreshCw className="w-5 h-5 animate-spin inline mr-2" />
                            Saving...
                        </>
                    ) : (
                        <>
                            <Check className="w-5 h-5 inline mr-2" />
                            Save Settings
                        </>
                    )}
                </button>
            </div>
        </div>
    );
}
