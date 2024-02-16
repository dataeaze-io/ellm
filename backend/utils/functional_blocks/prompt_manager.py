import fitz


class DZPromptManager:

    def highlight_chunk(self, text_instances, pdf_path, save_path, page_number):
        doc = fitz.open(pdf_path)
        page = doc[page_number]
        text_instances = page.search_for(text_instances)
        for inst in text_instances:
            highlight = page.add_highlight_annot(inst)
            highlight.update()
        doc.save(save_path, garbage=4, deflate=True, clean=True)
        return save_path

