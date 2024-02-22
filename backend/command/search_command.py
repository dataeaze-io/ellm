
from utils.prompt import RAG_TEMPLATE
from flask import jsonify
import math
import fitz
import os
from command.command import DZCommand

class DZSearchCommand(DZCommand):

    def run(self, **kwargs):
        question = kwargs["user_input"]
        generator = kwargs["generator"]
        session = kwargs["session"]
        retriever = kwargs["retriever"]
        # domain = kwargs["domain"]
        cfg = kwargs["cfg"]
        if question == '/search':
            session['mode'] = 'search'
            response = jsonify({"asstresponse": 'You are in Search mode.'})
            return response
        citation = self.get_citation(question, retriever, cfg)
        # context = ""
        # for i in citation[0]:
        #     context = context+i
        user_input = RAG_TEMPLATE.format(context=citation[0], question=question)
        response=generator.generate_response(user_input)
        session['history'] = [(question, response)]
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
    
    
    def get_citation(self, user_input, retriever, cfg):
        with open(cfg.DOC_LINKS, mode="r") as f:
            doc_links = f.readlines()[1:-2]
            doc_links = [eval(eval(i)[0]) for i in doc_links]
        pdf_folder_path = cfg.PDF_PATH

        ret_res = retriever.retrieve(user_input)
        distance = ["{:.0%}".format(1 / math.exp(i)) for i in ret_res[1][0]]
        ret_response = [dict(i) for i in ret_res[0]]

        texts = [i["page_content"] for i in ret_response]
        context = "\n".join(texts)
        page_nums = [
            i["metadata"]["page_num"] + 1 for i in ret_response
        ]
        doc_names_temp = [
            i["metadata"]["doc_name"] for i in ret_response
        ]
        doc_paths = [
            os.path.join(pdf_folder_path, i + ".pdf") for i in doc_names_temp
        ]
        print("doc_paths", doc_paths)
        doc_names = [
        doc_links[int(i)]["doc_name"] for i in doc_names_temp
        ]
        print("doc_name !!!!!!!!!!!",doc_names, flush=True)
        save_path = cfg["SAVE_PATH"]
        pdf_url = []
        for i in range(len(doc_paths)):
            # save_path = cfg["SAVE_PATH"]
            file_path = self.highlight_chunk(text_instances=texts[i], pdf_path=doc_paths[i], save_path=save_path+'/'+doc_paths[i].split('/')[-1], page_number=page_nums[i])
            pdf_url.append(f"{cfg.DOCUMENTS_URL}/{doc_names_temp[i].split('/')[-1]}.pdf#page={page_nums[i]+1}")
        # vector_db = domain.get_vector_db()
        # docs_and_scores = retriever.retrieve_chunks(question=user_input, vector_db= vector_db)
        # context = []
        # distance=[]
        # pdf_path = []
        # page = []
        # pdf_name = []
        # pdf_url = []
        # for i,D in docs_and_scores:
        #     i = dict(i)
        #     context.append(i['page_content'])
        #     distance.append(D)
        #     pdf_path.append(i['metadata']['source'])
        #     pdf_name.append(i['metadata']['file_name'])
        #     page.append(i['metadata']['page'])
        # distance =["{:.0%}".format(1 / math.exp(i)) for i in distance]
        # for i in range(len(context)):
        #     save_path = cfg["SAVE_PATH"]
        #     file_path = self.highlight_chunk(text_instances=context[i], pdf_path=pdf_path[i], save_path=save_path+'/'+pdf_path[i].split('/')[-1], page_number=page[i])
        #     pdf_url.append(f"{cfg.DOCUMENTS_URL}/{pdf_path[i].split('/')[-1]}#page={page[i]+1}")

        # page = [i + 1 for i in page]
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
        return save_path