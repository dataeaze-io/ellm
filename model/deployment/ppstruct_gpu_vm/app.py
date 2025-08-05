from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import json
import base64
import os
import time
import magic
from pathlib import Path
from paddleocr import PPStructureV3
import tempfile
from typing import Dict, Any
import uvicorn

# Initialize the OCR model
ocr = PPStructureV3(
    paddlex_config="pp_structure_pipeline.yaml",
    device="gpu"
)

app = FastAPI(title="PPStructureV3 API", version="1.0.0")

@app.get("/")
async def root():
    return {"message": "PPStructureV3 API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/process-document")
async def process_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Process uploaded document (PDF, JPG, PNG) using PPStructureV3
    """
    try:
        # Read file content
        file_content = await file.read()
        
        # Determine MIME type
        mime_type = magic.from_buffer(file_content, mime=True)
        
        # Validate file type
        if mime_type == "application/pdf":
            suffix = ".pdf"
        elif mime_type == "image/jpeg":
            suffix = ".jpg"
        elif mime_type == "image/png":
            suffix = ".png"
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {mime_type}"
            )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_file:
            tmp_file.write(file_content)
            tmp_file_path = tmp_file.name
        
        try:
            # Process with OCR
            start_time = time.perf_counter()
            result = ocr.predict(tmp_file_path)
            end_time = time.perf_counter()
            
            processing_time = end_time - start_time
            print(f"Processing time: {processing_time:.2f} seconds")
            
            # Format output
            output = {}
            for page, res in enumerate(result):
                output[f"{page+1}"] = res.json['res']
            
            # Optional: Save results to file for debugging
            with open("fastapi_output.json", "w") as f:
                json.dump(output, f, indent=2)
            
            return {
                "status": "success",
                "processing_time": processing_time,
                "filename": file.filename,
                "mime_type": mime_type,
                "results": output
            }
            
        finally:
            # Clean up temporary file
            os.unlink(tmp_file_path)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.post("/process-base64")
async def process_base64(request: dict) -> Dict[str, Any]:
    """
    Process base64 encoded document (for backward compatibility)
    Expected format: {"file_data": "base64_string", "filename": "optional_filename"}
    """
    try:
        if "file_data" not in request:
            raise HTTPException(status_code=400, detail="file_data is required")
        
        base64_data = request["file_data"]
        filename = request.get("filename", "temp_file")
        
        # Decode base64
        try:
            file_bytes = base64.b64decode(base64_data)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid base64 data: {str(e)}")
        
        # Determine MIME type
        mime_type = magic.from_buffer(file_bytes, mime=True)
        
        if mime_type == "application/pdf":
            suffix = ".pdf"
        elif mime_type == "image/jpeg":
            suffix = ".jpg"
        elif mime_type == "image/png":
            suffix = ".png"
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {mime_type}"
            )
        
        # Create temporary file
        tmp_file_path = Path(f"{filename}{suffix}")
        tmp_file_path.write_bytes(file_bytes)
        
        try:
            start_time = time.perf_counter()
            result = ocr.predict(str(tmp_file_path))
            end_time = time.perf_counter()
            
            processing_time = end_time - start_time
            print(f"Processing time: {processing_time:.2f} seconds")
            
            output = {}
            for page, res in enumerate(result):
                output[f"{page+1}"] = res.json['res']
            
            return {
                "status": "success",
                "processing_time": processing_time,
                "filename": filename,
                "mime_type": mime_type,
                "results": output
            }
            
        finally:
            os.unlink(tmp_file_path)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
