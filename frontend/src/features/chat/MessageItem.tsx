import React from "react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import rehypeHighlight from "rehype-highlight"
import { cn } from "@/lib/utils"
import type { Message } from "@/types"
import { TTSPlayer } from "@/components/voice"
import "highlight.js/styles/github-dark.css"

interface MessageItemProps {
  message: Message
}

export const MessageItem: React.FC<MessageItemProps> = ({ message }) => {
  const isUser = message.role === "user"

  return (
    <div
      className={cn(
        "flex w-full mb-4 animate-in fade-in-50 duration-200",
        isUser ? "justify-end" : "justify-start"
      )}
    >
      <div
        className={cn(
          "max-w-[80%] rounded-2xl px-4 py-3 shadow-sm",
          isUser
            ? "bg-primary text-primary-foreground rounded-br-sm"
            : "bg-muted rounded-bl-sm"
        )}
      >
        {isUser ? (
          // 用户消息：纯文本
          <p className="text-sm whitespace-pre-wrap break-words">
            {message.content}
          </p>
        ) : (
          // AI 消息：支持 Markdown + TTS
          <>
            <div className="prose prose-sm dark:prose-invert max-w-none">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeHighlight]}
                components={{
                  // 自定义代码块样式
                  code: ({ className, children, ...props }) => {
                    const isInline = !className?.includes("language-")
                    return isInline ? (
                      <code
                        className="px-1.5 py-0.5 rounded bg-muted text-foreground font-mono text-xs"
                        {...props}
                      >
                        {children}
                      </code>
                    ) : (
                      <code
                        className={cn("block p-3 rounded-lg overflow-x-auto", className)}
                        {...props}
                      >
                        {children}
                      </code>
                    )
                  },
                  // 链接在新标签页打开
                  a: ({ children, ...props }) => (
                    <a
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-primary hover:underline"
                      {...props}
                    >
                      {children}
                    </a>
                  ),
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
            {/* TTS 播放按钮 */}
            <div className="mt-2 flex justify-end">
              <TTSPlayer text={message.content} />
            </div>
          </>
        )}
      </div>
    </div>
  )
}
