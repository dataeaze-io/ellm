
from utils.prompt import RAG_TEMPLATE
from flask import jsonify
import math
import fitz
from command.command import DZCommand

class DZSearchCommand(DZCommand):

    def run(self, **kwargs):
        question = kwargs["user_input"]
        generator = kwargs["generator"]
        session = kwargs["session"]
        retriever = kwargs["retriever"]
        domain = kwargs["domain"]
        cfg = kwargs["cfg"]
        if question == '/search':
            session['mode'] = 'search'
            a = jsonify({"asstresponse": 'You are in Search mode.'})
            return a
        citation = self.get_citation(question, domain, retriever, cfg)
        context = ""
        for i in citation[0]:
            context = context+i
        user_input = RAG_TEMPLATE.format(context=context, question=question)
        response=generator.generate_response(user_input)
        session['history'] = [(question, response)]
        print(session["history"], flush=True)
        # assistant_response=self.response_jsonify([response,citation[1],citation[2],citation[3],citation[4]])
        assistant_response=self.response_jsonify([response])
        return(assistant_response)
            
    
    def response_jsonify(self, assistant_response):
        a = jsonify({
                    "asstresponse": assistant_response[0],
                    # "pdf_link": assistant_response[2],
                    # "pdf_name": assistant_response[4],
                    # "page_num": assistant_response[3],
                    # "distance": assistant_response[1],
                    })
        return a


    def get_citation(self, user_input, domain, retriever, cfg):
        vector_db = domain.get_vector_db()
        docs_and_scores = retriever.retrieve_chunks(question=user_input, vector_db= vector_db)
        context = []
        distance=[]
        pdf_path = []
        page = []
        pdf_name = []
        pdf_url = []
        for i,D in docs_and_scores:
            i = dict(i)
            context.append(i['page_content'])
        #     distance.append(D)
        #     pdf_path.append(i['metadata']['source'])
        #     pdf_name.append(i['metadata']['file_name'])
        #     page.append(i['metadata']['page'])
        # distance =["{:.0%}".format(1 / math.exp(i)) for i in distance]
        # for i in range(len(context)):
        #     save_path = cfg["SAVE_PATH"]
        #     file_path = self.highlight_chunk(text_instances=context[i], pdf_path=pdf_path[i], save_path=save_path+'/'+pdf_path[i].split('/')[-1], page_number=page[i])
        #     pdf_url.append(f"http://localhost:80/test/{pdf_path[i].split('/')[-1]}#page={page[i]+1}")

        # page = [i + 1 for i in page]
        # return(context, distance, pdf_url,page, pdf_name)
        return context
    
    def highlight_chunk(self, text_instances, pdf_path, save_path, page_number):
        doc = fitz.open(pdf_path)
        page = doc[page_number]
        text_instances = page.search_for(text_instances)
        for inst in text_instances:
            highlight = page.add_highlight_annot(inst)
            highlight.update()
        doc.save(save_path, garbage=4, deflate=True, clean=True)
        return save_path