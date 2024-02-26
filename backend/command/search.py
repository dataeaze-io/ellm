
from utils.prompt import RAG_TEMPLATE
from flask import jsonify
import math
import fitz
import os
from command.command import DZCommand

class Search(DZCommand):

    def run(self, **kwargs):
        question = kwargs["user_input"]
        session = kwargs["session"]
        rag = kwargs['rag']
        # vector_db = kwargs["vector_db"]
        # domain = kwargs["domain"]
        cfg = kwargs["cfg"]
        if question == '/search':
            session['mode'] = 'search'
            response = jsonify({"asstresponse": 'You are in Search mode.'})
            return response
        
        
        # citation = self.get_citation(question, vector_db, cfg)
        # context = ""
        # for i in citation[0]:
        #     context = context+i
        
        retrieve_no_chunks = cfg['VECTOR']['RETRIEVE_NO_CHUNKS']
        docs, response = rag.search_response(question=question,RETRIEVE_NO_CHUNKS = retrieve_no_chunks)
        session['history'] = [(question, response)]
        
        citation = self.get_citation(docs,cfg=cfg)
        
        # user_input = RAG_TEMPLATE.format(context=citation[0], question=question)
        # response=generator.generate_response(user_input)
        
        print(session["history"], flush=True)
        assistant_response=self.response_jsonify([response,citation[1],citation[2],citation[3],citation[4]])
        return(assistant_response)
            
    
    def response_jsonify(self, assistant_response):
        response = jsonify({
                    "asstresponse": assistant_response[0],
                    "pdf_link": assistant_response[2],
                    "pdf_name": assistant_response[4],
                    "page_num": assistant_response[3],
                    "distance": assistant_response[1],
                    })
        return response
    
    
    def get_citation(self, docs,cfg):
        
        pdf_folder_path = cfg['DATA']['PDF_PATH']
        doc_links = cfg['DATA']['DOC_LINKS']
        doc_url = cfg['DATA']['DOCUMENTS_URL']
        save_path = cfg["DATA"]["TMP_SAVE_PATH"]
        
        with open(doc_links, mode="r") as f:
            doc_links = f.readlines()[1:-2]
            doc_links = [eval(eval(i)[0]) for i in doc_links]
               
        ret_res= docs
        
        distance = ["{:.0%}".format(1 / math.exp(i[1])) for i in ret_res]
        ret_response = [dict(i[0]) for i in ret_res]
        texts = [i["page_content"] for i in ret_response]
        context = "\n".join(texts)
        page_nums = [i["metadata"]["page"] + 1 for i in ret_response]
        doc_names_temp = [os.path.splitext(os.path.basename(i["metadata"]["source"]))[0] for i in ret_response]
        doc_paths = [os.path.join(pdf_folder_path, i + ".pdf") for i in doc_names_temp]
        doc_names = [doc_links[int(i)]["doc_name"] for i in doc_names_temp]
        
        pdf_url = []
        for i in range(len(doc_paths)):
            # save_path = cfg["SAVE_PATH"]
            self.highlight_chunk(text_instances=texts[i], pdf_path=doc_paths[i], save_path=save_path+'/'+doc_paths[i].split('/')[-1], page_number=page_nums[i])
            pdf_url.append(f"{doc_url}/{doc_names_temp[i].split('/')[-1]}.pdf#page={page_nums[i]+1}")
        return(context, distance, pdf_url,page_nums, doc_names)


    def highlight_chunk(self, text_instances, pdf_path, save_path, page_number):
        print("############",text_instances, page_number)
        print("Save path",pdf_path)
        doc = fitz.open(pdf_path)
        page = doc[page_number]
        text_instances = page.search_for(text_instances)
        for inst in text_instances:
            highlight = page.add_highlight_annot(inst)
            highlight.update()
        doc.save(save_path, garbage=4, deflate=True, clean=True)
