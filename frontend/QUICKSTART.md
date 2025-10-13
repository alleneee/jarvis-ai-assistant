# 快速启动指南

## 前提条件

1. **后端服务已启动**
   ```bash
   # 在 jarvis 根目录
   cd /Users/niko/jarvis
   uvicorn app.main:app --reload --port 8000
   ```

   确保后端运行在 http://localhost:8000

2. **Node.js 已安装**
   - 推荐版本: Node.js 18+ 或 20+
   - 检查版本: `node --version`

## 启动步骤

### 1. 进入前端目录
```bash
cd /Users/niko/jarvis/frontend
```

### 2. 安装依赖（首次运行）
```bash
npm install
```

### 3. 启动开发服务器
```bash
npm run dev
```

应用将在 **http://localhost:5173** 启动

### 4. 打开浏览器
访问 http://localhost:5173 即可使用聊天界面

## 验证清单

✅ 后端服务运行在 http://localhost:8000
✅ 前端服务运行在 http://localhost:5173
✅ 浏览器控制台无错误
✅ 可以发送消息并收到流式响应

## 功能测试

### 测试流式响应
1. 输入："请写一首关于 AI 的诗"
2. 观察打字机效果的流式响应

### 测试 Markdown 渲染
1. 输入："请用 Markdown 格式回复，包含代码块"
2. 验证 Markdown 和代码高亮正确渲染

### 测试错误处理
1. 停止后端服务
2. 发送消息
3. 应该看到错误提示 Toast

## 常见问题

### 端口被占用
```bash
# 查看占用端口的进程
lsof -i :5173

# 或修改端口
npm run dev -- --port 3000
```

### 无法连接后端
检查：
1. 后端是否在 8000 端口运行
2. `.env` 文件中的 API URL 是否正确
3. 浏览器控制台的网络请求

### 依赖安装失败
```bash
# 清除缓存重新安装
rm -rf node_modules package-lock.json
npm install
```

## 开发命令

```bash
# 启动开发服务器（热重载）
npm run dev

# 构建生产版本
npm run build

# 预览生产构建
npm run preview

# 代码检查
npm run lint
```

## 项目结构

```
frontend/
├── src/
│   ├── components/ui/     # UI 基础组件
│   ├── features/chat/     # 聊天功能
│   ├── hooks/            # 自定义 Hooks
│   ├── lib/              # 工具库和 API
│   ├── stores/           # Zustand 状态管理
│   ├── types/            # TypeScript 类型
│   ├── App.tsx           # 主应用
│   └── main.tsx          # 入口文件
├── public/               # 静态资源
├── dist/                 # 构建产物
└── package.json          # 依赖配置
```

## 技术栈

- React 18 + TypeScript
- Vite 5 (构建工具)
- Tailwind CSS (样式)
- shadcn/ui (UI 组件)
- Zustand (状态管理)
- Axios (HTTP 客户端)
- react-markdown (Markdown 渲染)

## 下一步

完整文档请查看 [README.md](./README.md)
