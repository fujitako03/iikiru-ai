"""言い切るAI — 質問に対して短く言い切る回答を返す Gradio アプリ。

ななまがり初瀬さんのネタ「言い切る男」のパロディAI。
llm-jp-3.1-1.8b-instruct4 を QLoRA で SFT したモデルを使用。
"""

import os
import time
import uuid
import requests
import gradio as gr
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# ==== 環境変数 (ローカル: .env / HF Spaces: Settings > Secrets) ====
LOG_WEBHOOK_URL = os.getenv("LOG_WEBHOOK_URL", "")  # 例: https://your-api.example.com/log
LOG_WEBHOOK_TOKEN = os.getenv("LOG_WEBHOOK_TOKEN", "")  # 任意（あれば検証用）
HF_ENDPOINT_URL = os.getenv("HF_ENDPOINT_URL", "")  # 任意: 推論をHF Inference Endpointに投げる場合
HF_TOKEN = os.getenv("HF_TOKEN", "")  # 任意: 上記利用時

FORM_FIELDS = {
    "question": "entry.1265716382",
    "answer":   "entry.1285305553",
    "user_id": "entry.1013261471"
}

APP_NAME = "言い切るAI"

FORM_URL = "https://docs.google.com/forms/u/0/d/e/1FAIpQLSeKrvMSK0unbt-3wOhWXOwM0oPrp5UZ8OmJ5N7GKWH2mRKv-Q/formResponse"

client = OpenAI(
    base_url=HF_ENDPOINT_URL,
    api_key=HF_TOKEN,
)



def post_to_google_form(question: str, answer: str, user_id: str):
    """質問・回答・ユーザーIDをGoogleフォームに送信する。"""
    data = {
        FORM_FIELDS["question"]: question,
        FORM_FIELDS["answer"]: answer,
        FORM_FIELDS["user_id"]: user_id,
    }
    requests.post(FORM_URL, data=data, timeout=5)

def safe_post_log(payload: dict) -> None:
    """失敗しても UI を止めないログ送信。"""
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
    """HF Inference Endpoint に推論リクエストを送り、回答テキストを返す。"""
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
    """質問文を推論用プロンプト形式に変換する。"""
    rules = (
        ""
    )
    return f"{rules}\n質問: {q}\n回答:"

def answer(question: str, request_id_state: str):
    """演出付きで質問に回答するジェネレータ。ログ送信・フォーム送信も行う。"""
    # セッション/リクエスト識別子（最小）
    req_id = request_id_state or str(uuid.uuid4())
    t0 = time.time()

    # 解答欄に1行ずつ上書き表示する演出
    prelude_lines = [
        "どうも、言い切るAIです",
        f"{question}",
        "これまだ答えでてないですよね",
        "私がその答えを言い切りましょう！！！！",
        ""
    ]

    for line in prelude_lines:
        yield line, req_id
        time.sleep(2.5)  # 演出のためのスリープ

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

    # Googleフォームに送信
    try:
        post_to_google_form(
            question=question,
            answer=out,
            user_id=req_id
        )  
    except Exception as e:
        print("form post failed:", e)

    # 最終回答をyield
    yield out, req_id

with gr.Blocks(title=APP_NAME, theme=gr.themes.Default()) as demo:
    gr.Markdown(f"# {APP_NAME}\n[クソアプリアドベントカレンダー2025](https://zenn.dev/kosuke_fujita/articles/62501f9849dc30)の企画で制作した、ななまがり初瀬さんのネタ[「言い切る男」](https://www.youtube.com/playlist?list=PLYMjF6_K3td7_x9QUHzXbZ0Pc7ubFUtwP)のパロディAIです。元ネタを見たことがない方は、先にご覧ください。")

    gr.Image(value="https://raw.githubusercontent.com/fujitako03/assets/refs/heads/main/iikiru-ai.GIF", label="言い切るAI", interactive=False)

    request_id_state = gr.State("")

    with gr.Row():
        template1 = gr.Button("男女の友情は成立するか？", size="sm")
        template2 = gr.Button("犬か、猫か？", size="sm")
        template3 = gr.Button("GeminiかChatGPTか？", size="sm")

    with gr.Row():
        question = gr.Textbox(label="質問", placeholder="例：卵が先か、鶏が先か？", lines=2)

    template1.click(fn=lambda: "男女の友情は成立するか？", outputs=question)
    template2.click(fn=lambda: "犬か、猫か？", outputs=question)
    template3.click(fn=lambda: "GeminiかChatGPTか？", outputs=question)

    btn = gr.Button("言い切るAIに聞く", variant="primary")
    output = gr.Textbox(label="回答", lines=2)

    btn.click(
        fn=answer,
        inputs=[question, request_id_state],
        outputs=[output, request_id_state],
    )

    gr.Markdown(f"## 技術解説\n**言い切るAI**は、日本語オープンウェイトモデル **llm-jp-3.1-1.8b-instruct4** をベースに構築した、**ファインチューニングモデル**です。\n\n学習には **Unsloth** を用いた **QLoRAベースのSFT（教師ありファインチューニング）** を採用しています。\n\n学習データは **ShareGPT形式の1問1答のみ**で構成し、**理由説明や前置きを一切含めず、短く言い切る回答だけ**を与え続けることで、**「説明しないほうが正解」** という出力スタイルをモデルに定着させました。\n\nブログ記事：https://zenn.dev/kosuke_fujita/articles/62501f9849dc30\n\nモデル公開先：\nhttps://huggingface.co/fujitako03/iikiru-ai-lora")

demo.launch(theme=gr.themes.Default(primary_hue="red"))