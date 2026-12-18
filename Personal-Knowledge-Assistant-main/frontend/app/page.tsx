'use client'

import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  ArrowUp,
  Sparkles, 
  Brain,
  Loader2,
  FileText,
  Trash2,
  BookOpen,
  ChevronDown,
  Menu,
  X,
  Copy,
  Check,
  ThumbsUp,
  ThumbsDown,
  RefreshCw,
  Settings,
  Plus,
  Search,
  Moon,
  Sun,
  LogOut,
} from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import axios from 'axios'
import { useRouter } from 'next/navigation'
import UploadModal from './components/UploadModal'
import AuthGate, { type AuthUser } from './components/AuthGate'
import api from '../lib/api'
import { getDisplayName, userPreferenceKey } from '../lib/profile'

interface Message {
  role: 'user' | 'assistant'
  content: string
  source_type?: 'knowledge_base' | 'general_knowledge'
  source_mode?: SourceMode
  provider?: ModelProvider
  timestamp?: Date | string
  message?: string
  guardrails_enabled?: boolean
  sources?: Array<{
    content: string
    source?: string
    page?: number | string
    title?: string
    relevance?: number
    relevance_score?: string
    extraction_method?: string
  }>
}

interface ChatSession {
  id: string
  title: string
  timestamp: Date | string
  preview: string
}

const modelProviderOptions = [
  { value: 'auto', label: 'Auto', description: 'Picks the best available provider for you' },
  { value: 'cohere', label: 'Cohere', description: 'Balanced responses' },
  { value: 'groq', label: 'Groq', description: 'Fast responses' },
  { value: 'openai', label: 'OpenAI', description: 'For complex questions' },
] as const
type ModelProvider = typeof modelProviderOptions[number]['value']

const sourceModeOptions = [
  { value: 'documents', label: 'My documents' },
  { value: 'general', label: 'General knowledge' },
] as const
type SourceMode = typeof sourceModeOptions[number]['value']

const promptSuggestions = [
  { title: 'Summarize a document', description: 'Get the key points from a file you uploaded' },
  { title: 'Find a specific answer', description: 'Search across all your documents at once' },
  { title: 'Compare two sources', description: 'See where your documents agree or differ' },
  { title: 'Draft from my notes', description: 'Turn your material into an email or report' },
]

interface ModelAvailability {
  available: boolean
  configured: boolean
  credit_cost: number
  reason: string | null
  retry_after: number
}

interface ModelStatusResponse {
  models: Record<ModelProvider, ModelAvailability>
  user: {
    active_users: number
    daily_credit_limit: number
    credits_used: number
    credits_remaining: number
    rpm_remaining: number
  }
}

const isModelProvider = (value: string): value is ModelProvider =>
  modelProviderOptions.some((option) => option.value === value)
const isSourceMode = (value: string): value is SourceMode =>
  sourceModeOptions.some((option) => option.value === value)

const getChatErrorMessage = (error: unknown) => {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
  }
  return 'Sorry, I encountered an error. Please try again.'
}

const userStorageKey = userPreferenceKey
const normalizeTimestamp = (timestamp: Date | string) =>
  timestamp instanceof Date ? timestamp : new Date(timestamp)
const normalizeMessages = (messages: Message[]) => messages.map((message) => ({
  ...message,
  timestamp: message.timestamp ? normalizeTimestamp(message.timestamp) : undefined
}))

function Dashboard({ user }: { user: AuthUser }) {
  const router = useRouter()
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loadingSessionId, setLoadingSessionId] = useState<string | null>(null)
  const [initializing, setInitializing] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [accountMenuOpen, setAccountMenuOpen] = useState(false)
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const [hoveredMessage, setHoveredMessage] = useState<number | null>(null)
  const [chatSessions, setChatSessions] = useState<ChatSession[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string>(() => {
    // Start with a new session ID immediately
    return `chat_${Date.now()}`
  })
  const [searchQuery, setSearchQuery] = useState('')
  const [feedbackGiven, setFeedbackGiven] = useState<{[key: number]: 'up' | 'down' | null}>({})
  const [isDarkMode, setIsDarkMode] = useState(true)
  const [isSending, setIsSending] = useState(false)
  const [uploadModalOpen, setUploadModalOpen] = useState(false)
  const [useGuardrails, setUseGuardrails] = useState(true)
  const [sendBehavior, setSendBehavior] = useState<'enter' | 'ctrlEnter'>('enter')
  const [modelProvider, setModelProvider] = useState<ModelProvider>('auto')
  const [sourceMode, setSourceMode] = useState<SourceMode>('documents')
  const [modelMenuOpen, setModelMenuOpen] = useState(false)
  const [modelStatus, setModelStatus] = useState<ModelStatusResponse | null>(null)
  const [modelStatusError, setModelStatusError] = useState('')
  const [modelStatusUpdatedAt, setModelStatusUpdatedAt] = useState(0)
  const [modelStatusClock, setModelStatusClock] = useState(Date.now())
  const [loggingOut, setLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  const [historyError, setHistoryError] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const modelPickerRef = useRef<HTMLDivElement>(null)

  // Compute if current session is loading
  const loading = loadingSessionId === currentSessionId
  const selectedModelStatus = modelStatus?.models[modelProvider]
  const selectedModelUnavailable = Boolean(modelStatus && !selectedModelStatus?.available)
  const modelSelectionUnavailable = selectedModelUnavailable
  const retrySeconds = selectedModelStatus?.retry_after
    ? Math.max(
      0,
      selectedModelStatus.retry_after - Math.floor((modelStatusClock - modelStatusUpdatedAt) / 1000)
    )
    : 0
  const creditsLabel = modelStatusError
    ? 'Credits unavailable'
    : modelStatus
      ? `${modelStatus.user.credits_remaining} of ${modelStatus.user.daily_credit_limit} credits left`
      : 'Checking credits...'
  const modelStatusMessage = modelStatusError
    ? 'Availability check unavailable'
    : !modelStatus
      ? 'Checking model availability...'
      : selectedModelStatus?.available
        ? 'Ready'
        : `${selectedModelStatus?.reason ?? 'Model unavailable'}${
          retrySeconds
            ? ` · Retry in ${retrySeconds}s`
            : selectedModelStatus?.retry_after
              ? ' · Checking availability...'
              : ''
        }`
  const dailyCreditLimit = modelStatus?.user.daily_credit_limit ?? 0
  const dailyCreditPercentage = modelStatus && dailyCreditLimit
    ? Math.max(0, Math.min(100, (modelStatus.user.credits_remaining / dailyCreditLimit) * 100))
    : 0
  const currentChatTitle = chatSessions.find((session) => session.id === currentSessionId)?.title || 'New chat'
  const visibleChatSessions = chatSessions.filter((session) => {
    if (!searchQuery.trim()) return true
    const query = searchQuery.toLowerCase()
    return (
      session.title.toLowerCase().includes(query) ||
      session.preview.toLowerCase().includes(query)
    )
  })
  
  // Debug logging
  useEffect(() => {
    console.log('Loading state:', { loadingSessionId, currentSessionId, loading })
  }, [loadingSessionId, currentSessionId])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const toggleTheme = () => {
    const nextTheme = isDarkMode ? 'light' : 'dark'
    localStorage.setItem('theme', nextTheme)
    setIsDarkMode(nextTheme === 'dark')
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Load theme preference
    const savedTheme = localStorage.getItem('theme')
    if (savedTheme === 'system') {
      setIsDarkMode(window.matchMedia('(prefers-color-scheme: dark)').matches)
    } else if (savedTheme) {
      setIsDarkMode(savedTheme === 'dark')
    }
    if (window.matchMedia('(max-width: 767px)').matches) {
      setSidebarOpen(false)
    }
  }, [])

  useEffect(() => {
    const savedGuardrails = localStorage.getItem(userPreferenceKey(user.id, 'guardrails_enabled'))
    const savedSendBehavior = localStorage.getItem(userPreferenceKey(user.id, 'send_behavior'))
    const savedModelProvider = localStorage.getItem(userPreferenceKey(user.id, 'model_provider'))
    const savedSourceMode = localStorage.getItem(userPreferenceKey(user.id, 'source_mode'))
    setUseGuardrails(savedGuardrails !== 'false')
    setSendBehavior(savedSendBehavior === 'ctrlEnter' ? 'ctrlEnter' : 'enter')
    if (savedModelProvider && isModelProvider(savedModelProvider)) {
      setModelProvider(savedModelProvider)
    }
    if (savedSourceMode && isSourceMode(savedSourceMode)) {
      setSourceMode(savedSourceMode)
    }
  }, [user.id])

  useEffect(() => {
    let active = true
    const refreshModelStatus = async () => {
      try {
        const { data } = await api.get<ModelStatusResponse>('/models/status')
        if (!active) return
        const updatedAt = Date.now()
        setModelStatus(data)
        setModelStatusUpdatedAt(updatedAt)
        setModelStatusClock(updatedAt)
        setModelStatusError('')
      } catch (error) {
        if (!active) return
        console.error('Failed to load model availability:', error)
        const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null
        setModelStatusError(
          typeof detail === 'string'
            ? detail
            : 'Model availability is unavailable. Check Redis and your connection.'
        )
      }
    }

    void refreshModelStatus()
    const intervalId = window.setInterval(() => {
      void refreshModelStatus()
    }, 20_000)

    return () => {
      active = false
      window.clearInterval(intervalId)
    }
  }, [user.id])

  useEffect(() => {
    if (!modelStatus || !Object.values(modelStatus.models).some((status) => status.retry_after > 0)) {
      return
    }

    const intervalId = window.setInterval(() => setModelStatusClock(Date.now()), 1000)
    return () => window.clearInterval(intervalId)
  }, [modelStatus])

  useEffect(() => {
    if (!modelMenuOpen) return

    const closeOnOutsideClick = (event: PointerEvent) => {
      if (!modelPickerRef.current?.contains(event.target as Node)) {
        setModelMenuOpen(false)
      }
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setModelMenuOpen(false)
    }

    document.addEventListener('pointerdown', closeOnOutsideClick)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsideClick)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [modelMenuOpen])

  useEffect(() => {
    // Clear feedback when switching sessions
    setFeedbackGiven({})
    
    let active = true
    api.get(`/chat/sessions/${encodeURIComponent(currentSessionId)}`)
      .then(({ data }) => {
        if (active) setMessages(normalizeMessages(data.messages ?? []))
      })
      .catch((error) => {
        if (!active) return
        if (error.response?.status === 404) {
          setMessages([])
          return
        }
        console.error('Failed to load chat session:', error)
        setHistoryError('Chat history could not be loaded. Please try again.')
      })

    return () => {
      active = false
    }
  }, [currentSessionId, user.id])

  useEffect(() => {
    let active = true
    const loadChatSessions = async () => {
      try {
        let { data: sessions } = await api.get('/chat/sessions')
        const migrationKey = userStorageKey(user.id, 'chat_history_migrated')

        if (!localStorage.getItem(migrationKey)) {
          const knownSessionIds = new Set(sessions.map((session: ChatSession) => session.id))
          const savedSessions = localStorage.getItem(userStorageKey(user.id, 'chat_sessions'))
          if (savedSessions) {
            try {
              const legacySessions: ChatSession[] = JSON.parse(savedSessions)
              for (const session of legacySessions) {
                if (!session?.id || knownSessionIds.has(session.id)) continue
                const savedMessages = localStorage.getItem(
                  userStorageKey(user.id, `chat_messages_${session.id}`)
                )
                if (!savedMessages) continue
                const messages = JSON.parse(savedMessages)
                if (Array.isArray(messages) && messages.length > 0) {
                  await api.put(`/chat/sessions/${encodeURIComponent(session.id)}`, { messages })
                }
              }
            } catch (error) {
              console.error('Failed to migrate local chat history:', error)
              throw error
            }
          }
          localStorage.setItem(migrationKey, 'true')
          ;({ data: sessions } = await api.get('/chat/sessions'))
        }

        if (!active) return
        const normalizedSessions: ChatSession[] = sessions.map((session: ChatSession) => ({
          ...session,
          timestamp: normalizeTimestamp(session.timestamp)
        }))
        setChatSessions(normalizedSessions)
        setHistoryError('')
      } catch (error) {
        if (!active) return
        console.error('Failed to load chat history:', error)
        if (axios.isAxiosError(error) && error.response?.status === 404) {
          setHistoryError('Chat history API is missing. Stop the old backend and restart the app.')
        } else {
          setHistoryError('Chat history could not be loaded. Please check the backend and try again.')
        }
      }
    }

    void loadChatSessions()
    void initializeBackend()
    return () => {
      active = false
    }
  }, [user.id])

  const initializeBackend = async () => {
    setInitializing(true)
    try {
      await api.post('/initialize')
    } catch (error) {
      console.error('Failed to initialize:', error)
    } finally {
      setInitializing(false)
    }
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
  }

  const updateChatSessionForId = async (sessionId: string, messagesForSession: Message[]) => {
    if (messagesForSession.length === 0) return
    try {
      const { data } = await api.put(
        `/chat/sessions/${encodeURIComponent(sessionId)}`,
        { messages: messagesForSession }
      )
      const savedSession: ChatSession = {
        ...data,
        timestamp: new Date(data.timestamp)
      }
      setChatSessions((sessions) => [
        savedSession,
        ...sessions.filter((session) => session.id !== sessionId)
      ])
      setHistoryError('')
    } catch (error) {
      console.error('Failed to save chat history:', error)
      setHistoryError('Chat history could not be saved. Please check your connection.')
    }
  }

  const handleSend = async () => {
    if (modelSelectionUnavailable) return
    if (!input.trim() || loadingSessionId !== null) return

    // Capture the session ID at the time of sending
    const sendingSessionId = currentSessionId
    const inputText = input
    
    const userMessage: Message = {
      role: 'user',
      content: inputText,
      source_mode: sourceMode,
      timestamp: new Date()
    }

    // Immediately update UI and clear input
    const messagesWithUser = [...messages, userMessage]
    setMessages(messagesWithUser)
    setInput('')
    setLoadingSessionId(sendingSessionId)
    
    try {
      await updateChatSessionForId(sendingSessionId, messagesWithUser)
      const response = await api.post('/chat', {
        message: inputText,
        use_guardrails: useGuardrails,
        provider: modelProvider,
        source_mode: sourceMode,
      })

      const assistantMessage: Message = {
        role: 'assistant',
        content: response.data.answer,
        source_type: response.data.source_type,
        source_mode: response.data.source_mode,
        provider: response.data.provider,
        sources: response.data.sources,
        timestamp: new Date(),
        message: response.data.message,
        guardrails_enabled: response.data.guardrails_enabled
      }

      const messagesWithResponse = [...messagesWithUser, assistantMessage]
      await updateChatSessionForId(sendingSessionId, messagesWithResponse)
      
      // Only update UI if still in the same session
      if (currentSessionId === sendingSessionId) {
        setMessages(messagesWithResponse)
      } else {
        console.log(`Response for ${sendingSessionId} arrived while viewing ${currentSessionId}`)
      }
    } catch (error) {
      console.error('Error:', error)
      const errorMessage: Message = {
        role: 'assistant',
        content: getChatErrorMessage(error),
        timestamp: new Date()
      }
      
      const messagesWithError = [...messagesWithUser, errorMessage]
      await updateChatSessionForId(sendingSessionId, messagesWithError)
      
      // Only update UI if still in the same session
      if (currentSessionId === sendingSessionId) {
        setMessages(messagesWithError)
      }
    } finally {
      setLoadingSessionId(null)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    const shouldSend = sendBehavior === 'enter'
      ? e.key === 'Enter' && !e.shiftKey && !e.ctrlKey && !e.metaKey
      : e.key === 'Enter' && (e.ctrlKey || e.metaKey)
    if (shouldSend) {
      e.preventDefault()
      handleSend()
    }
  }

  const clearChat = async () => {
    setMessages([])
    try {
      await api.delete(`/chat/sessions/${encodeURIComponent(currentSessionId)}`)
      setChatSessions((sessions) => sessions.filter((session) => session.id !== currentSessionId))
      localStorage.removeItem(userStorageKey(user.id, `chat_messages_${currentSessionId}`))
    } catch (error) {
      if (!axios.isAxiosError(error) || error.response?.status !== 404) {
        console.error('Failed to clear chat history:', error)
        setHistoryError('Chat history could not be cleared. Please try again.')
      }
    }
    try {
      await api.post('/clear')
    } catch (error) {
      console.error('Failed to clear:', error)
    }
  }

  const handleLogout = async () => {
    setLoggingOut(true)
    setLogoutError('')
    try {
      await api.post('/auth/logout')
      router.replace('/login')
    } catch (error) {
      console.error('Failed to sign out:', error)
      setLogoutError('Sign out failed. Please try again.')
      setLoggingOut(false)
    }
  }

  const copyToClipboard = (text: string, index: number) => {
    navigator.clipboard.writeText(text)
    setCopiedIndex(index)
    setTimeout(() => setCopiedIndex(null), 2000)
  }

  const createNewChat = () => {
    // Clear messages from state immediately
    setMessages([])
    
    // Create new session ID
    const newSessionId = `chat_${Date.now()}`
    setCurrentSessionId(newSessionId)
    if (window.matchMedia('(max-width: 767px)').matches) setSidebarOpen(false)
    
    // Clear backend
    void api.post('/clear').catch((error) => console.error('Failed to clear:', error))
  }

  const loadChatSession = (session: ChatSession) => {
    // Don't reload if already on this session
    if (currentSessionId === session.id) {
      console.log('Already on session:', session.id)
      return
    }
    
    console.log('Switching from session:', currentSessionId, 'to session:', session.id)
    
    // Just update the session ID - don't save current messages
    // The useEffect will handle loading the new session's messages
    setCurrentSessionId(session.id)
    if (window.matchMedia('(max-width: 767px)').matches) setSidebarOpen(false)
  }

  const deleteSession = async (sessionId: string, e: React.MouseEvent) => {
    // Prevent the click from triggering the session load
    e.stopPropagation()
    
    console.log('Deleting session:', sessionId)
    
    try {
      await api.delete(`/chat/sessions/${encodeURIComponent(sessionId)}`)
    } catch (error) {
      if (!axios.isAxiosError(error) || error.response?.status !== 404) {
        console.error('Failed to delete chat session:', error)
        setHistoryError('Chat could not be deleted. Please try again.')
        return
      }
    }

    setChatSessions((sessions) => sessions.filter((session) => session.id !== sessionId))
    localStorage.removeItem(userStorageKey(user.id, `chat_messages_${sessionId}`))
    
    // If we deleted the current session, create a new one
    if (currentSessionId === sessionId) {
      console.log('Deleted current session, creating new one')
      setMessages([])
      setCurrentSessionId(`chat_${Date.now()}`)
    }
  }

  const handleFeedback = (index: number, type: 'up' | 'down') => {
    setFeedbackGiven(prev => ({
      ...prev,
      [index]: prev[index] === type ? null : type
    }))
    
    // You can add API call here to save feedback to backend
    console.log(`Feedback for message ${index}: ${type}`)
  }

  const handleRegenerate = async (index: number) => {
    if (loadingSessionId !== null || index < 1) return
    const regeneratingSessionId = currentSessionId
    
    // Get the user message before this response
    const userMessage = messages[index - 1]
    if (userMessage.role !== 'user') return
    
    setLoadingSessionId(currentSessionId)
    
    try {
      const response = await api.post('/chat', {
        message: userMessage.content,
        use_guardrails: useGuardrails,
        provider: modelProvider,
        source_mode: userMessage.source_mode ?? sourceMode,
      })

      const assistantMessage: Message = {
        role: 'assistant',
        content: response.data.answer,
        source_type: response.data.source_type,
        source_mode: response.data.source_mode,
        provider: response.data.provider,
        sources: response.data.sources,
        timestamp: new Date(),
        message: response.data.message,
        guardrails_enabled: response.data.guardrails_enabled
      }

      const updatedMessages = [
        ...messages.slice(0, index),
        assistantMessage,
        ...messages.slice(index + 1)
      ]
      await updateChatSessionForId(regeneratingSessionId, updatedMessages)
      if (currentSessionId === regeneratingSessionId) setMessages(updatedMessages)
    } catch (error) {
      console.error('Error regenerating:', error)
    } finally {
      setLoadingSessionId(null)
    }
  }

  return (
    <div className={`h-screen flex overflow-hidden transition-colors duration-300 ${
      isDarkMode ? 'bg-slate-950' : 'bg-gray-50'
    }`}>
      {/* Animated Background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className={`absolute top-1/4 left-1/4 w-96 h-96 rounded-full blur-3xl animate-pulse ${
          isDarkMode ? 'bg-blue-500/10' : 'bg-blue-400/20'
        }`}></div>
        <div className={`absolute bottom-1/4 right-1/4 w-96 h-96 rounded-full blur-3xl animate-pulse delay-1000 ${
          isDarkMode ? 'bg-cyan-500/10' : 'bg-cyan-400/20'
        }`}></div>
      </div>

      {/* Sidebar */}
      {sidebarOpen && (
        <button
          type="button"
          aria-label="Close conversations sidebar"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-20 bg-black/30 md:hidden"
        />
      )}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ x: -320 }}
            animate={{ x: 0 }}
            exit={{ x: -320 }}
            transition={{ type: 'spring', damping: 20 }}
            className={`fixed inset-y-0 left-0 z-30 flex w-[272px] flex-col border-r shadow-xl md:relative md:z-10 md:shadow-none ${
              isDarkMode ? 'bg-slate-900/50 border-slate-700/50' : 'bg-white/80 border-gray-200'
            }`}
          >
            <div className={`flex items-center gap-2 px-4 pb-3 pt-5 ${
              isDarkMode ? 'text-slate-100' : 'text-slate-900'
            }`}>
              <span className="grid h-[30px] w-[30px] place-items-center rounded-lg bg-blue-600 text-white">
                <Brain className="h-4 w-4" />
              </span>
              <span className="text-base font-bold">Knowledge Assistant</span>
            </div>
            <div className="px-3 pb-2">
              <button
                onClick={createNewChat}
                className="flex w-full items-center justify-center gap-2 rounded-[10px] bg-blue-600 px-4 py-2.5 font-semibold text-white transition-colors hover:bg-blue-500"
              >
                <Plus className="h-4 w-4" />
                <span>New chat</span>
              </button>
            </div>

            {/* Search */}
            <div className="p-4">
              <div className="relative">
                <Search className={`absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 ${
                  isDarkMode ? 'text-slate-400' : 'text-gray-400'
                }`} />
                <input
                  type="text"
                  placeholder="Search conversations"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className={`w-full pl-10 pr-4 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-transparent ${
                    isDarkMode 
                      ? 'bg-slate-800/50 border-slate-700/50 text-slate-200 placeholder-slate-500' 
                      : 'bg-gray-100 border-gray-200 text-gray-900 placeholder-gray-400'
                  }`}
                />
              </div>
            </div>

            {/* Chat History */}
            <div className="flex-1 overflow-y-auto px-2 py-1">
              {visibleChatSessions.length === 0 ? (
                <p className={`px-3 py-4 text-sm ${
                  isDarkMode ? 'text-slate-500' : 'text-gray-500'
                }`}>
                  {searchQuery.trim()
                    ? 'No matches.'
                    : 'Your conversations will appear here.'}
                </p>
              ) : visibleChatSessions.map((session) => (
                <div key={session.id} className="group relative mb-1">
                  <button
                    type="button"
                    onClick={() => loadChatSession(session)}
                    className={`block w-full truncate rounded-lg py-2 pl-2.5 pr-9 text-left text-sm transition-colors ${
                      currentSessionId === session.id
                        ? (isDarkMode ? 'bg-blue-500/15 text-blue-200' : 'bg-blue-50 text-blue-800')
                        : (isDarkMode ? 'text-slate-300 hover:bg-slate-800' : 'text-slate-700 hover:bg-gray-100')
                    }`}
                  >
                    {session.title}
                  </button>
                  <button
                    type="button"
                    onClick={(event) => deleteSession(session.id, event)}
                    aria-label={`Delete ${session.title}`}
                    title="Delete chat"
                    className={`absolute right-1 top-1/2 -translate-y-1/2 rounded-md p-1 opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100 ${
                      isDarkMode
                        ? 'text-slate-500 hover:bg-red-500/15 hover:text-red-400'
                        : 'text-slate-400 hover:bg-red-50 hover:text-red-600'
                    }`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>

            {/* Sidebar Footer */}
            <div className={`relative p-4 border-t ${
              isDarkMode ? 'border-slate-700/50' : 'border-gray-200'
            }`}>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => {
                    setAccountMenuOpen((open) => !open)
                  }}
                  aria-expanded={accountMenuOpen}
                  aria-label={`Account: ${user.email}`}
                  title={user.email}
                  className={`flex min-w-0 flex-1 items-center gap-3 rounded-lg p-1 text-left transition-colors ${
                    isDarkMode ? 'hover:bg-slate-800/70' : 'hover:bg-gray-100'
                  }`}
                >
                  <div className={`flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
                    isDarkMode ? 'bg-purple-500/20 text-purple-300' : 'bg-purple-100 text-purple-700'
                  }`}>
                    {getDisplayName(user).charAt(0).toUpperCase()}
                  </div>
                  <div className="min-w-0">
                    <p className={`truncate text-sm font-medium ${
                      isDarkMode ? 'text-slate-200' : 'text-gray-900'
                    }`}>
                      {getDisplayName(user)}
                    </p>
                    <p className={`truncate text-xs ${
                      isDarkMode ? 'text-slate-500' : 'text-gray-500'
                    }`}>
                      {user.email}
                    </p>
                  </div>
                  <ChevronDown className={`ml-auto h-4 w-4 flex-shrink-0 transition-transform ${
                    accountMenuOpen ? 'rotate-180' : ''
                  }`} />
                </button>
                <button
                  type="button"
                  onClick={toggleTheme}
                  aria-label={isDarkMode ? 'Switch to light theme' : 'Switch to dark theme'}
                  title={isDarkMode ? 'Switch to light theme' : 'Switch to dark theme'}
                  className={`flex-shrink-0 rounded-lg p-2 transition-colors ${
                    isDarkMode
                      ? 'text-slate-400 hover:bg-slate-700/50 hover:text-blue-300'
                      : 'text-gray-500 hover:bg-gray-200 hover:text-blue-600'
                  }`}
                >
                  {isDarkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
                </button>
                <button
                  type="button"
                  onClick={() => router.push('/settings/appearance')}
                  aria-label="Settings"
                  title="Settings"
                  className={`flex-shrink-0 rounded-lg p-2 transition-colors ${
                    isDarkMode
                      ? 'text-slate-400 hover:bg-slate-700/50 hover:text-blue-400'
                      : 'text-gray-500 hover:bg-gray-200 hover:text-blue-600'
                  }`}
                >
                  <Settings className="h-4 w-4" />
                </button>
              </div>
              {accountMenuOpen && (
                <div
                  role="menu"
                  aria-label="Account menu"
                  className={`absolute bottom-full left-2 right-2 z-30 mb-2 rounded-2xl border p-2 shadow-2xl ${
                    isDarkMode
                      ? 'border-slate-700 bg-slate-900 text-slate-100'
                      : 'border-gray-200 bg-white text-gray-900'
                  }`}
                >
                  <div className="flex items-center gap-3 px-3 py-3">
                    <div className={`flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
                      isDarkMode ? 'bg-purple-500/20 text-purple-300' : 'bg-purple-100 text-purple-700'
                    }`}>
                      {getDisplayName(user).charAt(0).toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">{getDisplayName(user)}</p>
                      <p className={`truncate text-xs ${
                        isDarkMode ? 'text-slate-400' : 'text-gray-500'
                      }`}>
                        {user.email}
                      </p>
                    </div>
                  </div>
                  <div className={`my-1 border-t ${
                    isDarkMode ? 'border-slate-700' : 'border-gray-200'
                  }`} />
                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setAccountMenuOpen(false)
                      router.push('/settings/appearance')
                    }}
                    className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                      isDarkMode ? 'hover:bg-slate-800' : 'hover:bg-gray-100'
                    }`}
                  >
                    <Settings className="h-4 w-4" />
                    Settings
                  </button>
                  <div className={`my-1 border-t ${
                    isDarkMode ? 'border-slate-700' : 'border-gray-200'
                  }`} />
                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    disabled={loggingOut}
                    className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors disabled:opacity-50 ${
                      isDarkMode
                        ? 'text-slate-300 hover:bg-slate-800 hover:text-white'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`}
                  >
                    <LogOut className="h-4 w-4" />
                    {loggingOut ? 'Signing out...' : 'Log out'}
                  </button>
                </div>
              )}
              {logoutError && <p role="alert" className="mb-3 text-xs text-red-400">{logoutError}</p>}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="flex-1 flex flex-col relative z-10">
        {/* Header */}
        <div className={`flex items-center gap-3 border-b px-4 py-3 sm:px-5 ${
          isDarkMode ? 'bg-slate-900/70 border-slate-700/50' : 'bg-white border-gray-200'
        }`}>
          <button
            type="button"
            onClick={() => setSidebarOpen((open) => !open)}
            aria-label={sidebarOpen ? 'Close conversations' : 'Open conversations'}
            className={`grid h-9 w-9 flex-shrink-0 place-items-center rounded-lg transition-colors ${
              isDarkMode ? 'text-slate-400 hover:bg-slate-800 hover:text-slate-100' : 'text-slate-500 hover:bg-gray-100 hover:text-slate-900'
            }`}
          >
            <Menu className="h-5 w-5" />
          </button>
          <h1 className={`min-w-0 flex-1 truncate text-sm font-semibold ${
            isDarkMode ? 'text-slate-100' : 'text-slate-900'
          }`}>
            {currentChatTitle}
          </h1>
          <div className="flex flex-shrink-0 items-center gap-2.5" title="Daily credits">
            <span className={`whitespace-nowrap text-xs ${
              isDarkMode ? 'text-slate-400' : 'text-slate-500'
            }`}>
              {creditsLabel}
            </span>
            <div className={`hidden h-1.5 w-[84px] overflow-hidden rounded-full md:block ${
              isDarkMode ? 'bg-slate-700' : 'bg-slate-200'
            }`}>
              <div
                className={`h-full transition-[width] duration-300 ${
                  dailyCreditLimit && dailyCreditPercentage < 25 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${dailyCreditPercentage}%` }}
              />
            </div>
          </div>
        </div>
        {historyError && <p role="alert" className="border-b border-red-500/20 px-5 py-2 text-right text-xs text-red-500">{historyError}</p>}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <div className="h-full overflow-y-auto px-5 sm:px-8">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="mx-auto max-w-[760px] pt-[7vh] pb-8"
              >
                <h2 className={`mb-2 text-[clamp(26px,4vw,38px)] font-bold leading-tight tracking-tight ${
                  isDarkMode ? 'text-white' : 'text-gray-900'
                }`}>
                  What would you like to know?
                </h2>
                <p className={`mb-7 max-w-[52ch] text-[15px] leading-relaxed ${
                  isDarkMode ? 'text-slate-400' : 'text-gray-500'
                }`}>
                  Ask a question and I’ll answer from your uploaded documents, or switch to general knowledge below.
                </p>
                <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  {promptSuggestions.map((prompt) => (
                    <button
                      type="button"
                      key={prompt.title}
                      onClick={() => {
                        setInput(`${prompt.title}: `)
                        inputRef.current?.focus()
                      }}
                      className={`flex flex-col gap-1 rounded-xl border px-4 py-3.5 text-left transition-colors ${
                        isDarkMode
                          ? 'border-slate-700 bg-slate-900/70 hover:border-blue-500/70 hover:bg-slate-800'
                          : 'border-slate-200 bg-white hover:border-blue-400 hover:shadow-sm'
                      }`}
                    >
                      <span className={`text-sm font-semibold ${
                        isDarkMode ? 'text-slate-100' : 'text-slate-900'
                      }`}>
                        {prompt.title}
                      </span>
                      <span className={`text-[13px] ${
                        isDarkMode ? 'text-slate-400' : 'text-slate-500'
                      }`}>
                        {prompt.description}
                      </span>
                    </button>
                  ))}
                </div>
              </motion.div>
            </div>
          ) : (
            <div className="max-w-4xl mx-auto w-full px-6 py-8 space-y-6">
              <AnimatePresence>
                {messages.map((message, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 20, scale: 0.95 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.95 }}
                    transition={{ duration: 0.3 }}
                    onMouseEnter={() => setHoveredMessage(index)}
                    onMouseLeave={() => setHoveredMessage(null)}
                    className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'} group`}
                  >
                    <div className={`max-w-[80%] ${message.role === 'user' ? 'order-2' : 'order-1'}`}>
                      {message.role === 'assistant' && (
                        <div className="flex items-center space-x-3 mb-3">
                          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
                            <Sparkles className="w-4 h-4 text-white" />
                          </div>
                          <span className={`text-sm font-medium ${
                            isDarkMode ? 'text-slate-400' : 'text-gray-600'
                          }`}>AI Assistant</span>
                          {message.provider && (
                            <span className={`rounded-md px-2 py-1 text-[10px] ${
                              isDarkMode
                                ? 'bg-slate-700/70 text-slate-300'
                                : 'bg-gray-100 text-gray-600'
                            }`}>
                              {modelProviderOptions.find((option) => option.value === message.provider)?.label}
                            </span>
                          )}
                          {message.source_type === 'knowledge_base' && message.guardrails_enabled !== false && (
                            <div className={`flex items-center space-x-1 px-2 py-1 border rounded-md ${
                              isDarkMode 
                                ? 'bg-blue-500/10 border-blue-500/30' 
                                : 'bg-blue-50 border-blue-200'
                            }`}>
                              <BookOpen className={`w-3 h-3 ${
                                isDarkMode ? 'text-blue-400' : 'text-blue-600'
                              }`} />
                              <span className={`text-xs ${
                                isDarkMode ? 'text-blue-400' : 'text-blue-600'
                              }`}>Knowledge Base</span>
                            </div>
                          )}
                        </div>
                      )}
                      
                      <div className={`relative ${
                        message.role === 'user'
                          ? 'rounded-[16px_16px_4px_16px] bg-blue-600 px-4 py-2.5 text-white'
                          : (isDarkMode
                            ? 'bg-transparent px-0 py-0 text-slate-100'
                            : 'bg-transparent px-0 py-0 text-slate-900')
                      }`}>
                        <ReactMarkdown className={`prose max-w-none prose-p:leading-relaxed ${
                          message.role === 'user' 
                            ? 'prose-invert' 
                            : (isDarkMode ? 'prose-invert prose-pre:bg-slate-900/50 prose-pre:border prose-pre:border-slate-700/50' : 'prose-gray')
                        }`}>
                          {message.content}
                        </ReactMarkdown>
                        
                        {/* Action Buttons */}
                        {message.role === 'assistant' && hoveredMessage === index && (
                          <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="flex items-center space-x-2 mt-4 pt-4 border-t border-slate-700/50"
                          >
                            <button
                              onClick={() => copyToClipboard(message.content, index)}
                              className="p-2 hover:bg-slate-700/50 rounded-lg transition-colors"
                              title="Copy"
                            >
                              {copiedIndex === index ? (
                                <Check className="w-4 h-4 text-green-400" />
                              ) : (
                                <Copy className="w-4 h-4 text-slate-400" />
                              )}
                            </button>
                            <button 
                              onClick={() => handleFeedback(index, 'up')}
                              className={`p-2 rounded-lg transition-colors ${
                                isDarkMode ? 'hover:bg-slate-700/50' : 'hover:bg-gray-100'
                              }`}
                              title="Good response"
                            >
                              <ThumbsUp className={`w-4 h-4 transition-colors ${
                                feedbackGiven[index] === 'up' 
                                  ? 'text-green-500 fill-green-500' 
                                  : (isDarkMode 
                                      ? 'text-slate-400 hover:text-green-400' 
                                      : 'text-gray-400 hover:text-green-500')
                              }`} />
                            </button>
                            <button 
                              onClick={() => handleFeedback(index, 'down')}
                              className={`p-2 rounded-lg transition-colors ${
                                isDarkMode ? 'hover:bg-slate-700/50' : 'hover:bg-gray-100'
                              }`}
                              title="Bad response"
                            >
                              <ThumbsDown className={`w-4 h-4 transition-colors ${
                                feedbackGiven[index] === 'down' 
                                  ? 'text-red-500 fill-red-500' 
                                  : (isDarkMode 
                                      ? 'text-slate-400 hover:text-red-400' 
                                      : 'text-gray-400 hover:text-red-500')
                              }`} />
                            </button>
                            <button 
                              onClick={() => handleRegenerate(index)}
                              disabled={loading}
                              className={`p-2 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                                isDarkMode ? 'hover:bg-slate-700/50' : 'hover:bg-gray-100'
                              }`}
                              title="Regenerate"
                            >
                              <RefreshCw className={`w-4 h-4 transition-colors ${
                                loading 
                                  ? (isDarkMode ? 'text-slate-600 animate-spin' : 'text-gray-400 animate-spin')
                                  : (isDarkMode ? 'text-slate-400 hover:text-blue-400' : 'text-gray-400 hover:text-blue-500')
                              }`} />
                            </button>
                          </motion.div>
                        )}
                        
                        {message.sources && message.sources.length > 0 && (
                          <details className="mt-4 pt-4 border-t border-slate-700/50">
                            <summary className="cursor-pointer text-sm text-slate-400 hover:text-blue-400 flex items-center space-x-2 transition-colors">
                              <ChevronDown className="w-4 h-4" />
                              <span className="font-medium">{message.sources.length} source{message.sources.length > 1 ? 's' : ''}</span>
                            </summary>
                            <div className="mt-4 space-y-3">
                              {message.sources.map((source, idx) => (
                                <motion.div
                                  key={idx}
                                  initial={{ opacity: 0, x: -20 }}
                                  animate={{ opacity: 1, x: 0 }}
                                  transition={{ delay: idx * 0.1 }}
                                  className="p-4 rounded-xl bg-slate-900/50 border border-slate-700/50 hover:border-blue-500/30 transition-all duration-200"
                                >
                                  <div className="flex items-center justify-between mb-2">
                                    <div className="flex items-center space-x-2">
                                      <FileText className="w-4 h-4 text-blue-400" />
                                      <span className="text-sm font-medium text-slate-300">
                                        {source.title || `${source.source} - ${source.page}`}
                                      </span>
                                    </div>
                                    {source.relevance_score && (
                                      <span className="px-2 py-1 bg-green-500/10 border border-green-500/30 rounded-md text-xs font-medium text-green-400">
                                        {source.relevance_score}
                                      </span>
                                    )}
                                  </div>
                                  <p className="text-sm text-slate-400 leading-relaxed">{source.content}</p>
                                  {source.extraction_method && (
                                    <div className="mt-2 text-xs text-slate-600">
                                      Method: {source.extraction_method}
                                    </div>
                                  )}
                                </motion.div>
                              ))}
                            </div>
                          </details>
                        )}
                      </div>

                      {message.role === 'assistant' && message.message && message.guardrails_enabled !== false && (
                        <div className={`mt-2 px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-1.5 ${
                          message.source_type === 'knowledge_base'
                            ? (isDarkMode ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' : 'bg-blue-50 text-blue-600 border border-blue-200')
                            : (isDarkMode ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' : 'bg-amber-50 text-amber-600 border border-amber-200')
                        }`}>
                          <span>{message.message}</span>
                        </div>
                      )}

                      {message.role === 'user' && (
                        <div className="flex items-center justify-end space-x-2 mt-2">
                          <span className={`text-xs ${
                            isDarkMode ? 'text-slate-600' : 'text-gray-500'
                          }`}>You</span>
                        </div>
                      )}
                    </div>
                  </motion.div>
                ))}
              </AnimatePresence>
              
              {loading && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex items-center space-x-3"
                >
                  <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center animate-pulse shadow-lg shadow-blue-500/30">
                    <Loader2 className="w-4 h-4 text-white animate-spin" />
                  </div>
                  <div className="flex space-x-1">
                    <motion.div
                      animate={{ y: [0, -8, 0] }}
                      transition={{ duration: 0.6, repeat: Infinity, delay: 0 }}
                      className="w-2 h-2 bg-blue-500 rounded-full"
                    />
                    <motion.div
                      animate={{ y: [0, -8, 0] }}
                      transition={{ duration: 0.6, repeat: Infinity, delay: 0.2 }}
                      className="w-2 h-2 bg-cyan-500 rounded-full"
                    />
                    <motion.div
                      animate={{ y: [0, -8, 0] }}
                      transition={{ duration: 0.6, repeat: Infinity, delay: 0.4 }}
                      className="w-2 h-2 bg-blue-500 rounded-full"
                    />
                  </div>
                </motion.div>
              )}
              
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className={`border-t px-3 pb-2 pt-2 sm:px-5 sm:pb-3 ${
          isDarkMode 
            ? 'border-slate-700 bg-slate-950' 
            : 'border-slate-200 bg-[#f6f7fb]'
        }`}>
          <div className="mx-auto max-w-[760px]">
            <div className="relative">
              <div className={`rounded-2xl border p-2.5 shadow-sm transition-colors focus-within:border-blue-500 ${
                isDarkMode ? 'border-slate-700 bg-slate-900' : 'border-slate-200 bg-white'
              }`}>
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={handleInputChange}
                  onKeyDown={handleKeyDown}
                  placeholder={sourceMode === 'documents'
                    ? 'Ask a question about your documents…'
                    : 'Ask anything…'}
                  aria-label="Message"
                  rows={1}
                  className={`max-h-40 min-h-[44px] w-full resize-none border-0 bg-transparent px-2 py-2 text-[15px] outline-none ring-0 placeholder:text-slate-400 focus:ring-0 ${
                    isDarkMode ? 'text-slate-100' : 'text-slate-900'
                  }`}
                  disabled={loading}
                />
                <div className="flex flex-wrap items-center gap-2 px-1 pb-1 pt-2">
                  <div
                    className={`inline-flex rounded-[9px] p-0.5 ${
                      isDarkMode ? 'bg-slate-800' : 'bg-slate-100'
                    }`}
                    role="group"
                    aria-label="Answer source"
                  >
                    {sourceModeOptions.map((option) => (
                      <button
                        key={option.value}
                        type="button"
                        aria-pressed={sourceMode === option.value}
                        onClick={() => {
                          setSourceMode(option.value)
                          localStorage.setItem(userPreferenceKey(user.id, 'source_mode'), option.value)
                        }}
                        className={`rounded-[7px] px-2.5 py-1.5 text-xs transition-colors sm:px-3 ${
                          sourceMode === option.value
                            ? (isDarkMode
                              ? 'bg-slate-700 text-slate-100 shadow-sm'
                              : 'bg-white font-semibold text-slate-900 shadow-sm')
                            : (isDarkMode
                              ? 'text-slate-400 hover:text-slate-200'
                              : 'text-slate-500 hover:text-slate-900')
                        }`}
                      >
                        {option.label}
                      </button>
                    ))}
                  </div>

                  <button
                    type="button"
                    onClick={() => setUploadModalOpen(true)}
                    aria-label="Add knowledge"
                    title="Add knowledge"
                    className={`grid h-8 w-8 flex-shrink-0 place-items-center rounded-lg transition-colors ${
                      isDarkMode
                        ? 'text-slate-400 hover:bg-slate-800 hover:text-slate-100'
                        : 'text-slate-500 hover:bg-slate-100 hover:text-slate-900'
                    }`}
                  >
                    <Plus className="h-4 w-4" />
                  </button>

                  <span className="hidden flex-1 sm:block" />

                  <div className="relative" ref={modelPickerRef}>
                    <button
                      type="button"
                      id="model-provider-button"
                      aria-haspopup="listbox"
                      aria-expanded={modelMenuOpen}
                      aria-label={`Choose AI provider. ${modelStatusMessage}`}
                      onClick={() => setModelMenuOpen((open) => !open)}
                      className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[13px] transition-colors ${
                        isDarkMode
                          ? 'text-slate-400 hover:bg-slate-800 hover:text-slate-100'
                          : 'text-slate-500 hover:bg-slate-100 hover:text-slate-900'
                      }`}
                    >
                      <span className={`h-2 w-2 flex-shrink-0 rounded-full ${
                        selectedModelStatus?.available ? 'bg-emerald-500' : 'bg-amber-500'
                      }`} />
                      <span>{modelProviderOptions.find((option) => option.value === modelProvider)?.label}</span>
                      <ChevronDown className="h-3 w-3" />
                    </button>
                    {modelMenuOpen && (
                      <div
                        role="listbox"
                        aria-labelledby="model-provider-button"
                        className={`absolute bottom-full right-0 z-40 mb-2 w-[270px] rounded-xl border p-1.5 shadow-xl ${
                          isDarkMode
                            ? 'border-slate-700 bg-slate-900'
                            : 'border-slate-200 bg-white'
                        }`}
                      >
                        {modelProviderOptions.map((option) => {
                          const status = modelStatus?.models[option.value]
                          const description = modelStatusError
                            ? 'Status unavailable; the server will check when you send.'
                            : status && !status.available
                              ? status.reason ?? 'Currently unavailable'
                              : option.description
                          return (
                            <button
                              key={option.value}
                              type="button"
                              role="option"
                              aria-selected={modelProvider === option.value}
                              disabled={Boolean(status && !status.available)}
                              onClick={() => {
                                setModelProvider(option.value)
                                localStorage.setItem(userPreferenceKey(user.id, 'model_provider'), option.value)
                                setModelMenuOpen(false)
                              }}
                              className={`flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
                                isDarkMode
                                  ? 'hover:bg-slate-800 aria-selected:bg-blue-500/15'
                                  : 'hover:bg-slate-50 aria-selected:bg-blue-50'
                              }`}
                            >
                              <span className={`mt-1.5 h-2 w-2 flex-shrink-0 rounded-full ${
                                status?.available ? 'bg-emerald-500' : 'bg-amber-500'
                              }`} />
                              <span className="min-w-0">
                                <span className={`block text-sm font-semibold ${
                                  isDarkMode ? 'text-slate-100' : 'text-slate-900'
                                }`}>
                                  {option.label}
                                </span>
                                <span className={`block text-xs leading-relaxed ${
                                  isDarkMode ? 'text-slate-400' : 'text-slate-500'
                                }`}>
                                  {description}
                                </span>
                              </span>
                            </button>
                          )
                        })}
                      </div>
                    )}
                  </div>

                  <motion.button
                    whileTap={{ scale: 0.94 }}
                    type="button"
                    onClick={handleSend}
                    disabled={loading || !input.trim() || modelSelectionUnavailable}
                    aria-label="Send message"
                    title="Send message"
                    className={`grid h-9 w-9 flex-shrink-0 place-items-center rounded-[10px] transition-colors disabled:cursor-default disabled:opacity-40 ${
                      isDarkMode
                        ? 'bg-blue-500 text-white hover:bg-blue-400'
                        : 'bg-blue-600 text-white hover:bg-blue-500'
                    }`}
                  >
                    {loading
                      ? <Loader2 className="h-4 w-4 animate-spin" />
                      : <ArrowUp className="h-4 w-4" />}
                  </motion.button>
                </div>
              </div>
            </div>
            
            <div className="flex items-center justify-between mt-4 px-2">
              <div className={`text-xs ${
                isDarkMode ? 'text-slate-600' : 'text-gray-500'
              }`}>
                {sendBehavior === 'enter'
                  ? 'Enter to send · Shift + Enter for a new line'
                  : 'Ctrl + Enter to send · Enter for a new line'}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Upload Modal */}
      <UploadModal
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        onUploadSuccess={() => {
          // Optionally refresh knowledge base or show notification
          console.log('File uploaded successfully')
        }}
      />
    </div>
  )
}

export default function Home() {
  return <AuthGate>{(user) => <Dashboard user={user} />}</AuthGate>
}
