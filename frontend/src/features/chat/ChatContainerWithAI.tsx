/**
 * Chat Container 使用 Vercel AI SDK
 *
 * 这个新实现使用 @ai-sdk/react 的 useChat hook，
 * 完全替代了之前的自定义流式处理逻辑。
 */

import React from "react"
import { Card } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import { ScrollArea } from "@/components/ui/ScrollArea"
import { Input } from "@/components/ui/Input"
import { useToast } from "@/hooks/useToast"
import { Trash2, Send } from "lucide-react"
import { useChat } from "@ai-sdk/react"
import { DefaultChatTransport } from "ai"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import rehypeHighlight from "rehype-highlight"

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"

export const ChatContainerWithAI: React.FC = () => {
  const { toast } = useToast()
  const [input, setInput] = React.useState("")

  // 使用 Vercel AI SDK 的 useChat hook
  const {
    messages,
    sendMessage,
    status,
    error,
    stop,
  } = useChat({
    transport: new DefaultChatTransport({
      api: `${API_BASE_URL}/api/v1/chat`,
      streamProtocol: "data",
      prepareSendMessagesRequest: ({ messages }) => {
        // 转换为后端期望的格式
        const lastMessage = messages[messages.length - 1]
        const content = lastMessage.parts
          .filter((part) => part.type === "text")
          .map((part) => (part as any).text)
          .join("")

        return {
          body: {
            message: content,
            stream: true,
            session_id: "web-session",
          },
        }
      },
      fetch: async (url, options) => {
        // 发送请求到后端（body 已经在 prepareSendMessagesRequest 中准备好了）
        const response = await fetch(url, options)

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`)
        }

        // 后端返回 SSE 格式: data: {json}\n\n
        // 需要转换为 AI SDK 期望的 data stream protocol
        const reader = response.body?.getReader()
        const decoder = new TextDecoder()
        const encoder = new TextEncoder()

        return new Response(
          new ReadableStream({
            async start(controller) {
              if (!reader) return

              let buffer = ""
              const textId = `text-${Date.now()}`
              let hasStarted = false

              try {
                while (true) {
                  const { done, value } = await reader.read()
                  if (done) break

                  buffer += decoder.decode(value, { stream: true })
                  const lines = buffer.split("\n")
                  buffer = lines.pop() || ""

                  for (const line of lines) {
                    if (line.startsWith("data: ")) {
                      const data = line.slice(6)

                      if (data === "[DONE]") {
                        // 发送 text-end 事件
                        if (hasStarted) {
                          const endEvent = `data: ${JSON.stringify({
                            type: "text-end",
                            id: textId
                          })}\n\n`
                          controller.enqueue(encoder.encode(endEvent))
                        }
                        controller.close()
                        return
                      }

                      try {
                        const json = JSON.parse(data)
                        if (json.content) {
                          // 首次发送 text-start 事件
                          if (!hasStarted) {
                            const startEvent = `data: ${JSON.stringify({
                              type: "text-start",
                              id: textId
                            })}\n\n`
                            controller.enqueue(encoder.encode(startEvent))
                            hasStarted = true
                          }

                          // 发送 text-delta 事件
                          const deltaEvent = `data: ${JSON.stringify({
                            type: "text-delta",
                            id: textId,
                            delta: json.content
                          })}\n\n`
                          controller.enqueue(encoder.encode(deltaEvent))
                        }
                      } catch (e) {
                        console.error("Failed to parse SSE data:", e)
                      }
                    }
                  }
                }

                // 确保发送 text-end
                if (hasStarted) {
                  const endEvent = `data: ${JSON.stringify({
                    type: "text-end",
                    id: textId
                  })}\n\n`
                  controller.enqueue(encoder.encode(endEvent))
                }
                controller.close()
              } catch (error) {
                controller.error(error)
              }
            },
          })
        )
      },
    }),
    onError: (error) => {
      toast({
        variant: "destructive",
        title: "错误",
        description: error.message || "发送消息失败",
      })
    },
    onFinish: (message) => {
      console.log("消息完成:", message)
    },
  })

  // 显示错误提示
  React.useEffect(() => {
    if (error) {
      toast({
        variant: "destructive",
        title: "错误",
        description: error.message || "发生未知错误",
      })
    }
  }, [error, toast])

  const handleClear = () => {
    if (confirm("确定要清空所有消息吗？")) {
      // 刷新页面清空消息（useChat 默认行为）
      window.location.reload()
      toast({
        title: "已清空",
        description: "所有消息已清空",
      })
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || status !== "ready") {
      return
    }

    // 发送消息（useChat 会自动处理流式响应）
    sendMessage({
      text: input,
    })

    setInput("")
  }

  const isLoading = status === "submitted" || status === "streaming"

  return (
    <div className="h-screen w-full flex flex-col bg-background">
      {/* 头部 */}
      <header className="border-b bg-card px-4 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center text-primary-foreground font-bold">
            J
          </div>
          <div>
            <h1 className="text-lg font-semibold">Jarvis AI</h1>
            <p className="text-xs text-muted-foreground">
              智能助手 {status !== "ready" && `(${status === "streaming" ? "输入中..." : "处理中..."})`}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          {isLoading && (
            <Button
              variant="outline"
              size="sm"
              onClick={stop}
              className="gap-2"
            >
              停止
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={handleClear}
            className="gap-2"
            disabled={messages.length === 0}
          >
            <Trash2 className="h-4 w-4" />
            清空对话
          </Button>
        </div>
      </header>

      {/* 消息区域 */}
      <Card className="flex-1 border-0 rounded-none flex flex-col overflow-hidden">
        <ScrollArea className="flex-1 p-4">
          <div className="space-y-4 max-w-4xl mx-auto">
            {messages.length === 0 && (
              <div className="text-center text-muted-foreground py-12">
                <p className="text-lg font-medium mb-2">欢迎使用 Jarvis AI</p>
                <p className="text-sm">输入消息开始对话...</p>
              </div>
            )}

            {messages.map((message) => {
              const isUser = message.role === "user"

              // 提取文本内容
              const content = message.parts
                .filter((part) => part.type === "text")
                .map((part) => (part as any).text)
                .join("")

              return (
                <div
                  key={message.id}
                  className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-primary-foreground text-sm font-bold flex-shrink-0">
                      AI
                    </div>
                  )}
                  <div
                    className={`rounded-lg px-4 py-3 max-w-[80%] ${
                      isUser
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted"
                    }`}
                  >
                    {isUser ? (
                      <p className="whitespace-pre-wrap break-words">{content}</p>
                    ) : (
                      <div className="prose prose-sm dark:prose-invert max-w-none">
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          rehypePlugins={[rehypeHighlight]}
                        >
                          {content}
                        </ReactMarkdown>
                      </div>
                    )}
                  </div>
                  {isUser && (
                    <div className="w-8 h-8 rounded-full bg-accent flex items-center justify-center text-accent-foreground text-sm font-bold flex-shrink-0">
                      U
                    </div>
                  )}
                </div>
              )
            })}

            {/* 加载指示器 */}
            {isLoading && status === "streaming" && (
              <div className="flex gap-3 justify-start">
                <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-primary-foreground text-sm font-bold flex-shrink-0">
                  AI
                </div>
                <div className="bg-muted rounded-lg px-4 py-3">
                  <div className="flex gap-1">
                    <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "0ms" }}></span>
                    <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "150ms" }}></span>
                    <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "300ms" }}></span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </ScrollArea>

        {/* 输入区域 */}
        <div className="border-t p-4 bg-card">
          <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
            <div className="flex gap-2">
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={isLoading ? "等待 AI 回复..." : "输入消息..."}
                disabled={isLoading}
                className="flex-1"
                autoFocus
              />
              <Button
                type="submit"
                disabled={!input.trim() || isLoading}
                size="icon"
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>
          </form>
        </div>
      </Card>
    </div>
  )
}
