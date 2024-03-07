from flask import jsonify
import math
import fitz
import os
from backend.core.command import DZCommand

class Search(DZCommand):
    """
    Represents a search command class.

    This class inherits from DZCommand and provides functionality to search for relevant documents and retrieve citations.

    Attributes:
        None

    Methods:
        run: Executes the search command.
        response_jsonify: Formats the response data into JSON format.
        get_citation: Retrieves citation information for the search results.
        highlight_chunk: Highlights the relevant text chunk in the PDF document.
    """

    def run(self, **kwargs):
        """
        Executes the search command.

        Retrieves user input, session data, and configuration settings.
        Performs a search based on the user input using the RAG model.
        Retrieves citation information for the search results and formats the response.

        Args:
            **kwargs (dict): Keyword arguments containing user input, session data, RAG model, and configuration settings.

        Returns:
            JSON response: A JSON formatted response containing search results and citation information.
        """
        try:
            question = kwargs["user_input"]
            session = kwargs["session"]
            rag = kwargs['rag']
            cfg = kwargs["cfg"]
            meter = kwargs['meter']
            text_db = kwargs['text_db']

            if question == '/search':
                session['mode'] = 'search'
                response = jsonify({"asstresponse": 'You are in Search mode.'})
                return response

            retrieve_no_chunks = cfg['VECTOR']['RETRIEVE_NO_CHUNKS']
            docs, response = rag.search_response(question=question,RETRIEVE_NO_CHUNKS = retrieve_no_chunks)
            username= session.get('profile', {}).get('email')
            meter(question, response, username)
            session['history'] = [(question, response)]

            citation = self.get_citation(docs,cfg=cfg, text_db= text_db)
            print(session["history"], flush=True)
            assistant_response=self.response_jsonify([response,citation[1],citation[2],citation[3],citation[4]])
            return(assistant_response)
        except KeyError as e:
            return jsonify({"error": f"KeyError: {e}"})
        except Exception as e:
            return jsonify({"error": f"An error occurred: {e}"})
            
    
    def response_jsonify(self, assistant_response):
        """
        Formats the response data into JSON format.

        Args:
            assistant_response (list): A list containing response, distance, PDF link, page number, and PDF name.

        Returns:
            JSON response: A JSON formatted response containing search results and citation information.
        """
        try:
            response = jsonify({
                        "asstresponse": assistant_response[0],
                        "pdf_link": assistant_response[2],
                        "pdf_name": assistant_response[4],
                        "page_num": assistant_response[3],
                        "distance": assistant_response[1],
                        })
            return response
        except Exception as e:
            return jsonify({"error": f"An error occurred while formatting response: {e}"})
    
    
    def get_citation(self, docs,cfg, text_db):
        """
        Retrieves citation information for the search results.

        Args:
            docs (list): A list of search results.
            cfg (dict): Configuration settings.

        Returns:
            tuple: A tuple containing context, distance, PDF URL, page numbers, and document names.
        """
        try:
            chunk_ids = [i[0].metadata['id'] for i in docs]
            page_ids = [text_db.get_parent(id = i)['parent_id'] for i in chunk_ids]
            doc_ids = [text_db.get_parent(i)['parent_id'] for i in page_ids]
            page_meta = [text_db.get_metadata(i) for i in page_ids]
            doc_meta = [text_db.get_metadata(i) for i in doc_ids]
            page_nums = [i['meta'].get('page', "") for i in page_meta]
            pdf_url = [i['meta'].get('link', "") for i in doc_meta]
            doc_names = [i['meta'].get("subject", "") for i in doc_meta]
            distance = [i['meta'].get("date", "") for i in doc_meta]
            context = ""
            # pdf_folder_path = cfg['DATA']['PDF_PATH']
            # doc_links = cfg['DATA']['DOC_LINKS']
            # doc_url = cfg['DATA']['DOCUMENTS_URL']
            # save_path = cfg["DATA"]["TMP_SAVE_PATH"]

            # with open(doc_links, mode="r") as f:
            #     doc_links = f.readlines()[1:-2]
            #     doc_links = [eval(eval(i)[0]) for i in doc_links]

            # ret_res= docs

            # distance = ["{:.0%}".format(1 / math.exp(i[1])) for i in ret_res]
            # ret_response = [dict(i[0]) for i in ret_res]
            # texts = [i["page_content"] for i in ret_response]
            # context = "\n".join(texts)
            # page_nums = [i["metadata"]["page"] + 1 for i in ret_response]
            # doc_names_temp = [os.path.splitext(os.path.basename(i["metadata"]["source"]))[0] for i in ret_response]
            # doc_paths = [os.path.join(pdf_folder_path, i + ".pdf") for i in doc_names_temp]
            # doc_names = [doc_links[int(i)]["doc_name"] for i in doc_names_temp]

            # pdf_url = []
            # for i in range(len(doc_paths)):
            #     self.highlight_chunk(text_instances=texts[i], pdf_path=doc_paths[i], save_path=save_path+'/'+doc_paths[i].split('/')[-1], page_number=page_nums[i])
            #     pdf_url.append(f"{doc_url}/{doc_names_temp[i].split('/')[-1]}.pdf#page={page_nums[i]+1}")
            return(context, distance, pdf_url,page_nums, doc_names)
        except Exception as e:
            print(e)
            return ("", [], [], [], [])


    def highlight_chunk(self, text_instances, pdf_path, save_path, page_number):
        """
        Highlights the relevant text chunk in the PDF document.

        Args:
            text_instances (str): The relevant text chunk.
            pdf_path (str): The path to the PDF document.
            save_path (str): The path to save the highlighted PDF document.
            page_number (int): The page number where the text chunk is located.
        """
        try:
            doc = fitz.open(pdf_path)
            page = doc[page_number]
            text_instances = page.search_for(text_instances)
            for inst in text_instances:
                highlight = page.add_highlight_annot(inst)
                highlight.update()
            doc.save(save_path, garbage=4, deflate=True, clean=True)
        except Exception as e:
            print(f"Error while highlighting chunk: {e}")
