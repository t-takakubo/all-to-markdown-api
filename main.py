from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from markitdown import MarkItDown
import tempfile
import os
import logging
from typing import Optional

from app.config import get_settings
from app.services import S3Service
from app.services.s3_service import S3ServiceError
from app.utils import generate_unique_filename, generate_markdown_filename
from app.utils.file_utils import get_content_type

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize settings
settings = get_settings()

# Initialize S3 service (if configured)
s3_service: Optional[S3Service] = None
if settings.s3_enabled:
    try:
        s3_service = S3Service(settings)
        logger.info("S3 service initialized successfully")
    except S3ServiceError as e:
        logger.warning(f"S3 service initialization failed: {str(e)}")
        logger.warning("Application will continue without S3 storage")
else:
    logger.warning("S3 is not configured. Files will not be stored persistently.")

app = FastAPI(
    title="PDF to Markdown API",
    description="PDFやその他のドキュメントをMarkdownに変換するAPI",
    version="1.0.0"
)

@app.get("/")
def read_root():
    return {
        "message": "PDF to Markdown API",
        "endpoints": {
            "/convert": "POST - ファイルをMarkdownに変換",
            "/docs": "APIドキュメント"
        }
    }

@app.post("/convert")
async def convert_to_markdown(file: UploadFile = File(...)):
    """
    アップロードされたファイルをMarkdownに変換

    処理フロー:
    1. ファイル受信
    2. 一時ファイルに保存
    3. 元のファイルをS3にアップロード（設定されている場合）
    4. MarkItDownで変換
    5. 変換後のマークダウンをS3にアップロード（設定されている場合）
    6. 一時ファイル削除
    7. レスポンス返却（S3 URLを含む）

    対応形式: PDF, DOCX, PPTX, XLSX, 画像など
    """
    tmp_path = None
    s3_urls = {}
    s3_storage_success = False

    try:
        # ファイルの拡張子を取得
        file_extension = os.path.splitext(file.filename)[1]

        # ファイル内容を読み込み
        content = await file.read()

        # ユニークなファイル名を生成
        unique_filename, file_uuid = generate_unique_filename(file.filename)

        # 一時ファイルに保存
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        logger.info(f"Processing file: {file.filename} (UUID: {file_uuid})")

        # S3に元のファイルをアップロード（設定されている場合）
        if s3_service:
            try:
                content_type = get_content_type(file.filename)
                original_object_key = s3_service.upload_original_file(
                    content, unique_filename, content_type
                )
                original_url = s3_service.generate_presigned_url(original_object_key)
                s3_urls["original_file"] = original_url
                logger.info(f"Original file uploaded to S3: {original_object_key}")
            except S3ServiceError as e:
                logger.error(f"Failed to upload original file to S3: {str(e)}")

        # MarkItDownで変換
        md = MarkItDown()
        result = md.convert(tmp_path)
        markdown_content = result.text_content

        logger.info(f"Conversion completed. Markdown length: {len(markdown_content)}")

        # S3に変換後のマークダウンをアップロード（設定されている場合）
        if s3_service:
            try:
                markdown_filename = generate_markdown_filename(file.filename, file_uuid)
                markdown_object_key = s3_service.upload_markdown_file(
                    markdown_content, markdown_filename
                )
                markdown_url = s3_service.generate_presigned_url(markdown_object_key)
                s3_urls["markdown_file"] = markdown_url
                s3_storage_success = True
                logger.info(f"Markdown file uploaded to S3: {markdown_object_key}")
            except S3ServiceError as e:
                logger.error(f"Failed to upload markdown file to S3: {str(e)}")

        # 一時ファイルを削除
        os.unlink(tmp_path)

        # レスポンスを構築
        response = {
            "success": True,
            "filename": file.filename,
            "file_uuid": file_uuid,
            "markdown": markdown_content,
            "length": len(markdown_content),
            "s3_storage": {
                "enabled": s3_service is not None,
                "success": s3_storage_success,
            }
        }

        # S3 URLが存在する場合は追加
        if s3_urls:
            response["s3_urls"] = s3_urls

        return response

    except HTTPException:
        # HTTPExceptionはそのまま再度発生させる
        raise

    except Exception as e:
        # エラー時も一時ファイルを削除
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

        logger.error(f"Conversion error for file {file.filename}: {str(e)}")

        raise HTTPException(
            status_code=500,
            detail=f"変換エラー: {str(e)}"
        )

@app.get("/health")
def health_check():
    """
    ヘルスチェック

    アプリケーションの稼働状態とS3接続状態を確認
    """
    health_status = {
        "status": "healthy",
        "s3_configured": settings.s3_enabled,
        "s3_service_available": s3_service is not None
    }

    # S3サービスが有効な場合、バケットの存在確認
    if s3_service:
        try:
            bucket_exists = s3_service.check_bucket_exists()
            health_status["s3_bucket_accessible"] = bucket_exists
        except Exception as e:
            logger.error(f"Health check - S3 bucket check failed: {str(e)}")
            health_status["s3_bucket_accessible"] = False

    return health_status