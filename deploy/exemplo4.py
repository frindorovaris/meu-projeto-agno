# 1 - IMPORTS ===========================================================
import requests
import json
import streamlit as st
import os
import sys

# Atalho: se você rodar com "python exemplo4.py" (ou pelo botão ▶ do VS Code),
# o arquivo se reinicia sozinho do jeito certo, com "streamlit run".
from streamlit import runtime
if __name__ == "__main__" and not runtime.exists():
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", __file__, *sys.argv[1:]]
    sys.exit(stcli.main())

AGENT_ID = "agente_pdf"
# Local: http://localhost:7777 (rode o exemplo2 antes). Depois do deploy, troque pela URL do SEU Render,
# ou defina AGENT_API_URL no .env. (https://modulo3-api.onrender.com era o servidor do professor.)
API_URL = os.getenv("AGENT_API_URL", "http://localhost:7777")
ENDPOINT = f"{API_URL}/agents/{AGENT_ID}/runs"

# 2 - Conexão com o Agno (SERVER) =========================================

def get_response_stream(message: str):
    response = requests.post(
        url=ENDPOINT,
        data={
            "message": message,
            "stream": "true"
        },
        stream=True
    )

    # 2.1 - Streaming (processamento) ====================================
    for line in response.iter_lines():
        if line:
            # Parse Server-Sent Events
            if line.startswith(b'data: '):
                data = line[6:] # Remove 'data: ' prefix
                try:
                    event = json.loads(data)
                    yield event
                except json.JSONDecodeError:
                    continue


# 3 - Streamlit ==========================================================

st.set_page_config(page_title="Agent Chat PDF")
st.title("Agent Chat PDF")

# 3.1 - Histórico ==========================================================
if "messages" not in st.session_state:
    st.session_state.messages = []

# 3.2 - Mostrar histórico ==================================================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and msg.get("process"):
            with st.expander(label="Process", expanded=False):
                st.json(msg["process"])
        st.markdown(msg["content"])

# 3.3 - Input do usuário ==================================================
if prompt := st.chat_input("Digite sua mensagem..."):
    # Adicionar mensagem do usuário (memoria do streamlit)
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""
    
    # processamento streaming
    for event in get_response_stream(prompt):
        event_type = event.get("event", "")
        
        # Tool call iniciado
        if event_type == "ToolCallStarted":
            tool_name = event.get("tool", {}).get("tool_name")
            with st.status(f"Executando {tool_name}...", expanded=True):
                st.json(event.get("tool", {}).get("tool_args", {}))

        # Conteúdo da resposta
        elif event_type == "RunContent":
            content = event.get("content", "")
            if content:
                full_response += content
                response_placeholder.markdown(full_response + "▌")
    
    response_placeholder.markdown(full_response)

    # salvar a resposta e histórico na session state
    st.session_state.messages.append({
            "role": "assistant",
            "content": full_response
        })