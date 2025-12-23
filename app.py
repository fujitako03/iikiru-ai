import os
import time
import json
import uuid
import requests
import gradio as gr
from openai import OpenAI

# ==== Secrets / Vars (HF SpacesのSettings > Secrets / Variablesで設定) ====
LOG_WEBHOOK_URL = os.getenv("LOG_WEBHOOK_URL", "")  # 例: https://your-api.example.com/log
LOG_WEBHOOK_TOKEN = os.getenv("LOG_WEBHOOK_TOKEN", "")  # 任意（あれば検証用）
HF_ENDPOINT_URL = os.getenv("HF_ENDPOINT_URL", "")  # 任意: 推論をHF Inference Endpointに投げる場合
HF_TOKEN = os.getenv("HF_TOKEN", "")  # 任意: 上記利用時

client = OpenAI(
    base_url=HF_ENDPOINT_URL,
    api_key=HF_TOKEN,
)

APP_NAME = "言い切るAI"

def safe_post_log(payload: dict) -> None:
    """失敗してもUIを止めないログ送信（最小実装）"""
    if not LOG_WEBHOOK_URL:
        return
    headers = {"Content-Type": "application/json"}
    if LOG_WEBHOOK_TOKEN:
        headers["Authorization"] = f"Bearer {LOG_WEBHOOK_TOKEN}"
    try:
        requests.post(LOG_WEBHOOK_URL, headers=headers, json=payload, timeout=3)
    except Exception:
        pass  # ログ失敗は無視（本番では必要ならリトライ/バッファリング）

def call_inference_endpoint(prompt: str) -> str:
    """OpenAI クライアントを使用して推論を行う（パラメータ固定）"""
    try:
        resp = client.chat.completions.create(
            model="fujitako03/iikiru-ai-lora",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=16,
            temperature=0.0,
            top_p=0.9,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"エラーが発生しました: {str(e)}"

def build_prompt(q: str) -> str:
    rules = (
        ""
    )
    return f"{rules}\n質問: {q}\n回答:"

def answer(question: str, request_id_state: str):
    # セッション/リクエスト識別子（最小）
    req_id = request_id_state or str(uuid.uuid4())
    t0 = time.time()

    prompt = build_prompt(question)
    out = call_inference_endpoint(prompt)

    latency_ms = int((time.time() - t0) * 1000)

    # ログ payload（項目固定）
    log = {
        "app": APP_NAME,
        "request_id": req_id,
        "timestamp": int(time.time()),
        "question": question,
        "answer": out,
        "latency_ms": latency_ms,
        "params": {
            "max_new_tokens": 16,
            "temperature": 0.0,
            "top_p": 0.9,
        },
    }
    safe_post_log(log)

    # 次回以降も同一セッションで追えるようstate返す
    return out, req_id

with gr.Blocks(title=APP_NAME) as demo:
    gr.Markdown(f"# 🗣️ {APP_NAME}\n世の中の答えが出ていない質問をすると、言い切るAIが答えを出します。")
    gr.Markdown(f"ななまがり初瀬さんの[言い切る男](https://www.youtube.com/playlist?list=PLYMjF6_K3td7_x9QUHzXbZ0Pc7ubFUtwP)をインスパイアして作成しました。詳しくはこちらの記事をご覧ください。")


    request_id_state = gr.State("")

    with gr.Row():
        question = gr.Textbox(label="質問", placeholder="例：きのこか、たけのこか？", lines=2)

    btn = gr.Button("言い切るAIに聞く", variant="primary")
    output = gr.Textbox(label="回答", lines=2)
    debug = gr.Textbox(label="request_id（デバッグ用）", lines=1)

    btn.click(
        fn=answer,
        inputs=[question, request_id_state],
        outputs=[output, request_id_state],
    ).then(lambda rid: rid, inputs=[request_id_state], outputs=[debug])

demo.launch()