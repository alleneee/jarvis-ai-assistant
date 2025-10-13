import React, { useState, KeyboardEvent } from "react"
import { Input } from "@/components/ui/Input"
import { Button } from "@/components/ui/Button"
import { Send, Loader2 } from "lucide-react"
import { useChatStore } from "@/stores/chatStore"
import { VoiceRecorder } from "@/components/voice"

export const ChatInput: React.FC = () => {
  const [input, setInput] = useState("")
  const { isLoading, sendMessageStream } = useChatStore()

  const handleSubmit = async () => {
    if (!input.trim() || isLoading) return

    const message = input.trim()
    setInput("")

    try {
      await sendMessageStream(message)
    } catch (error) {
      console.error("发送消息失败:", error)
    }
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  /**
   * 处理语音识别结果
   */
  const handleVoiceTranscribed = async (text: string) => {
    if (text.trim() && !isLoading) {
      setInput(text)
      // 自动发送识别的文本
      try {
        await sendMessageStream(text.trim())
      } catch (error) {
        console.error("发送消息失败:", error)
      }
    }
  }

  return (
    <div className="border-t bg-background p-4">
      <div className="max-w-4xl mx-auto flex gap-2">
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入消息... (Enter 发送)"
          disabled={isLoading}
          className="flex-1"
        />
        <VoiceRecorder
          onTranscribed={handleVoiceTranscribed}
          language="zh"
        />
        <Button
          onClick={handleSubmit}
          disabled={!input.trim() || isLoading}
          size="icon"
        >
          {isLoading ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Send className="h-4 w-4" />
          )}
        </Button>
      </div>
    </div>
  )
}
