/**
 * Zustand Store 集成 Vercel AI SDK useChat hook
 *
 * 这个新的实现使用 Vercel AI SDK 的 useChat hook，
 * 替代之前的自定义 EventSource + SSE 流式处理逻辑。
 */

import { create } from "zustand"
import type { Message as UIMessage } from "@/types"

interface ChatStateWithAI {
  // 会话 ID
  sessionId: string | null
  // 错误信息
  error: string | null
}

interface ChatActions {
  // 设置会话 ID
  setSessionId: (sessionId: string | null) => void
  // 设置错误
  setError: (error: string | null) => void
  // 清空错误
  clearError: () => void
  // 重置状态
  reset: () => void
}

type ChatStoreWithAI = ChatStateWithAI & ChatActions

const initialState: ChatStateWithAI = {
  sessionId: null,
  error: null,
}

/**
 * 使用 Vercel AI SDK 的新 Chat Store
 *
 * 注意：消息状态现在由 useChat hook 管理，不再存储在 Zustand 中。
 * 这个 store 只管理会话级别的状态（session_id, error）。
 */
export const useChatStoreWithAI = create<ChatStoreWithAI>((set) => ({
  ...initialState,

  setSessionId: (sessionId) => {
    set({ sessionId })
  },

  setError: (error) => {
    set({ error })
  },

  clearError: () => {
    set({ error: null })
  },

  reset: () => {
    set(initialState)
  },
}))

/**
 * 转换函数：将 UI Message 格式转换为 AI SDK 格式
 */
export function convertToAIMessage(message: UIMessage) {
  return {
    role: message.role,
    content: message.content,
  }
}

/**
 * 转换函数：将 AI SDK Message 格式转换为 UI 格式
 */
export function convertFromAIMessage(message: any): UIMessage {
  return {
    role: message.role,
    content: message.content || message.parts?.map((p: any) => p.type === "text" ? p.text : "").join(""),
    timestamp: Date.now(),
  }
}
