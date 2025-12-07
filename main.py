from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from markitdown import MarkItDown
import tempfile
import os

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
    
    対応形式: PDF, DOCX, PPTX, XLSX, 画像など
    """
    try:
        # ファイルの拡張子を取得
        file_extension = os.path.splitext(file.filename)[1]
        
        # 一時ファイルに保存
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # MarkItDownで変換
        md = MarkItDown()
        result = md.convert(tmp_path)
        
        # 一時ファイルを削除
        os.unlink(tmp_path)
        
        return {
            "success": True,
            "filename": file.filename,
            "markdown": result.text_content,
            "length": len(result.text_content)
        }
    
    except Exception as e:
        # エラー時も一時ファイルを削除
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        
        raise HTTPException(
            status_code=500,
            detail=f"変換エラー: {str(e)}"
        )

@app.get("/health")
def health_check():
    """ヘルスチェック"""
    return {"status": "healthy"}