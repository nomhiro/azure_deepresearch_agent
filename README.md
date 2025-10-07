# Azure DeepResearch Agent

目的
- 指定トピックに関して、利用可能なリソース（学術論文、技術レポート等）を Deep Research ツール／Bing Grounding を使って収集・要約し、所定の形式で出力します。

前提
- Python 3.10+ がインストールされていること（リポジトリでは Python 3.12 で確認済）
- Azure の AI Projects（Project endpoint）、および Bing Grounding 接続が作成済みであること
- 実行環境で Azure 認証ができること（`DefaultAzureCredential` を使用）

インストール手順（PowerShell）
```powershell
cd C:\workspace\genai-development\azure_deepresearch_agent
python -m pip install --upgrade pip
pip install -r requirements.txt
```

環境変数
ルートにある `.env` を参考に環境変数を設定してください（ローカルでは `.env` を使うか、PowerShell で環境変数をエクスポートしてください）。主な変数:

- `PROJECT_ENDPOINT` : AI Projects のエンドポイント（例: https://<your-endpoint>/api/projects/<project>）
- `BING_RESOURCE_NAME` : Projects に登録した Bing Grounding 接続の名前
- `DEEP_RESEARCH_MODEL_DEPLOYMENT_NAME` : Deep Research 用モデルのデプロイ名
- `MODEL_DEPLOYMENT_NAME` : エージェント本体で使うモデルのデプロイ名

機密情報（サービスプリンシパル）を使う場合は次も設定します（ローカル `.env` に記載しても可）:
- `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_CLIENT_SECRET`

実行方法（PowerShell）
```powershell
# .env をロードする場合 (Linux/Mac の dotenv 実行方法とは異なるためPowerShellでは環境変数を手動で設定か、VSCode の "Env File" 機能を利用)
# 実行例:
python deepreserach.py
```

期待される出力
- 端末にエージェントの進捗と応答が表示され、完了時に `research_summary.md` が作成されます。