import multiprocessing
from io import BytesIO
from pathlib import Path
from typing import Iterable, Optional, Union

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
from docling_core.types.doc import DoclingDocument

from database_service.core import Database
from database_service.models import Document, Section
from document_service.core import SectionExtractorInterface
from logger_service.core import Logger


class DoclingSectionExtractor(SectionExtractorInterface):
    def __init__(self, database: Database, logger=Logger, **kwargs):
        accelerator_options = AcceleratorOptions(
            num_threads=multiprocessing.cpu_count(), device=AcceleratorDevice.CUDA
        )
        ocr_options = EasyOcrOptions(use_gpu=True)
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
        self.database = database
        self.logger = logger

    def export_documents(
        self,
        conv_results: Iterable[ConversionResult],
        output_dir: Path,
    ):
        output_dir.mkdir(parents=True, exist_ok=True)
        doc_dicts = {}
        success_count = 0
        failure_count = 0
        partial_success_count = 0
        for conv_res in conv_results:
            if conv_res.status == ConversionStatus.SUCCESS:
                success_count += 1
                doc_filename = conv_res.input.file.stem
                doc_dicts[doc_filename] = conv_res.document
                self.logger.info(
                    f"Section extraction done for {conv_res.document.origin.filename}"
                )
                # conv_res.document.save_as_json( output_dir / f"{doc_filename}.json", image_mode=ImageRefMode.PLACEHOLDER,)
            elif conv_res.status == ConversionStatus.PARTIAL_SUCCESS:
                self.logger.warning(
                    f"Section extraction failed for {conv_res.document.origin.filename}"
                )
                partial_success_count += 1
            else:
                self.logger.warning(
                    f"Section extraction failed for {conv_res.document.origin.filename}"
                )
                failure_count += 1
        # return success_count, partial_success_count, failure_count
        return doc_dicts

    def get_docling_docs(self, paths: Iterable[Union[Path, str, Document]]):
        conv_results = self.converter.convert_all(paths, raises_on_error=False)
        docling_docs = self.export_documents(conv_results, output_dir=Path("scratch"))
        return docling_docs

    def parse_docling_json(self, docling_doc: DoclingDocument):
        docling_json = docling_doc.export_to_dict()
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

    def extract_sections(
        self,
        pdf_paths: Iterable[Union[Path, str, Document]],
        task_id: Optional[str] = None,
    ) -> Iterable[Section]:
        # If pdf_paths is provided, extract documents from paths
        if pdf_paths and not isinstance(pdf_paths[0], Document):
            # Process files that were passed directly
            documents = []
            for path in pdf_paths:
                # Convert to documents
                pass
        else:
            # Get documents from database using task_id
            documents = self.database.get_documents(task_id)

        name_document_mapping = {document.name: document for document in documents}
        document_streams = [
            DocumentStream(
                id=document.id, name=document.name, stream=BytesIO(document.content)
            )
            for document in documents
        ]
        self.logger.info(
            f"Extracting sections for {len(documents)} documents with task_id {task_id}"
        )
        docling_docs = self.get_docling_docs(paths=document_streams)
        self.logger.info(
            f"Done Extracting sections for {len(documents)} documents with task_id {task_id}"
        )

        all_sections = []
        for _, docling_doc in docling_docs.items():
            doc_sections = []
            sections_list = self.parse_docling_json(docling_doc)
            doc_filename = docling_doc.origin.filename
            self.logger.info(
                f"Ingesting {len(sections_list)} sections for {doc_filename} with task_id {task_id}"
            )
            document = name_document_mapping[doc_filename]
            for ind, section in enumerate(sections_list):
                section_model = Section(
                    id=ind,
                    doc_id=document.id,
                    name=section["chapter_name"],
                    text=section["text"],
                )
                doc_sections.append(section_model)
                all_sections.append(section_model)
            self.database.save_sections(doc_sections)
            self.logger.info(
                f"Done ingesting {len(sections_list)} sections for {doc_filename} with task_id {task_id}"
            )
        return all_sections