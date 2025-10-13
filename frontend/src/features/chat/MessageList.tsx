import React, { useEffect, useRef } from "react"
import { ScrollArea } from "@/components/ui/ScrollArea"
import { MessageItem } from "./MessageItem"
import { useChatStore } from "@/stores/chatStore"
import { Loader2 } from "lucide-react"

export const MessageList: React.FC = () => {
  const { messages, streamingMessage, isLoading } = useChatStore()
  const scrollRef = useRef<HTMLDivElement>(null)

  // 自动滚动到底部
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, streamingMessage])

  return (
    <ScrollArea className="flex-1 px-4">
      <div ref={scrollRef} className="py-4">
        {messages.length === 0 && !streamingMessage && (
          <div className="flex items-center justify-center h-full text-center text-muted-foreground">
            <div className="space-y-2">
              <h2 className="text-2xl font-semibold">👋 你好！</h2>
              <p className="text-sm">我是 Jarvis AI 助手，有什么可以帮到你？</p>
            </div>
          </div>
        )}

        {/* 历史消息 */}
        {messages.map((message, index) => (
          <MessageItem key={`${message.timestamp}-${index}`} message={message} />
        ))}

        {/* 流式消息（正在生成） */}
        {streamingMessage && (
          <MessageItem
            message={{
              role: "assistant",
              content: streamingMessage,
              timestamp: Date.now(),
            }}
          />
        )}

        {/* 加载指示器 */}
        {isLoading && !streamingMessage && (
          <div className="flex justify-start mb-4">
            <div className="bg-muted rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          </div>
        )}
      </div>
    </ScrollArea>
  )
}
