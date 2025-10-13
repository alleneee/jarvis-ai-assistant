import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { ChatContainerWithAI } from "@/features/chat/ChatContainerWithAI"
import { Toaster } from "@/components/ui/Toaster"

// 创建 React Query 客户端
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-background">
        <ChatContainerWithAI />
        <Toaster />
      </div>
    </QueryClientProvider>
  )
}

export default App
