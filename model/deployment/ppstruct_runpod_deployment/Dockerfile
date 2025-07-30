FROM paddlepaddle/paddle:3.0.0-gpu-cuda12.6-cudnn9.5-trt10.5

WORKDIR /paddle

COPY official_models/ official_models/
COPY pp_structure_pipeline.yaml pp_structure_pipeline.yaml
COPY rp_handler.py rp_handler.py

RUN pip install paddleocr=="3.0.0" --ignore-installed PyYAML
RUN pip install --upgrade numpy
RUN pip install numpy==1.24.4
RUN pip install runpod
RUN pip install python-magic

CMD ["python3", "-u", "ppstruct_handler.py"]