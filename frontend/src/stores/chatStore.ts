import { create } from "zustand"
import type { Message, ChatState } from "@/types"
import { chatApi } from "@/lib/api"
import { createStreamHandler } from "@/lib/streaming"

interface ChatActions {
  // 添加消息
  addMessage: (message: Message) => void
  // 更新流式消息
  updateStreamingMessage: (content: string) => void
  // 完成流式消息
  finishStreamingMessage: () => void
  // 发送消息（流式）
  sendMessageStream: (content: string) => Promise<void>
  // 设置加载状态
  setLoading: (loading: boolean) => void
  // 设置错误
  setError: (error: string | null) => void
  // 清空错误
  clearError: () => void
  // 清空消息
  clearMessages: () => void
  // 重置状态
  reset: () => void
}

type ChatStore = ChatState & ChatActions

const initialState: ChatState = {
  messages: [],
  sessionId: null,
  isLoading: false,
  error: null,
  streamingMessage: "",
}

export const useChatStore = create<ChatStore>((set, get) => ({
  ...initialState,

  addMessage: (message) => {
    set((state) => ({
      messages: [...state.messages, message],
    }))
  },

  updateStreamingMessage: (content) => {
    set((state) => ({
      streamingMessage: state.streamingMessage + content,
    }))
  },

  finishStreamingMessage: () => {
    const { streamingMessage } = get()
    if (streamingMessage) {
      get().addMessage({
        role: "assistant",
        content: streamingMessage,
        timestamp: Date.now(),
      })
      set({ streamingMessage: "" })
    }
  },

  sendMessageStream: async (content: string) => {
    const { sessionId, addMessage, updateStreamingMessage, finishStreamingMessage } = get()

    // 清空之前的流式消息和错误
    set({ streamingMessage: "", error: null, isLoading: true })

    // 添加用户消息
    addMessage({
      role: "user",
      content,
      timestamp: Date.now(),
    })

    try {
      // 创建流式处理器
      const handler = createStreamHandler(
        // onToken
        (token) => {
          updateStreamingMessage(token)
        },
        // onDone
        (newSessionId) => {
          finishStreamingMessage()
          set({
            sessionId: newSessionId || sessionId,
            isLoading: false,
          })
        },
        // onError
        (error) => {
          set({
            error,
            isLoading: false,
            streamingMessage: "",
          })
        }
      )

      // 开始流式请求
      const eventSource = chatApi.sendMessageStream({
        message: content,
        session_id: sessionId || undefined,
        stream: true,
      })

      handler.start(eventSource)
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "发送消息失败"
      set({
        error: errorMessage,
        isLoading: false,
        streamingMessage: "",
      })
    }
  },

  setLoading: (loading) => {
    set({ isLoading: loading })
  },

  setError: (error) => {
    set({ error })
  },

  clearError: () => {
    set({ error: null })
  },

  clearMessages: () => {
    set({ messages: [], streamingMessage: "" })
  },

  reset: () => {
    set(initialState)
  },
}))
