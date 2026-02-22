import streamlit as st
import google.generativeai as genai
import os
import random
import re


# 2. 界面美化
st.set_page_config(page_title="OH卡私人引导师", layout="wide")
st.markdown("""
    <style>
    .stApp { background-color: #F7F3F0; color: #3A3A3A; }
    .stChatMessage { background-color: rgba(255,255,255,0.6); border-radius: 10px; padding: 15px; margin-bottom: 10px;}
    </style>
""", unsafe_allow_html=True)

# 3. 文档加载
def load_docs():
    sop, names = "你是一位专业OH卡引导师，请问一个开放式问题。", ["我是谁"]
    try:
        if os.path.exists('ai_sop.md'):
            with open('ai_sop.md', 'r', encoding='utf-8') as f: sop = f.read()
        if os.path.exists('spreads.md'):
            with open('spreads.md', 'r', encoding='utf-8') as f:
                content = f.read()
                found = re.findall(r'牌阵名称：(.*?)(?:\s|$)', content)
                if found: names = found
    except: pass
    return sop, names

sop_content, spread_options = load_docs()

# --- 【修复核心】真正的万能钥匙，穷尽 Google 所有模型 ---
def get_ai_response(prompt_text):
    # 把之前成功连上的那些名字全部加回来！
    models_to_test = [
        'gemini-2.5-flash', 
        'gemini-2.0-flash', 
        'gemini-1.5-pro',
        'gemini-1.5-flash', 
        'gemini-pro',
        'gemini-1.0-pro'
    ]
    last_err = ""
    for m in models_to_test:
        try:
            model = genai.GenerativeModel(m)
            response = model.generate_content(prompt_text)
            return response.text
        except Exception as e:
            last_err = str(e)
            continue
    return f"⚠️ 引导师的信号被风吹断了，请等10秒再试。底层报错: {last_err}"

# 4. 侧边栏
with st.sidebar:
    st.markdown("### 🪞 潜意识镜子")
    api_key = st.text_input("Gemini API Key", type="password")
    user_issue = st.text_area("当下的困惑", placeholder="描述你想探索的情境...", height=150)
    selected_spread = st.selectbox("选择牌阵", spread_options)
    
    if st.button("✨ 开启探索"):
        if api_key and user_issue:
            st.session_state.ready = True
            st.session_state.drawn_cards = None
            st.session_state.messages = [] 
            # 必须保留的 REST 协议
            genai.configure(api_key=api_key.strip(), transport='rest')
        else:
            st.warning("请填入 Key 和 困惑内容")

# 5. 主界面
st.title("💡 OH卡私人引导师")

if 'ready' in st.session_state:
    pic_p, word_p = "OH卡 基础卡图卡", "OH卡基础卡 字卡"
    
    if st.session_state.get('drawn_cards') is None:
        try:
            img = random.choice([f for f in os.listdir(pic_p) if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
            word = random.choice([f for f in os.listdir(word_p) if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
            st.session_state.drawn_cards = (img, word)
        except Exception as e:
            st.error(f"图片读取失败，请检查文件夹：{e}")

    if st.session_state.drawn_cards:
        img_f, word_f = st.session_state.drawn_cards
        c1, c2 = st.columns(2)
        with c1: st.image(os.path.join(pic_p, img_f), use_container_width=True, caption="直觉图卡")
        with c2: st.image(os.path.join(word_p, word_f), use_container_width=True, caption="潜意识字卡")
            
        st.markdown("---")
        
        # 确保聊天记录存在
        if 'messages' not in st.session_state:
            st.session_state.messages = []

        # 首次提问
        if not st.session_state.messages:
            with st.spinner("引导师正在凝视卡片..."):
                prompt = f"你是一位专业OH卡引导师。SOP：{sop_content}。用户困惑：{user_issue}。卡片画面详情见附文。请结合用户的困惑，直接发起第一轮提问。记住：严格遵守SOP，不要解释牌意，只问一个基于细节的开放式问题。"
                reply = get_ai_response(prompt)
                st.session_state.messages.append({"role": "assistant", "content": reply})

        # 渲染聊天记录
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # 你的输入框
        if user_input := st.chat_input("在卡片中，你看到了什么？输入你的感受..."):
            st.session_state.messages.append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)

            with st.chat_message("assistant"):
                with st.spinner("引导师正在倾听..."):
                    history_context = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
                    chat_prompt = f"你是一位专业OH卡引导师。参考SOP：{sop_content}。\n当前对话记录：\n{history_context}\n\n请以引导师的口吻，温和、简短地回应用户的最新分享，并视情况抛出下一个递进的开放式问题。不要长篇大论，保持对话感。"
                    
                    reply = get_ai_response(chat_prompt)
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    # --- 新增：导出对话记录功能 ---
        st.markdown("---")
        if st.session_state.messages:
            # 自动排版导出的日记格式
            chat_export = f"【OH卡潜意识探索记录】\n"
            chat_export += f"探索情境：{user_issue}\n"
            chat_export += f"抽中图卡：{img_f} | 抽中字卡：{word_f}\n\n"
            chat_export += "="*30 + "\n\n"
            
            for msg in st.session_state.messages:
                role = "引导师" if msg["role"] == "assistant" else "我"
                chat_export += f"{role}：\n{msg['content']}\n\n"
            
            # 生成一键下载按钮
            st.download_button(
                label="📥 导出本次探索日记",
                data=chat_export,
                file_name="OH卡潜意识日记.txt",
                mime="text/plain",
                use_container_width=True
            )