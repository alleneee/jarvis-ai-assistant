# Jarvis AI Assistant 前端技术架构文档

## 📋 目录

- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [核心功能](#核心功能)
- [架构设计](#架构设计)
- [组件说明](#组件说明)
- [状态管理](#状态管理)
- [API 集成](#api-集成)
- [样式系统](#样式系统)
- [开发指南](#开发指南)

---

## 技术栈

### 核心框架
- **React 18.3.1** - UI 框架，使用 Hooks 编程模式
- **TypeScript 5.4.0** - 类型安全的 JavaScript 超集
- **Vite 5.1.0** - 现代化构建工具，快速热重载

### UI 组件库
- **shadcn/ui** - 基于 Radix UI 的可复用组件库
- **Tailwind CSS 3.4.1** - 实用优先的 CSS 框架
- **Radix UI** - 无样式、可访问的 UI 原语
- **Lucide React** - 美观的开源图标库

### 状态管理
- **Zustand 4.5.0** - 轻量级状态管理解决方案
- **TanStack Query 5.20.0** - 服务端状态管理和数据同步

### HTTP 和流式处理
- **Axios 1.6.7** - Promise 基础的 HTTP 客户端
- **EventSource (原生)** - SSE 流式响应处理

### Markdown 渲染
- **react-markdown 9.0.1** - React Markdown 渲染组件
- **remark-gfm 4.0.0** - GitHub Flavored Markdown 支持
- **rehype-highlight 7.0.0** - 代码语法高亮

### 表单和验证
- **React Hook Form 7.50.0** - 高性能表单库
- **Zod 3.22.4** - TypeScript 优先的模式验证

---

## 项目结构

```
frontend/
├── src/
│   ├── components/          # 可复用 UI 组件
│   │   └── ui/             # shadcn/ui 基础组件
│   │       ├── Button.tsx
│   │       ├── Card.tsx
│   │       ├── Input.tsx
│   │       ├── ScrollArea.tsx
│   │       ├── Toast.tsx
│   │       ├── Toaster.tsx
│   │       └── index.ts
│   ├── features/           # 功能模块
│   │   └── chat/          # 聊天功能
│   │       ├── ChatContainer.tsx   # 聊天容器
│   │       ├── MessageList.tsx     # 消息列表
│   │       ├── MessageItem.tsx     # 消息项
│   │       ├── ChatInput.tsx       # 输入框
│   │       └── index.ts
│   ├── hooks/              # 自定义 Hooks
│   │   └── useToast.ts    # Toast 通知 Hook
│   ├── lib/                # 工具库
│   │   ├── api.ts         # Axios HTTP 客户端
│   │   ├── streaming.ts   # SSE 流式处理
│   │   └── utils.ts       # 通用工具函数
│   ├── stores/             # Zustand 状态管理
│   │   └── chatStore.ts   # 聊天状态
│   ├── types/              # TypeScript 类型定义
│   │   ├── index.ts       # API 类型
│   │   └── vite-env.d.ts  # Vite 环境变量类型
│   ├── App.tsx            # 主应用组件
│   ├── main.tsx           # React 入口
│   └── index.css          # 全局样式
├── public/                # 静态资源
├── .env                   # 环境变量
├── index.html            # HTML 模板
├── package.json          # 依赖配置
├── tsconfig.json         # TypeScript 配置
├── vite.config.ts        # Vite 配置
└── tailwind.config.js    # Tailwind 配置
```

---

## 核心功能

### 1. 实时流式聊天

**功能描述**:
- 支持 SSE (Server-Sent Events) 流式响应
- 打字机效果的逐字显示
- 自动滚动到最新消息

**实现位置**:
- `src/stores/chatStore.ts` - `sendMessageStream` 方法
- `src/lib/streaming.ts` - `StreamHandler` 类
- `src/features/chat/MessageItem.tsx` - 流式消息渲染

### 2. Markdown 富文本渲染

**功能描述**:
- 支持 GitHub Flavored Markdown
- 代码块语法高亮
- 链接在新标签页打开
- 用户消息纯文本，AI 消息支持 Markdown

**实现位置**:
- `src/features/chat/MessageItem.tsx` - `ReactMarkdown` 组件
- `src/index.css` - Markdown 样式定义

### 3. 响应式布局

**功能描述**:
- 移动端和桌面端自适应
- 触控优化
- 合理的断点设计

**实现位置**:
- `src/features/chat/ChatContainer.tsx` - 响应式容器
- Tailwind CSS 响应式类名

### 4. 错误处理和通知

**功能描述**:
- Toast 通知系统
- API 错误自动捕获和显示
- 网络错误友好提示

**实现位置**:
- `src/hooks/useToast.ts` - Toast Hook
- `src/components/ui/Toast.tsx` - Toast 组件
- `src/lib/api.ts` - Axios 拦截器

---

## 架构设计

### 组件层次

```
App
└── QueryClientProvider
    └── ChatContainer
        ├── Header (Logo + 清空按钮)
        ├── MessageList
        │   └── MessageItem (多个)
        │       ├── Avatar
        │       ├── ReactMarkdown (AI 消息)
        │       └── Text (用户消息)
        ├── ChatInput
        └── Toaster
```

### 数据流

```
用户输入
    ↓
ChatInput (onChange)
    ↓
chatStore.sendMessageStream()
    ↓
StreamHandler (SSE 连接)
    ↓
chatStore.addStreamChunk() (逐字添加)
    ↓
MessageList 自动更新
    ↓
MessageItem 渲染 Markdown
```

---

## 组件说明

### UI 基础组件

#### Button
**位置**: `src/components/ui/Button.tsx`

**功能**: 可复用的按钮组件，支持多种变体

**变体**:
- `default` - 默认主题色按钮
- `secondary` - 次要按钮
- `outline` - 边框按钮
- `ghost` - 幽灵按钮（无背景）
- `link` - 链接样式按钮

**尺寸**: `default`, `sm`, `lg`, `icon`

**示例**:
```tsx
<Button variant="default" size="lg">
  发送消息
</Button>
```

#### Card
**位置**: `src/components/ui/Card.tsx`

**功能**: 卡片容器组件

**子组件**:
- `CardHeader` - 卡片头部
- `CardContent` - 卡片内容
- `CardFooter` - 卡片底部

**示例**:
```tsx
<Card>
  <CardHeader>标题</CardHeader>
  <CardContent>内容</CardContent>
</Card>
```

#### Input
**位置**: `src/components/ui/Input.tsx`

**功能**: 表单输入框组件

**特性**:
- 完整的 HTML input 属性支持
- 类型安全的 TypeScript 类型
- Tailwind CSS 样式定制

#### ScrollArea
**位置**: `src/components/ui/ScrollArea.tsx`

**功能**: 自定义滚动区域

**特性**:
- 美化的滚动条样式
- 平滑滚动动画
- 跨浏览器兼容

#### Toast
**位置**: `src/components/ui/Toast.tsx`

**功能**: 通知组件

**类型**:
- `success` - 成功通知（绿色）
- `error` - 错误通知（红色）
- `info` - 信息通知（蓝色）

**使用**:
```tsx
const { toast } = useToast()

toast({
  title: '消息已发送',
  type: 'success'
})
```

### 聊天功能组件

#### ChatContainer
**位置**: `src/features/chat/ChatContainer.tsx`

**功能**: 聊天界面主容器

**结构**:
```tsx
<Card> (全屏容器)
  <CardHeader> (头部栏)
    <Logo>
    <ClearButton>
  </CardHeader>
  <CardContent> (消息区)
    <MessageList>
  </CardContent>
  <CardFooter> (输入区)
    <ChatInput>
  </CardFooter>
</Card>
```

#### MessageList
**位置**: `src/features/chat/MessageList.tsx`

**功能**: 消息列表容器

**特性**:
- 自动滚动到底部
- 加载指示器
- 空状态欢迎界面

#### MessageItem
**位置**: `src/features/chat/MessageItem.tsx`

**功能**: 单条消息渲染

**布局**:
- 用户消息：右侧，蓝色背景，纯文本
- AI 消息：左侧，灰色背景，Markdown 渲染

**Markdown 配置**:
```tsx
<ReactMarkdown
  remarkPlugins={[remarkGfm]}
  rehypePlugins={[rehypeHighlight]}
  components={{
    a: ({ href, children }) => (
      <a href={href} target="_blank" rel="noopener noreferrer">
        {children}
      </a>
    )
  }}
>
  {content}
</ReactMarkdown>
```

#### ChatInput
**位置**: `src/features/chat/ChatInput.tsx`

**功能**: 消息输入框

**特性**:
- Enter 键发送消息
- Shift+Enter 换行（未实现）
- 加载状态禁用输入
- 发送按钮动画

---

## 状态管理

### chatStore
**位置**: `src/stores/chatStore.ts`

**技术**: Zustand

**状态结构**:
```typescript
interface ChatState {
  messages: Message[]              // 消息列表
  isLoading: boolean              // 加载状态
  error: string | null            // 错误信息
  sessionId: string               // 会话 ID
  streamingMessage: string        // 流式消息缓冲

  // Actions
  addMessage: (message: Message) => void
  addStreamChunk: (chunk: string) => void
  finalizeStreamMessage: (role: 'user' | 'assistant') => void
  sendMessageStream: (content: string) => Promise<void>
  clearMessages: () => void
  setError: (error: string | null) => void
}
```

**核心方法**:

1. **sendMessageStream** - 发送流式消息
   ```typescript
   async sendMessageStream(content: string) {
     // 1. 添加用户消息
     // 2. 创建 StreamHandler
     // 3. 连接 SSE 流
     // 4. 处理流式响应
     // 5. 完成消息
   }
   ```

2. **addStreamChunk** - 添加流式片段
   ```typescript
   addStreamChunk(chunk: string) {
     set((state) => ({
       streamingMessage: state.streamingMessage + chunk
     }))
   }
   ```

---

## API 集成

### HTTP 客户端
**位置**: `src/lib/api.ts`

**配置**:
```typescript
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})
```

**拦截器**:
- 请求拦截器：添加通用请求头
- 响应拦截器：统一错误处理

### 流式处理
**位置**: `src/lib/streaming.ts`

**StreamHandler 类**:
```typescript
class StreamHandler {
  constructor(url: string, data: ChatRequest)

  async connect(
    onMessage: (content: string) => void,
    onError: (error: string) => void,
    onComplete: () => void
  ): Promise<void>

  close(): void
}
```

**使用示例**:
```typescript
const handler = new StreamHandler('/api/v1/chat/stream', {
  message: 'Hello',
  session_id: 'session-123',
  stream: true
})

await handler.connect(
  (content) => console.log(content),  // 每个 token
  (error) => console.error(error),    // 错误
  () => console.log('完成')            // 完成
)
```

---

## 样式系统

### Tailwind CSS 配置
**位置**: `tailwind.config.js`

**主题扩展**:
- CSS 变量支持
- 亮色/暗色主题
- 自定义颜色系统
- 动画效果

### 全局样式
**位置**: `src/index.css`

**包含内容**:
1. Tailwind 指令
2. CSS 变量定义
3. Markdown 样式优化
4. 代码高亮样式
5. 自定义滚动条
6. 动画 keyframes

**CSS 变量（亮色主题示例）**:
```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --primary: 221.2 83.2% 53.3%;
  --secondary: 210 40% 96.1%;
  /* ... */
}
```

---

## 开发指南

### 环境设置

1. **安装依赖**:
   ```bash
   cd frontend
   npm install
   ```

2. **配置环境变量**:
   ```bash
   cp .env.example .env
   # 编辑 .env 文件
   ```

3. **启动开发服务器**:
   ```bash
   npm run dev
   ```

### 添加新组件

1. **UI 组件** (在 `src/components/ui/`):
   ```tsx
   // NewComponent.tsx
   import { cn } from '@/lib/utils'

   interface NewComponentProps {
     // props
   }

   export function NewComponent({ ...props }: NewComponentProps) {
     return <div className={cn('base-classes', props.className)} />
   }
   ```

2. **功能组件** (在 `src/features/`):
   ```tsx
   // NewFeature.tsx
   import { useChatStore } from '@/stores/chatStore'

   export function NewFeature() {
     const { messages } = useChatStore()
     return <div>{/* feature UI */}</div>
   }
   ```

### 添加新的 API 端点

1. 在 `src/lib/api.ts` 添加类型:
   ```typescript
   export interface NewRequest {
     // request fields
   }

   export interface NewResponse {
     // response fields
   }
   ```

2. 在 store 或组件中调用:
   ```typescript
   const response = await apiClient.post<NewResponse>('/endpoint', data)
   ```

### 代码规范

- **TypeScript**: 严格模式，所有 any 都需要明确原因
- **命名**: PascalCase (组件), camelCase (函数/变量)
- **文件**: 组件用 `.tsx`, 工具用 `.ts`
- **导出**: 优先使用命名导出而非默认导出
- **注释**: 复杂逻辑必须添加注释

### 构建和部署

1. **构建生产版本**:
   ```bash
   npm run build
   ```

2. **预览构建**:
   ```bash
   npm run preview
   ```

3. **代码检查**:
   ```bash
   npm run lint
   ```

---

## 性能优化

### 已实现的优化

1. **Vite 快速构建**:
   - 使用 SWC 编译 React
   - 代码分割和懒加载
   - 构建时间 ~2 秒

2. **Zustand 轻量级状态**:
   - 无 Provider 包裹
   - 选择性订阅
   - 最小重渲染

3. **React 优化**:
   - 合理使用 `useMemo` 和 `useCallback`
   - 避免不必要的组件重渲染
   - 懒加载路由（如有）

### 可优化空间

1. **虚拟滚动**: 消息列表超过 1000 条时考虑虚拟滚动
2. **图片懒加载**: 如果添加图片功能
3. **Service Worker**: PWA 支持和离线功能
4. **代码分割**: 按路由分割（如有多页面）

---

## 测试策略

### 推荐测试框架

1. **单元测试**: Jest + React Testing Library
2. **E2E 测试**: Playwright
3. **类型检查**: TypeScript + tsc

### 测试覆盖目标

- **UI 组件**: 100% 覆盖
- **Hooks**: 100% 覆盖
- **Stores**: 100% 覆盖
- **工具函数**: 100% 覆盖
- **E2E 流程**: 核心路径 100%

---

## 故障排查

### 常见问题

**1. 无法连接后端**:
- 检查后端是否运行在 8000 端口
- 检查 `.env` 中的 `VITE_API_URL`
- 查看浏览器控制台网络请求

**2. 流式响应不显示**:
- 检查后端是否正确返回 SSE 格式
- 查看浏览器控制台 EventSource 错误
- 确认 `Content-Type: text/event-stream`

**3. Markdown 不渲染**:
- 检查 `react-markdown` 和插件是否安装
- 查看浏览器控制台错误
- 确认 Markdown 格式正确

**4. 样式不生效**:
- 运行 `npm run dev` 重新构建
- 检查 Tailwind 配置
- 清除浏览器缓存

---

## 附录

### 依赖版本矩阵

| 包名 | 版本 | 用途 |
|------|------|------|
| react | 18.3.1 | UI 框架 |
| typescript | 5.4.0 | 类型系统 |
| vite | 5.1.0 | 构建工具 |
| tailwindcss | 3.4.1 | CSS 框架 |
| zustand | 4.5.0 | 状态管理 |
| axios | 1.6.7 | HTTP 客户端 |
| react-markdown | 9.0.1 | Markdown 渲染 |

### 参考资源

- [React 官方文档](https://react.dev/)
- [TypeScript 文档](https://www.typescriptlang.org/)
- [Vite 文档](https://vitejs.dev/)
- [shadcn/ui 文档](https://ui.shadcn.com/)
- [Tailwind CSS 文档](https://tailwindcss.com/)
- [Zustand 文档](https://docs.pmnd.rs/zustand)

---

**文档版本**: 1.0.0
**最后更新**: 2025-01-13
**维护者**: frontend-architect agent
