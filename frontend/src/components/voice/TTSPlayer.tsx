import React, { useState, useRef, useCallback, useEffect } from "react"
import { Button } from "@/components/ui/Button"
import { Volume2, Square, Loader2 } from "lucide-react"
import { cn } from "@/lib/utils"
import { voiceApi } from "@/lib/api"
import type { PlaybackState } from "@/types"
import { useToast } from "@/hooks/useToast"

interface TTSPlayerProps {
  text: string
  voice?: string
  className?: string
  autoPlay?: boolean
}

// 音频缓存（简单的内存缓存）
const audioCache = new Map<string, string>()

export const TTSPlayer: React.FC<TTSPlayerProps> = ({
  text,
  voice = "zh-CN-XiaoxiaoNeural",
  className,
  autoPlay = false,
}) => {
  const [state, setState] = useState<PlaybackState>("idle")
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const audioUrlRef = useRef<string | null>(null)
  const { toast } = useToast()

  /**
   * 生成缓存 key
   */
  const getCacheKey = useCallback(() => {
    return `${text}-${voice}`
  }, [text, voice])

  /**
   * 生成语音
   */
  const generateSpeech = useCallback(async () => {
    try {
      setState("loading")

      // 检查缓存
      const cacheKey = getCacheKey()
      let audioUrl = audioCache.get(cacheKey)

      if (!audioUrl) {
        // 调用 API 生成语音
        const audioBlob = await voiceApi.synthesize({
          text,
          voice,
        })

        // 创建 Blob URL
        audioUrl = URL.createObjectURL(audioBlob)

        // 缓存 URL（最多缓存 50 条）
        if (audioCache.size >= 50) {
          const firstKey = audioCache.keys().next().value
          const firstUrl = audioCache.get(firstKey)
          if (firstUrl) {
            URL.revokeObjectURL(firstUrl)
          }
          audioCache.delete(firstKey)
        }
        audioCache.set(cacheKey, audioUrl)
      }

      audioUrlRef.current = audioUrl
      return audioUrl
    } catch (err) {
      console.error("语音生成失败:", err)
      const errorMessage =
        err instanceof Error ? err.message : "语音生成失败"

      setState("error")
      toast({
        variant: "destructive",
        title: "生成失败",
        description: errorMessage,
      })

      // 3秒后重置状态
      setTimeout(() => {
        setState("idle")
      }, 3000)

      throw err
    }
  }, [text, voice, getCacheKey, toast])

  /**
   * 播放音频
   */
  const play = useCallback(async () => {
    try {
      let audioUrl = audioUrlRef.current

      // 如果没有音频 URL，先生成
      if (!audioUrl) {
        audioUrl = await generateSpeech()
      }

      // 创建或重用 Audio 对象
      if (!audioRef.current) {
        const audio = new Audio(audioUrl)

        audio.onplay = () => {
          setState("playing")
        }

        audio.onpause = () => {
          setState("idle")
        }

        audio.onended = () => {
          setState("idle")
        }

        audio.onerror = (e) => {
          console.error("音频播放错误:", e)
          setState("error")
          toast({
            variant: "destructive",
            title: "播放失败",
            description: "音频播放出错",
          })

          setTimeout(() => {
            setState("idle")
          }, 3000)
        }

        audioRef.current = audio
      }

      // 播放音频
      await audioRef.current.play()
    } catch (err) {
      console.error("播放失败:", err)
      setState("error")

      setTimeout(() => {
        setState("idle")
      }, 3000)
    }
  }, [generateSpeech, toast])

  /**
   * 停止播放
   */
  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      setState("idle")
    }
  }, [])

  /**
   * 切换播放/停止
   */
  const togglePlay = useCallback(() => {
    if (state === "playing") {
      stop()
    } else if (state === "idle" || state === "error") {
      play()
    }
  }, [state, play, stop])

  /**
   * 自动播放
   */
  useEffect(() => {
    if (autoPlay && state === "idle") {
      play()
    }
  }, [autoPlay]) // 仅在组件挂载时检查

  /**
   * 清理资源
   */
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current = null
      }
    }
  }, [])

  /**
   * 渲染按钮内容
   */
  const renderButtonContent = () => {
    switch (state) {
      case "loading":
        return <Loader2 className="h-3 w-3 animate-spin" />
      case "playing":
        return <Square className="h-3 w-3 fill-current" />
      case "error":
        return <Volume2 className="h-3 w-3 opacity-50" />
      default:
        return <Volume2 className="h-3 w-3" />
    }
  }

  return (
    <Button
      onClick={togglePlay}
      disabled={state === "loading"}
      variant="ghost"
      size="sm"
      className={cn(
        "h-7 w-7 p-0 rounded-full hover:bg-accent transition-all",
        state === "playing" && "bg-accent",
        className
      )}
      title={state === "playing" ? "停止播放" : "播放语音"}
    >
      {renderButtonContent()}
    </Button>
  )
}
