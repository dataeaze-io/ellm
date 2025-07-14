import json
import runpod
from pathlib import Path
import time  
import base64
import os
import magic
from paddleocr import PPStructureV3

ocr = PPStructureV3(
    paddlex_config = "pp_structure_pipeline.yaml",
    device = "gpu"
    ) 

def handler(event):
    base_64_data = event['input']['file_data']
    filename = event['input'].get('filename', 'temp.pdf')
    file_bytes = base64.b64decode(base_64_data)
    mime_type = magic.from_buffer(file_bytes, mime=True)
    if mime_type == "application/pdf":
        suffix = ".pdf"
    elif mime_type == "image/jpeg":
        suffix = ".jpg"
    elif mime_type == "image/png":
        suffix = ".png"
    else:
        return {"error": f"Unsupported file type {mime_type}"}
    tmp_file_path = Path(filename + suffix)
    tmp_file_path.write_bytes(file_bytes)
    try:
        start_time = time.perf_counter()
        result = ocr.predict(str(tmp_file_path))
        end_time = time.perf_counter()
        print(f"Time taken: {end_time - start_time} seconds")
        output = {}
        for page,res in enumerate(result):
            output[f"{page+1}"] = res.json['res']
            # res.print()
            # res.save_to_json("output")
    except Exception as e:
        return {"error": f"{e}"}
    finally:
        os.unlink(tmp_file_path)
        with open("runpod_output1.json", "w") as f:
            f.write(json.dumps(output, indent = 2))
        return output

if __name__ == '__main__':
    runpod.serverless.start({'handler': handler })