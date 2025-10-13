// API 消息类型
export interface Message {
  role: "user" | "assistant" | "system"
  content: string
  timestamp?: number
}

// 聊天请求
export interface ChatRequest {
  message: string
  session_id?: string
  stream?: boolean
}

// 聊天响应（非流式）
export interface ChatResponse {
  response: string
  session_id: string
}

// 流式响应事件
export interface StreamEvent {
  type: "token" | "done" | "error"
  content: string
  session_id?: string
}

// 错误响应
export interface ErrorResponse {
  detail: string
}

// 聊天状态
export interface ChatState {
  messages: Message[]
  sessionId: string | null
  isLoading: boolean
  error: string | null
  streamingMessage: string
}

// ===== 语音相关类型 =====

// 语音转文本请求
export interface TranscribeRequest {
  audio: Blob | File
  language?: string
  session_id?: string
}

// 语音转文本响应
export interface TranscribeResponse {
  text: string
  language: string
  confidence?: number
}

// 文本转语音请求
export interface SynthesizeRequest {
  text: string
  voice?: string
  rate?: number
  volume?: number
  stream?: boolean
}

// 文本转语音响应
export interface SynthesizeResponse {
  audio_url?: string
  audio_data?: string // base64 编码的音频数据
}

// 语音录制状态
export type RecordingState = "idle" | "recording" | "processing" | "error"

// TTS 播放状态
export type PlaybackState = "idle" | "loading" | "playing" | "paused" | "error"
