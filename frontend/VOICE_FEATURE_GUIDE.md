# 语音功能使用指南

Jarvis AI 助手前端已完成语音交互功能的集成，包括语音输入（ASR）和语音播放（TTS）。

## 功能概览

### 1. 语音输入 (Voice Recorder)
- **位置**: 聊天输入框旁边的麦克风按钮
- **功能**: 录制语音并自动识别为文字
- **自动发送**: 识别完成后自动发送到聊天

### 2. 语音播放 (TTS Player)
- **位置**: AI 回复消息的右下角
- **功能**: 将 AI 回复朗读出来
- **播放控制**: 点击播放，再次点击停止

## 使用方法

### 语音输入流程
1. 点击输入框旁的麦克风按钮 🎤
2. 授权浏览器访问麦克风（首次使用）
3. 开始说话（按钮会显示录音中状态）
4. 点击停止按钮 ⏹️ 结束录音
5. 系统自动识别并发送消息

**快捷操作**:
- 录音中可点击"取消"按钮放弃录音
- 识别失败会显示错误提示

### 语音播放流程
1. AI 回复完成后，消息右下角会出现播放按钮 🔊
2. 点击播放按钮开始朗读
3. 播放中可点击停止按钮 ⏹️
4. 再次点击可重新播放

**优化特性**:
- 音频缓存：相同内容不会重复生成
- 自动清理：防止内存泄漏

## 技术实现

### 核心组件

#### VoiceRecorder 组件
```typescript
// 使用示例
<VoiceRecorder
  onTranscribed={(text) => console.log(text)}
  language="zh"
/>
```

**特性**:
- 使用 MediaRecorder API 录音
- 支持音频增强（回声消除、噪声抑制）
- 实时状态反馈（idle/recording/processing/error）
- 自动处理麦克风权限

#### TTSPlayer 组件
```typescript
// 使用示例
<TTSPlayer
  text="要朗读的文本"
  voice="zh-CN-XiaoxiaoNeural"
  autoPlay={false}
/>
```

**特性**:
- 使用 Web Audio API 播放
- 音频缓存机制（最多 50 条）
- 播放状态管理（idle/loading/playing/error）
- 自动资源清理

### API 接口

#### 语音识别 API
```typescript
POST /api/v1/voice/transcribe
Content-Type: multipart/form-data

{
  audio: Blob,         // 音频文件
  language: "zh",      // 语言代码
  session_id?: string  // 会话 ID
}

Response:
{
  text: string,        // 识别的文本
  language: string,    // 识别的语言
  confidence?: number  // 识别置信度
}
```

#### 文本转语音 API
```typescript
POST /api/v1/voice/synthesize
Content-Type: application/json

{
  text: string,        // 要转换的文本
  voice?: string,      // 语音名称
  rate?: number,       // 语速
  volume?: number      // 音量
}

Response: audio/wav (Blob)
```

## 浏览器兼容性

### 语音输入
- ✅ Chrome 49+
- ✅ Edge 79+
- ✅ Firefox 25+
- ✅ Safari 14.1+
- ⚠️ 需要 HTTPS 或 localhost

### 语音播放
- ✅ 所有现代浏览器
- ✅ 支持 audio/wav 格式

## 已知限制

### 语音识别
1. **麦克风权限**: 需要用户授权访问麦克风
2. **环境噪音**: 嘈杂环境可能影响识别准确度
3. **音频格式**: 默认使用 `audio/webm;codecs=opus`
4. **录音时长**: 建议单次录音不超过 60 秒

### 语音播放
1. **文本长度**: 超长文本可能生成较大音频文件
2. **缓存限制**: 最多缓存 50 条音频（LRU 策略）
3. **网络延迟**: 首次播放需要等待音频生成
4. **自动播放**: 浏览器可能阻止自动播放

## 故障排查

### 语音识别失败
**问题**: 点击麦克风按钮没反应
- 检查麦克风权限是否授权
- 检查浏览器控制台错误信息
- 确认后端 ASR 服务是否启动

**问题**: 识别准确度低
- 在安静环境下测试
- 说话清晰，语速适中
- 检查麦克风设备是否正常

### 语音播放失败
**问题**: 点击播放按钮无响应
- 检查浏览器控制台错误
- 确认后端 TTS 服务是否启动
- 检查网络连接

**问题**: 音频断断续续
- 检查网络速度
- 尝试减少音频质量设置
- 清除浏览器缓存

## 性能优化建议

### 前端优化
1. **音频缓存**: TTSPlayer 自动缓存已生成的音频
2. **懒加载**: 音频仅在需要时生成
3. **资源清理**: 组件卸载时自动清理 Blob URL
4. **并发控制**: 限制同时播放的音频数量

### 后端优化
1. **流式传输**: 使用流式 TTS 减少等待时间
2. **音频压缩**: 使用高效的音频编码格式
3. **服务缓存**: 缓存常见文本的音频
4. **负载均衡**: 分布式部署语音服务

## 未来改进计划

### 短期 (v1.1)
- [ ] 支持更多语言和方言
- [ ] 添加语速和音量控制
- [ ] 实时波形可视化
- [ ] 键盘快捷键支持（Space 键录音）

### 中期 (v1.2)
- [ ] 流式语音识别
- [ ] 流式 TTS 播放
- [ ] 语音情感分析
- [ ] 多人语音识别

### 长期 (v2.0)
- [ ] 本地语音识别（离线模式）
- [ ] 语音克隆功能
- [ ] 实时语音翻译
- [ ] 语音指令控制

## 开发者指南

### 添加新的语音语言
```typescript
// 在 VoiceRecorder 组件中
<VoiceRecorder
  onTranscribed={handleTranscribed}
  language="en" // 修改为其他语言代码
/>
```

### 自定义 TTS 语音
```typescript
// 在 TTSPlayer 组件中
<TTSPlayer
  text={message.content}
  voice="en-US-JennyNeural" // 使用英语语音
/>
```

### 扩展音频格式支持
```typescript
// 在 VoiceRecorder.tsx 中修改
const mediaRecorder = new MediaRecorder(stream, {
  mimeType: "audio/wav", // 修改为其他格式
})
```

## 相关文档

- [后端语音模块文档](../app/voice/README.md)
- [API 接口文档](../docs/API.md)
- [组件开发规范](./COMPONENT_GUIDE.md)

## 反馈与支持

如遇到问题或有改进建议，请：
1. 查看浏览器控制台错误信息
2. 检查后端服务日志
3. 提交 Issue 到项目仓库
4. 联系开发团队

---

**版本**: v1.0.0
**更新日期**: 2025-01-13
**维护者**: Frontend Team
