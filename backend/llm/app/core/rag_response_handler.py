from app.core.rag_manager import RAGManager
import app.config.config as cfg
import os
import fitz
import shutil

import math
class RAGResponseHandler:

    @classmethod
    def create_reference_citations(cls, retrieve):
        context = []
        distance=[]
        pdf_path = []
        page = []
        pdf_name = []
        pdf_url = []
        for i,D in retrieve:
            i = dict(i)
            context.append(i['page_content'])
            distance.append(D)
            pdf_path.append(i['metadata']['source'])
            pdf_name.append(i['metadata']['file_name'])
            page.append(i['metadata']['page'])
        distance =["{:.0%}".format(1 / math.exp(i)) for i in distance]
        save_path = cfg.SAVE_PATH

        for i in range(len(context)):
            pdf_url.append(RAGResponseHandler.highlight_chunk(context[i],pdf_path[i],save_path+'/'+pdf_path[i].split('/')[-1],page[i]))
            # pdf_url.append('')
        page = [i + 1 for i in page]

        return(context, distance, pdf_url,page, pdf_name)

    
    @classmethod
    def highlight_chunk(cls, text, pdf_path, save_path, page_number):
        # print(text)
        print(pdf_path)
        print('&&&&&&&&&&&&&&', save_path)
        print(page_number)
        shutil.copy2(pdf_path, save_path)
        os.chmod(save_path, 0o644)
        # if os.path.exists(save_path):
        #     print("In save PATH!!!!!!!!!")
        #     doc = fitz.open(save_path)
        #     page = doc[page_number]
        #     text_instances = page.search_for(text)
        #     for inst in text_instances:
        #         highlight = page.add_highlight_annot(inst)
        #         highlight.update()
        #     doc.save(save_path, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)
        # else:
        #     print("Save path not exsts")
        #     doc = fitz.open(pdf_path)
        #     page = doc[page_number]
        #     text_instances = page.search_for(text)
        #     for inst in text_instances:
        #         highlight = page.add_highlight_annot(inst)
        #         highlight.update()
        #     doc.save(save_path, garbage=4, deflate=True, clean=True)

        pdf_url = f"http://localhost:80/test/{pdf_path.split('/')[-1]}#page={page_number+1}"
        return pdf_url
    
    

