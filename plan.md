# AWS S3ストレージ実装計画書

## 概要
`/convert` エンドポイントで受け取ったファイルと変換後のマークダウンをAWS S3に保存する機能を実装する。

## 現状分析

### 現在の処理フロー
1. ファイルをアップロード受信 ([main.py:24](main.py#L24))
2. 一時ファイルに保存 ([main.py:35-38](main.py#L35-L38))
3. MarkItDownで変換 ([main.py:41-42](main.py#L41-L42))
4. 一時ファイルを削除 ([main.py:45](main.py#L45))
5. JSONレスポンスとして返却 ([main.py:47-52](main.py#L47-L52))

### 課題
- アップロードされたファイルは一時保存のみで永続化されない
- 変換されたマークダウンはレスポンスとして返すのみで保存されない
- ファイルの履歴管理ができない

## 実装計画

### 1. 依存関係の追加

#### pyproject.toml
```toml
dependencies = [
    "fastapi>=0.124.0",
    "markitdown[all]>=0.1.4",
    "python-multipart>=0.0.20",
    "uvicorn[standard]>=0.38.0",
    "boto3>=1.34.0",           # AWS SDK for Python
    "python-dotenv>=1.0.0",    # 環境変数管理
]
```

### 2. 環境設定ファイルの追加

#### .env (新規作成)
```env
# AWS認証情報
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=ap-northeast-1

# S3バケット設定
S3_BUCKET_NAME=all-to-markdown-storage
S3_ORIGINAL_FILES_PREFIX=uploads/original/
S3_MARKDOWN_FILES_PREFIX=uploads/markdown/
```

#### .env.example (新規作成 - Gitにコミット用)
```env
# AWS認証情報
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=ap-northeast-1

# S3バケット設定
S3_BUCKET_NAME=
S3_ORIGINAL_FILES_PREFIX=uploads/original/
S3_MARKDOWN_FILES_PREFIX=uploads/markdown/
```

#### .gitignore (更新または新規作成)
```
.env
.venv/
__pycache__/
*.pyc
```

### 3. S3クライアント設定モジュール

#### s3_client.py (新規作成)
```python
import boto3
from botocore.exceptions import ClientError
import os
from dotenv import load_dotenv

# 環境変数の読み込み
load_dotenv()

class S3Client:
    """AWS S3クライアントラッパー"""

    def __init__(self):
        self.bucket_name = os.getenv("S3_BUCKET_NAME")
        self.original_prefix = os.getenv("S3_ORIGINAL_FILES_PREFIX", "uploads/original/")
        self.markdown_prefix = os.getenv("S3_MARKDOWN_FILES_PREFIX", "uploads/markdown/")

        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=os.getenv("AWS_REGION", "ap-northeast-1")
        )

    def upload_file(self, file_data: bytes, filename: str, prefix: str, content_type: str = None) -> str:
        """
        S3にファイルをアップロード

        Args:
            file_data: ファイルのバイナリデータ
            filename: ファイル名
            prefix: S3のプレフィックス(フォルダパス)
            content_type: MIMEタイプ

        Returns:
            S3のオブジェクトキー
        """
        pass

    def get_file_url(self, object_key: str, expiration: int = 3600) -> str:
        """
        S3オブジェクトの署名付きURL生成

        Args:
            object_key: S3オブジェクトキー
            expiration: URL有効期限(秒)

        Returns:
            署名付きURL
        """
        pass
```

### 4. ファイル名生成ユーティリティ

#### utils.py (新規作成)
```python
from datetime import datetime
import uuid
import os

def generate_unique_filename(original_filename: str) -> tuple[str, str]:
    """
    ユニークなファイル名を生成

    Args:
        original_filename: 元のファイル名

    Returns:
        (タイムスタンプ付きファイル名, UUID)
    """
    # UUIDを生成
    file_uuid = str(uuid.uuid4())

    # タイムスタンプを生成 (YYYYMMDD_HHMMSS)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ファイル名と拡張子を分離
    name, ext = os.path.splitext(original_filename)

    # 新しいファイル名: {timestamp}_{uuid}_{original_name}{ext}
    new_filename = f"{timestamp}_{file_uuid}_{name}{ext}"

    return new_filename, file_uuid

def generate_markdown_filename(original_filename: str, file_uuid: str) -> str:
    """
    マークダウンファイル名を生成

    Args:
        original_filename: 元のファイル名
        file_uuid: 元のファイルのUUID

    Returns:
        マークダウンファイル名
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = os.path.splitext(original_filename)[0]

    return f"{timestamp}_{file_uuid}_{name}.md"
```

### 5. main.pyの更新

#### 主な変更点

1. **S3クライアントの初期化**
```python
from s3_client import S3Client

# アプリケーション起動時にS3クライアントを初期化
s3_client = S3Client()
```

2. **convertエンドポイントの更新**
```python
@app.post("/convert")
async def convert_to_markdown(file: UploadFile = File(...)):
    """
    処理フロー:
    1. ファイル受信
    2. 一時ファイルに保存
    3. 元のファイルをS3にアップロード
    4. MarkItDownで変換
    5. 変換後のマークダウンをS3にアップロード
    6. 一時ファイル削除
    7. レスポンス返却(S3 URLを含む)
    """
    pass
```

3. **レスポンス形式の更新**
```python
{
    "success": True,
    "filename": "original_file.pdf",
    "file_uuid": "a1b2c3d4-e5f6-...",
    "s3_urls": {
        "original_file": "https://...",  # 署名付きURL
        "markdown_file": "https://..."   # 署名付きURL
    },
    "markdown": "...",  # 変換されたマークダウン内容
    "length": 1234
}
```

### 6. エラーハンドリング

#### 考慮すべきエラー
- AWS認証エラー
- S3バケットへのアクセス権限エラー
- S3アップロード失敗
- ネットワークエラー

#### 実装方針
- S3アップロード失敗時も変換は成功として返却
- エラーログを記録
- レスポンスにS3保存状態を含める

### 7. テスト計画

#### 必要なテスト
1. S3への正常アップロード
2. S3認証エラー時の処理
3. S3バケット不存在時の処理
4. ファイル名の重複防止確認
5. 大容量ファイルのアップロード

### 8. 実装順序

1. 依存関係のインストール (`pyproject.toml` 更新)
2. 環境変数ファイルの作成 (`.env`, `.env.example`, `.gitignore`)
3. ユーティリティモジュールの実装 (`utils.py`)
4. S3クライアントモジュールの実装 (`s3_client.py`)
5. main.pyの更新
6. 動作テスト
7. エラーハンドリングの改善

### 9. セキュリティ考慮事項

- `.env` ファイルは絶対にGitにコミットしない
- AWS認証情報は環境変数で管理
- S3バケットポリシーの適切な設定
- 署名付きURLの有効期限設定
- アップロードファイルサイズの制限

### 10. 運用考慮事項

- S3ストレージコストの監視
- 古いファイルの自動削除ポリシー設定(S3ライフサイクル)
- ログの記録と監視
- バックアップ戦略

## 完了条件

- [ ] 元のファイルがS3に保存される
- [ ] 変換後のマークダウンがS3に保存される
- [ ] レスポンスにS3 URLが含まれる
- [ ] エラー時も適切にハンドリングされる
- [ ] 環境変数で設定が管理できる
- [ ] ドキュメント(/docs)が更新される
