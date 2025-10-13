# Jarvis AI Assistant - 前端应用

基于 React + TypeScript + Vite + shadcn/ui 的现代化 AI 聊天应用。

## 技术栈

- **框架**: React 18 + TypeScript
- **构建工具**: Vite 5
- **UI 组件**: shadcn/ui (基于 Radix UI)
- **样式**: Tailwind CSS
- **状态管理**: Zustand
- **HTTP 客户端**: Axios
- **数据获取**: TanStack Query (React Query)
- **Markdown 渲染**: react-markdown + remark-gfm
- **代码高亮**: rehype-highlight

## 功能特性

✅ 实时流式响应（SSE）
✅ Markdown 渲染和代码高亮
✅ 优雅的打字机效果
✅ 响应式设计（移动端适配）
✅ 错误处理和 Toast 通知
✅ 会话管理
✅ 消息历史记录
✅ 清空对话功能

## 快速开始

### 1. 安装依赖

```bash
npm install
```

### 2. 配置环境变量

复制 `.env.example` 到 `.env`:

```bash
cp .env.example .env
```

默认配置：
```env
VITE_API_BASE_URL=http://localhost:8000
```

### 3. 启动开发服务器

```bash
npm run dev
```

应用将在 http://localhost:5173 启动。

### 4. 构建生产版本

```bash
npm run build
```

构建产物在 `dist/` 目录。

### 5. 预览生产构建

```bash
npm run preview
```

## 项目结构

```
src/
├── components/          # UI 组件
│   └── ui/             # shadcn/ui 基础组件
│       ├── Button.tsx
│       ├── Input.tsx
│       ├── Card.tsx
│       ├── ScrollArea.tsx
│       ├── Toast.tsx
│       └── Toaster.tsx
├── features/           # 功能模块
│   └── chat/          # 聊天功能
│       ├── ChatContainer.tsx
│       ├── MessageList.tsx
│       ├── MessageItem.tsx
│       └── ChatInput.tsx
├── hooks/             # 自定义 Hooks
│   └── useToast.ts
├── lib/               # 工具库
│   ├── api.ts        # API 客户端
│   ├── streaming.ts  # SSE 流式处理
│   └── utils.ts      # 工具函数
├── stores/            # 状态管理
│   └── chatStore.ts  # 聊天状态
├── types/             # 类型定义
│   └── index.ts
├── App.tsx            # 主应用组件
├── main.tsx           # 应用入口
└── index.css          # 全局样式
```

## API 端点

应用需要后端 API 提供以下端点：

### 非流式聊天
- **POST** `/api/v1/chat`
- **请求**:
  ```json
  {
    "message": "string",
    "session_id": "string (optional)",
    "stream": false
  }
  ```
- **响应**:
  ```json
  {
    "response": "string",
    "session_id": "string"
  }
  ```

### 流式聊天
- **POST** `/api/v1/chat/stream`
- **响应**: SSE (Server-Sent Events)
- **事件格式**:
  ```json
  {
    "type": "token" | "done" | "error",
    "content": "string",
    "session_id": "string (optional)"
  }
  ```

## 开发指南

### 添加新的 UI 组件

shadcn/ui 组件位于 `src/components/ui/`，可以通过官方 CLI 添加：

```bash
npx shadcn-ui@latest add [component-name]
```

### 修改主题

编辑 `src/index.css` 中的 CSS 变量：

```css
:root {
  --primary: 221.2 83.2% 53.3%;
  --background: 0 0% 100%;
  /* ... */
}
```

### 状态管理

使用 Zustand 进行全局状态管理，示例：

```typescript
import { useChatStore } from "@/stores/chatStore"

function MyComponent() {
  const { messages, sendMessageStream } = useChatStore()
  // ...
}
```

## 性能优化

- ✅ 代码分割和懒加载
- ✅ Vite 构建优化
- ✅ React Query 缓存策略
- ✅ 虚拟滚动（消息列表）
- ✅ Markdown 渲染优化
- ✅ SSE 连接管理

## 浏览器支持

- Chrome (最新)
- Firefox (最新)
- Safari (最新)
- Edge (最新)

## 故障排查

### 依赖安装失败

```bash
rm -rf node_modules package-lock.json
npm install
```

### 开发服务器启动失败

检查端口 5173 是否被占用：

```bash
lsof -i :5173
```

### API 连接失败

1. 确保后端服务运行在 `http://localhost:8000`
2. 检查 `.env` 文件中的 `VITE_API_BASE_URL` 配置
3. 查看浏览器控制台错误信息

## 相关资源

- [React 文档](https://react.dev/)
- [Vite 文档](https://vitejs.dev/)
- [shadcn/ui 文档](https://ui.shadcn.com/)
- [Tailwind CSS 文档](https://tailwindcss.com/)
- [Zustand 文档](https://zustand-demo.pmnd.rs/)
- [TanStack Query 文档](https://tanstack.com/query/latest)

## License

MIT
