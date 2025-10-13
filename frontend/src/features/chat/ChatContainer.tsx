import React from "react"
import { Card } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import { MessageList } from "./MessageList"
import { ChatInput } from "./ChatInput"
import { useChatStore } from "@/stores/chatStore"
import { useToast } from "@/hooks/useToast"
import { Trash2 } from "lucide-react"

export const ChatContainer: React.FC = () => {
  const { error, clearError, clearMessages } = useChatStore()
  const { toast } = useToast()

  // 显示错误提示
  React.useEffect(() => {
    if (error) {
      toast({
        variant: "destructive",
        title: "错误",
        description: error,
      })
      clearError()
    }
  }, [error, toast, clearError])

  const handleClear = () => {
    if (confirm("确定要清空所有消息吗？")) {
      clearMessages()
      toast({
        title: "已清空",
        description: "所有消息已清空",
      })
    }
  }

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
            <p className="text-xs text-muted-foreground">智能助手</p>
          </div>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleClear}
          className="gap-2"
        >
          <Trash2 className="h-4 w-4" />
          清空对话
        </Button>
      </header>

      {/* 消息区域 */}
      <Card className="flex-1 border-0 rounded-none flex flex-col overflow-hidden">
        <MessageList />
        <ChatInput />
      </Card>
    </div>
  )
}
