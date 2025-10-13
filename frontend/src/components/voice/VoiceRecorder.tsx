import React, { useState, useRef, useCallback } from "react"
import { Button } from "@/components/ui/Button"
import { Mic, Square, Loader2, X } from "lucide-react"
import { cn } from "@/lib/utils"
import { voiceApi } from "@/lib/api"
import type { RecordingState } from "@/types"
import { useToast } from "@/hooks/useToast"

interface VoiceRecorderProps {
  onTranscribed: (text: string) => void
  className?: string
  language?: string
}

export const VoiceRecorder: React.FC<VoiceRecorderProps> = ({
  onTranscribed,
  className,
  language = "zh",
}) => {
  const [state, setState] = useState<RecordingState>("idle")
  const [error, setError] = useState<string | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const { toast } = useToast()

  /**
   * 开始录音
   */
  const startRecording = useCallback(async () => {
    try {
      // 请求麦克风权限
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })

      // 创建 MediaRecorder
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: "audio/webm;codecs=opus",
      })

      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        // 停止所有音频轨道
        stream.getTracks().forEach((track) => track.stop())

        // 如果有录音数据，进行转录
        if (audioChunksRef.current.length > 0) {
          await handleTranscribe()
        }
      }

      mediaRecorder.start()
      mediaRecorderRef.current = mediaRecorder
      setState("recording")
      setError(null)
    } catch (err) {
      console.error("录音启动失败:", err)
      const errorMessage =
        err instanceof Error ? err.message : "无法访问麦克风"

      setError(errorMessage)
      setState("error")
      toast({
        variant: "destructive",
        title: "录音失败",
        description: errorMessage,
      })
    }
  }, [toast])

  /**
   * 停止录音
   */
  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && state === "recording") {
      mediaRecorderRef.current.stop()
      setState("processing")
    }
  }, [state])

  /**
   * 取消录音
   */
  const cancelRecording = useCallback(() => {
    if (mediaRecorderRef.current) {
      const stream = mediaRecorderRef.current.stream
      stream.getTracks().forEach((track) => track.stop())

      mediaRecorderRef.current = null
      audioChunksRef.current = []
      setState("idle")
      setError(null)
    }
  }, [])

  /**
   * 处理语音转文本
   */
  const handleTranscribe = useCallback(async () => {
    try {
      setState("processing")

      // 创建音频 Blob
      const audioBlob = new Blob(audioChunksRef.current, {
        type: "audio/webm;codecs=opus",
      })

      // 调用 API 进行转录
      const result = await voiceApi.transcribe({
        audio: audioBlob,
        language,
      })

      if (result.text) {
        onTranscribed(result.text)
        toast({
          title: "识别成功",
          description: `识别结果: ${result.text.substring(0, 50)}${
            result.text.length > 50 ? "..." : ""
          }`,
        })
      } else {
        throw new Error("未识别到语音内容")
      }

      setState("idle")
    } catch (err) {
      console.error("语音识别失败:", err)
      const errorMessage =
        err instanceof Error ? err.message : "语音识别失败"

      setError(errorMessage)
      setState("error")
      toast({
        variant: "destructive",
        title: "识别失败",
        description: errorMessage,
      })

      // 3秒后重置状态
      setTimeout(() => {
        setState("idle")
        setError(null)
      }, 3000)
    } finally {
      audioChunksRef.current = []
    }
  }, [language, onTranscribed, toast])

  /**
   * 渲染按钮内容
   */
  const renderButtonContent = () => {
    switch (state) {
      case "recording":
        return (
          <>
            <Square className="h-4 w-4 fill-current" />
            <span className="ml-2">停止录音</span>
          </>
        )
      case "processing":
        return (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            <span className="ml-2">识别中...</span>
          </>
        )
      case "error":
        return (
          <>
            <X className="h-4 w-4" />
            <span className="ml-2">录音失败</span>
          </>
        )
      default:
        return (
          <>
            <Mic className="h-4 w-4" />
            <span className="ml-2 hidden sm:inline">语音输入</span>
          </>
        )
    }
  }

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <Button
        onClick={state === "recording" ? stopRecording : startRecording}
        disabled={state === "processing"}
        variant={state === "recording" ? "destructive" : "outline"}
        size="sm"
        className={cn(
          "transition-all",
          state === "recording" && "animate-pulse"
        )}
      >
        {renderButtonContent()}
      </Button>

      {/* 取消按钮 - 仅在录音时显示 */}
      {state === "recording" && (
        <Button
          onClick={cancelRecording}
          variant="ghost"
          size="sm"
          className="animate-in fade-in-50 duration-200"
        >
          <X className="h-4 w-4" />
          <span className="ml-1 hidden sm:inline">取消</span>
        </Button>
      )}

      {/* 错误提示 */}
      {error && state === "error" && (
        <span className="text-xs text-destructive animate-in fade-in-50">
          {error}
        </span>
      )}
    </div>
  )
}
