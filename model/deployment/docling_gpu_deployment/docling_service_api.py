import json
import multiprocessing
import re
import uuid
from io import BytesIO
from pathlib import Path
from typing import Iterable, List, Optional, Union, Dict

import uvicorn
from docling.datamodel.base_models import ConversionStatus, DocumentStream, InputFormat
from docling.datamodel.document import ConversionResult
from docling.datamodel.pipeline_options import (
    AcceleratorDevice,
    AcceleratorOptions,
    EasyOcrOptions,
    PdfPipelineOptions,
)
from docling.datamodel.settings import settings
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import ImageRefMode
from fastapi import BackgroundTasks, FastAPI, UploadFile


class DoclingSectionExtractor:
    def __init__(self, cache_dir: Optional[Union[Path, str]] = None):
        accelerator_options = AcceleratorOptions(
            num_threads=multiprocessing.cpu_count(), device=AcceleratorDevice.CUDA
        )
        ocr_options = EasyOcrOptions()
        pipeline_options = PdfPipelineOptions(ocr_options=ocr_options)
        pipeline_options.accelerator_options = accelerator_options
        pipeline_options.do_ocr = True
        pipeline_options.do_table_structure = True
        pipeline_options.table_structure_options.do_cell_matching = True
        pipeline_options.do_code_enrichment = False
        pipeline_options.do_formula_enrichment = False
        pipeline_options.do_picture_classification = False
        settings.debug.profile_pipeline_timings = True
        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )
        if cache_dir is not None:
            if isinstance(cache_dir, str):
                self.cache_dir = Path(cache_dir)
            else:
                self.cache_dir = cache_dir
        else:
            self.cache_dir = Path("/tmp/doc_service_cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def export_documents(
        self,
        conv_results: Iterable[ConversionResult],
    ):
        doc_dicts = {}
        success_count = 0
        failure_count = 0
        partial_success_count = 0
        for conv_res in conv_results:
            if conv_res.status == ConversionStatus.SUCCESS:
                success_count += 1
                doc_filename = conv_res.input.file.stem
                doc_dicts[doc_filename] = conv_res.document.export_to_dict()
                # self.logger.info(
                #     f"Section extraction done for {conv_res.document.origin.filename}"
                # )
                conv_res.document.save_as_json( self.cache_dir / f"{doc_filename}.json", image_mode=ImageRefMode.PLACEHOLDER)
            elif conv_res.status == ConversionStatus.PARTIAL_SUCCESS:
                # self.logger.warning(
                #     f"Section extraction failed for {conv_res.document.origin.filename}"
                # )
                partial_success_count += 1
            else:
                # self.logger.warning(
                #     f"Section extraction failed for {conv_res.document.origin.filename}"
                # )
                failure_count += 1
        # return success_count, partial_success_count, failure_count
        return doc_dicts
    
    def load_docling_dict_from_cache(self, cache_path: Union[str, Path], name:str):
        if isinstance(cache_path, str):
            cache_path = Path(cache_path)
        file_path = cache_path / Path(f"{Path(name).stem}.json")
        if not file_path.exists():
            return {}
        else:
            print("Loading docling dict from cache: ", file_path)
            with open(file_path,mode = "r") as f:
                docling_dict = json.load(f)
            return docling_dict

    def get_docling_docs(self, paths: Iterable[Union[Path, str]]):
        docling_docs_from_cache = {}
        paths_not_in_cache = []
        for path in paths:
            if isinstance(path, str):
                path = Path(path)
            docling_dict = self.load_docling_dict_from_cache(self.cache_dir, path.name)
            if docling_dict == {}:
                paths_not_in_cache.append(path)
                continue
            docling_docs_from_cache[path.name] = docling_dict
        conv_results = self.converter.convert_all(paths_not_in_cache, raises_on_error=False)
        docling_docs = self.export_documents(conv_results)
        return {**docling_docs, **docling_docs_from_cache}

    def parse_docling_json(self, docling_doc: Dict[str, str]):
        # docling_json = docling_doc.export_to_dict()
        docling_json = docling_doc
        section_header_ids = [
            i["self_ref"]
            for i in docling_json["texts"]
            if i["label"] == "section_header"
        ]
        ids_to_text_mapping = {i["self_ref"]: i for i in docling_json["texts"]}
        section_text_ids = {}
        for ind, section_id in enumerate(section_header_ids):
            section_text_start_id = int(section_id.split("/")[-1]) + 1
            if ind == len(section_header_ids) - 1:
                section_text_end_id = len(ids_to_text_mapping)
            else:
                section_text_end_id = int(section_header_ids[ind + 1].split("/")[-1])
            if section_text_end_id <= section_text_start_id:
                section_text_ids[section_id] = []
            else:
                section_text_ids[section_id] = [
                    f"#/texts/{i}"
                    for i in range(section_text_start_id, section_text_end_id)
                ]
        sections_list = []
        for section_ind, (section_id, text_ids) in enumerate(section_text_ids.items()):
            section_texts = []
            section_header = ids_to_text_mapping[section_id]["text"]
            for text_id in text_ids:
                text_info = ids_to_text_mapping.get(text_id, None)
                if text_info is not None:
                    if text_info["label"] in ["list_item", "text"]:
                        text = text_info["text"]
                        section_texts.append(text)
            sections_list.append(
                {"chapter_name": section_header, "text": "\n".join(section_texts)}
            )
        return sections_list

    def extract_page_texts(self, document_streams: Iterable[Union[Path, str]],):
        docling_docs = self.get_docling_docs(paths=document_streams)
        page_texts = {}
        for name, docling_doc in docling_docs.items():
            page_text = self.get_page_texts(docling_doc)
            page_texts[name] = page_text
        return page_texts

    def get_page_texts(self, docling_dict: Dict[str, str]):
        page_texts = []
        total_pages = len(docling_dict["pages"])
        for ind in range(total_pages):
            page_text =[i for i in docling_dict["texts"] if i['prov'][0]['page_no'] == ind + 1]
            page_text = [i['text'] for i in page_text]
            page_text = "\n".join(page_text)
            page_texts.append(dict(text = self.clean_unicode(page_text), idx = ind + 1))
        return page_texts

    def extract_sections(
        self,
        document_streams: Iterable[Union[Path, str]],
        task_id: Optional[str] = None,
    ):
        # name_document_mapping = { document.name: document for document in document_streams }
        docling_docs = self.get_docling_docs(paths=document_streams)
        # self.logger.info(
        #     f"Done Extracting sections for {len(documents)} documents with task_id {task_id}"
        # )

        all_sections = {}
        for _, docling_doc in docling_docs.items():
            sections_list = self.parse_docling_json(docling_doc)
            # doc_filename = docling_doc.origin.filename
            doc_filename = docling_doc["name"]
            # self.logger.info(
            #     f"Ingesting {len(sections_list)} sections for {doc_filename} with task_id {task_id}"
            # )
            sections = []
            for ind, section in enumerate(sections_list):
                if section["text"] != "":
                    section_dict = dict(chapter_name=section["chapter_name"], text=self.clean_unicode(section["text"]))
                    sections.append(section_dict)
            all_sections[doc_filename] = sections
        return all_sections
    
    def clean_unicode(self, text: str) -> str:
        """
        Cleans unwanted Unicode characters, LaTeX-style formatting, and encoding issues.
        """
        # Remove non-ASCII characters
        text = re.sub(r"[^\x00-\x7F]+", "", text)

        # Replace problematic LaTeX patterns
        text = re.sub(r"\$(\d+)\^\{\\mathrm\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\$(\d+)\^\{\\mathtt\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\\cdot", "·", text)
        text = re.sub(r"(\d+)\{\}(\d+)~\\mathsf\{pm\}", r"\1:\2 PM", text)

        # Replace common problematic escape sequences
        replacements = {
            r"\$\&\$": "&",
            r'\\"': '"',
            r"\\\)": ")",
            r"\\\(": "(",
            r"\\n": " ",
            r"\\t": " ",
            r"\\\\": "",
            r"\\": "",
        }

        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text)

        # Attempt to fix JSON-like structures
        text = re.sub(r"(\w+):", r'"\1":', text)  # Add quotes around keys
        text = re.sub(r",\s*}", "}", text)  # Remove trailing commas in objects
        text = re.sub(r",\s*]", "]", text)  # Remove trailing commas in arrays

        # Remove excess whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text


app = FastAPI()
section_extractor = DoclingSectionExtractor()
TASKS = {}


# TODO Remove the DocumentStream dependancy from this method
def process_section_extraction(
    task_id: str, pdf_paths: Iterable[Union[Path, str, DocumentStream]]
):
    try:
        result = section_extractor.extract_sections(document_streams=pdf_paths)
        TASKS[task_id] = {"status": "completed", "result": result}
    except Exception as e:
        TASKS[task_id] = {"status": "error", "message": str(e)}

def process_page_extraction( task_id: str, pdf_paths: Iterable[Union[Path, str, DocumentStream]]):
    try:
        result = section_extractor.extract_page_texts(document_streams=pdf_paths)
        TASKS[task_id] = {"status": "completed", "result": result}
    except Exception as e:
        TASKS[task_id] = {"status": "error", "message": str(e)}

# TODO Add support for other file types
def is_supported_file(file: UploadFile) -> bool:
    pass


@app.post("/extract-sections/")
async def process_docs(files: List[UploadFile], background_tasks: BackgroundTasks):
    doc_streams = []
    for file in files:
        fname = file.filename
        content = await file.read()
        ds = DocumentStream(name=fname, stream=BytesIO(content))
        doc_streams.append(ds)
    try:
        task_id = str(uuid.uuid4())
        background_tasks.add_task(process_section_extraction, task_id, doc_streams)
        return {"task_id": task_id, "status": "processing"}
    except Exception as e:
        return {"error": f"Error processing PDF: {str(e)}"}


@app.post("/extract-pages/")
async def process_pages(files: List[UploadFile], background_tasks: BackgroundTasks):
    doc_streams = []
    for file in files:
        fname = file.filename
        content = await file.read()
        ds = DocumentStream(name=fname, stream=BytesIO(content))
        doc_streams.append(ds)
    try:
        task_id = str(uuid.uuid4())
        background_tasks.add_task(process_page_extraction, task_id, doc_streams)
        return {"task_id": task_id, "status": "processing"}
    except Exception as e:
        return {"error": f"Error processing PDF: {str(e)}"}

@app.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    if task_id not in TASKS:
        return {"error": "Task not found"}
    return TASKS[task_id]


if __name__ == "__main__":
    uvicorn.run("docling_service_api:app", host="0.0.0.0", port=5001, workers=2)