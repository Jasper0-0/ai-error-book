# AI错题本 Demo

## 技术栈
- Python + Streamlit
- DeepSeek API（模型：deepseek-chat，图片用 deepseek-vision 或 base64 传图）
- 无数据库，用 st.session_state 存错题列表

## 文件结构
app.py          # 主入口，所有逻辑
requirements.txt
.env.example    # DEEPSEEK_API_KEY=your_key_here

## 功能模块

### 1. 侧边栏
- APP名称"AI错题本"
- API Key 输入框（st.text_input，type=password）
- 学科筛选下拉（全部/数学/英语/语文/物理/化学/历史/政治）

### 2. 主区域 - 上传页（Tab 1: "添加错题"）
- st.file_uploader，接受图片（jpg/png/jpeg）
- 可选：手动输入题目文字（st.text_area）
- 点击"AI解析"按钮后：
  - 将图片转base64发给DeepSeek
  - system prompt要求返回JSON：
    {
      "subject": "学科",
      "topic": "知识点",
      "question": "题目内容",
      "analysis": "详细解析",
      "similar_tip": "同类题思路提示"
    }
  - 解析结果展示在页面上
  - 用户点"加入错题本"保存到session_state

### 3. 主区域 - 错题本页（Tab 2: "我的错题本"）
- 按学科筛选
- 每道题显示为卡片：题目摘要、学科标签、时间
- 点击展开看完整解析

### 4. DeepSeek调用
- 用openai SDK（pip install openai），base_url改为DeepSeek端点
- 图片用base64 inline传入
- 超时处理 + 错误提示

## UI要求
- 简洁，用Streamlit原生组件
- 学科标签用st.badge或彩色st.markdown
- 加载时显示spinner

## 部署
- secrets.toml管理API Key（不hardcode）
- requirements.txt包含：streamlit, openai, pillow, python-dotenv