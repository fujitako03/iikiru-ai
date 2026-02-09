---
title: 言い切るAI
emoji: 🔥
colorFrom: gray
colorTo: red
sdk: gradio
sdk_version: 6.2.0
app_file: app.py
pinned: false
license: apache-2.0
short_description: ななまがり初瀬さんの「言い切る男」のパロディAIとして作った「言い切るAI」のデモサイトです
---

## 言い切るAI

ななまがり初瀬さんのネタ[「言い切る男」](https://www.youtube.com/playlist?list=PLYMjF6_K3td7_x9QUHzXbZ0Pc7ubFUtwP)のパロディAIです。
質問を入力すると、理由や前置きなしに短く言い切って回答します。

### セットアップ（ローカル）

```bash
# .env を作成し、必要な環境変数を設定
cp .env.example .env  # 値を編集してください

# 起動
uv run --with python-dotenv --with gradio --with requests --with openai app.py
```

### 環境変数

| 変数名 | 必須 | 説明 |
|---|---|---|
| `HF_ENDPOINT_URL` | Yes | HF Inference Endpoint の URL |
| `HF_TOKEN` | Yes | Hugging Face API トークン |
| `LOG_WEBHOOK_URL` | No | ログ送信先 Webhook URL |
| `LOG_WEBHOOK_TOKEN` | No | Webhook 認証用 Bearer トークン |

### デプロイ（HF Spaces）

環境変数は Settings > Secrets に設定してください。`.env` は不要です。

### リンク

- ブログ記事: https://zenn.dev/kosuke_fujita/articles/62501f9849dc30
- モデル: https://huggingface.co/fujitako03/iikiru-ai-lora