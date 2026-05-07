import streamlit as st
import base64
import json
import time
from datetime import datetime
from io import BytesIO
from openai import OpenAI
from PIL import Image

# ── Page config ──────────────────────────────────────
st.set_page_config(page_title="AI错题本", layout="centered")

# ── Subjects ─────────────────────────────────────────
SUBJECTS = ["全部", "语文", "数学", "英语", "物理", "化学", "历史", "政治"]
SUBJECT_COLORS = {
    "语文": "#4CAF50",
    "数学": "#2196F3",
    "英语": "#FF9800",
    "物理": "#9C27B0",
    "化学": "#F44336",
    "历史": "#795548",
    "政治": "#607D8B",
}

# ── Session state ────────────────────────────────────
if "error_book" not in st.session_state:
    st.session_state.error_book = []


# ── Helpers ──────────────────────────────────────────
def encode_image(image_file):
    """Read uploaded image and return (base64_string, format)."""
    img = Image.open(image_file)
    fmt = img.format or "JPEG"  # PIL detects actual format: JPEG, PNG, etc.
    buf = BytesIO()
    img.save(buf, format=fmt)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return b64_str, fmt.lower()


def call_vision_api(api_key, base64_image, img_format, user_text):
    """Call Qwen-VL vision API via OpenAI-compatible endpoint."""
    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    content = [
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/{img_format};base64,{base64_image}"},
        },
        {
            "type": "text",
            "text": f"请分析这道题。{('补充说明：' + user_text) if user_text else ''}",
        },
    ]

    system_prompt = """你是一个帮助中小学生分析错题的老师。
请根据图片内容（以及可能的文字说明）分析这道题，并严格按以下 JSON 格式返回，不要包含其他文字：

{
  "subject": "学科",
  "topic": "知识点",
  "question": "题目原文",
  "analysis": "详细分析（错误原因、正确解法）",
  "similar_tip": "同类题思路提示"
}"""

    try:
        resp = client.chat.completions.create(
            model="qwen-vl-plus",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
            temperature=0.3,
            timeout=60,
        )
        raw = resp.choices[0].message.content.strip()
        print("=" * 40)
        print("[DEBUG] AI 原始返回：")
        print(raw)
        print("=" * 40)
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("\n", 1)[0]
            if raw.endswith("```"):
                raw = raw[:-3]
        # 转义 LaTeX 反斜杠，避免 JSON 解析报错
        raw = raw.replace("\\", "\\\\")
        return json.loads(raw)
    except json.JSONDecodeError:
        st.error(f"AI 返回格式异常，无法解析 JSON。原始内容：\n{raw}")
        return None
    except Exception as e:
        st.error(f"调用 AI 失败：{str(e)}")
        return None


def render_subject_badge(subject):
    color = SUBJECT_COLORS.get(subject, "#333")
    st.markdown(
        f'<span style="background:{color};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.8rem;font-weight:600;">{subject}</span>',
        unsafe_allow_html=True,
    )


# ── Sidebar ──────────────────────────────────────────
st.sidebar.title("📘 AI错题本")

api_key = st.sidebar.text_input(
    "DASHSCOPE API Key（通义千问）",
    type="password",
    help="输入你的通义千问 DashScope API Key，不会保存到服务器。",
)

st.sidebar.markdown("---")
filter_subject = st.sidebar.selectbox("按学科筛选", SUBJECTS)

st.sidebar.markdown("---")
st.sidebar.caption(f"错题总数：{len(st.session_state.error_book)} 题")

# ── Main tabs ────────────────────────────────────────
tab1, tab2 = st.tabs(["📝 添加错题", "📖 我的错题本"])

# ═══════════════════════════════════════════════════════
# Tab 1 — Add Error
# ═══════════════════════════════════════════════════════
with tab1:
    st.subheader("上传错题")

    uploaded_file = st.file_uploader(
        "选择题目图片（支持 jpg/png/jpeg）",
        type=["jpg", "jpeg", "png"],
    )

    user_text = st.text_area(
        "补充说明（选填）",
        placeholder="例如：这是第3章的练习题，我不太理解为什么要用这个公式……",
        height=80,
    )

    col1, col2 = st.columns([1, 4])
    with col1:
        analyze_btn = st.button("🤖 AI 批改", type="primary", use_container_width=True)

    if analyze_btn:
        if not api_key:
            st.warning("请在左侧边栏输入 DashScope API Key。")
        elif not uploaded_file:
            st.warning("请上传题目图片。")
        else:
            with st.spinner("AI 正在分析题目，请稍候…"):
                b64, img_fmt = encode_image(uploaded_file)
                result = call_vision_api(api_key, b64, img_fmt, user_text)

            if result:
                st.success("分析完成！")

                # Display result card
                with st.container(border=True):
                    cols = st.columns([1, 5])
                    with cols[0]:
                        render_subject_badge(result.get("subject", "未知"))
                    with cols[1]:
                        st.markdown(f"**知识点**：{result.get('topic', '—')}")

                    st.markdown("**题目**")
                    st.write(result.get("question", "—"))

                    st.markdown("**分析**")
                    st.markdown(result.get("analysis", "—"))

                    st.markdown("**同类题思路提示**")
                    st.markdown(result.get("similar_tip", "—"))

                if st.button("📥 加入错题本", key="save_btn", type="secondary"):
                    entry = {
                        "id": int(time.time() * 1000),
                        "subject": result.get("subject", "未知"),
                        "topic": result.get("topic", ""),
                        "question": result.get("question", ""),
                        "analysis": result.get("analysis", ""),
                        "similar_tip": result.get("similar_tip", ""),
                        "image": b64,
                        "image_format": img_fmt,
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                    st.session_state.error_book.append(entry)
                    st.toast("已加入错题本！", icon="✅")
                    st.rerun()

# ═══════════════════════════════════════════════════════
# Tab 2 — Error Book
# ═══════════════════════════════════════════════════════
with tab2:
    st.subheader("我的错题本")

    book = st.session_state.error_book

    if not book:
        st.info("还没有错题，去「添加错题」页面录入吧。")
    else:
        # Filter
        filtered = (
            book if filter_subject == "全部"
            else [e for e in book if e["subject"] == filter_subject]
        )

        if not filtered:
            st.info(f"「{filter_subject}」学科下没有错题。")
        else:
            st.caption(f"共 {len(filtered)} 题")

            for idx, entry in enumerate(filtered):
                with st.container(border=True):
                    cols = st.columns([1, 4, 2])
                    with cols[0]:
                        render_subject_badge(entry["subject"])
                    with cols[1]:
                        st.markdown(f"**{entry['topic'] or '未分类'}**")
                    with cols[2]:
                        st.caption(entry["created_at"])

                    st.markdown(entry["question"][:120] + ("…" if len(entry["question"]) > 120 else ""))

                    with st.expander("查看详情"):
                        st.markdown("**详细分析**")
                        st.markdown(entry["analysis"])
                        st.markdown("**同类题思路**")
                        st.markdown(entry["similar_tip"])

                        if entry.get("image"):
                            img_bytes = base64.b64decode(entry["image"])
                            st.image(img_bytes, caption="原题图片", use_container_width=True)

                    # Delete button
                    if st.button("🗑️ 删除", key=f"del_{entry['id']}", help="删除此题"):
                        st.session_state.error_book = [
                            e for e in st.session_state.error_book
                            if e["id"] != entry["id"]
                        ]
                        st.toast("已删除", icon="🗑️")
                        st.rerun()
