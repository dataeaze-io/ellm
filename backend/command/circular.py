"""Module for Circular command functionality."""


from datetime import datetime
from typing import Mapping, Optional, Sequence
import json

from flask import jsonify

from backend.core.command import DZCommand


class Circular(DZCommand):
    """Represent a references command class.

    This class inherits from DZCommand and provides
    functionality to retrieve and format reference information.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the references command.

    """

    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format the datetime object into the desired format
            return date_obj.strftime("%d-%-m-%Y")
        except Exception:
            return date_str

    def run(self: "Circular", context_document: Optional[str] = None, context_date: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        try:
            # pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
            self.text_db = kwargs["text_db"]
            # self.cfg = kwargs["cfg"]
            self.session = kwargs["session"]
            domain = self.cfg["DOMAIN"]
            # self.vector_db = kwargs['vector_db']
            self.embedding_model = kwargs["embedding_model"]
            user_input = kwargs.get("user_input", None)
            if user_input and len(user_input) > 1:
                context_document = " ".join(kwargs["user_input"][1:])
                # context_document = user_input[1]
                # if len(user_input) > 2:
                #     context_date = user_input[2].replace(".","-").replace("/","-")
            self.session["qa_context_circular"] = context_document

            context_document = context_document.replace(" ","").strip()
            if context_date is not None:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta, d.regulator FROM docmeta d WHERE d.meta->>'norm_number' = '{context_document}' AND d.meta->>'date' = '{context_date}';""")
                if len(metadatas) < 1:
                    try:
                        context_date = self.convert_date_format(context_date)
                    except Exception:
                            return jsonify(
                            {
                                "content_type": "DzTextUiComponent",
                                "content": {
                                    "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
                                },
                            },
                        )
                    metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE d.meta->>'norm_number' = '{context_document}' AND d.meta->>'date' = '{context_date}';""")
            else:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE d.meta->>'norm_number' = '{context_document}';""")

            if len(metadatas) < 1:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE d.meta->>'norm_subject' = '{context_document}';""")
            pdf_id = metadatas[0]["meta"]["id"]
            self.build_vector_DB(circular_id=pdf_id, text_db=self.text_db)
            # pdf_paths = [os.path.join(pdf_folder_path, str(metadatas[0]['meta']['id']) + ".pdf")]
            # self.build_vector_DB(pdf_path=pdf_paths[0])
            # save_paths = [os.path.join("/tmp", str(uuid.uuid4()) + ".pdf")]
            # print(len(save_paths))
            # for ind in range(len(pdf_paths)):
            #     doc = fitz.open(pdf_paths[ind])
            #     doc.save(save_paths[ind], garbage=4, deflate=True, clean=True)
            # file_names = [os.path.basename(i) for i in save_paths]
            # show_path = [
            #     f"https://complieaze.ai:8000/tmp/{i}"
            #     for i in file_names
            # ]
            # print('pdf_paths!!!!!!!',pdf_paths, flush=True)
            # print(show_path, flush=True)
            pdf_path = f"https://{domain}/pdf/{pdf_id!s}"
            # pdf_path = f"http://localhost:5000/pdf/{pdf_id!s}"
            circular_number = metadatas[0]["meta"]["table_circular_number"]
            subject = metadatas[0]["meta"]["subject"]
            date = metadatas[0]["meta"]["date"]
            regulator  = metadatas[0]["regulator"]
            regulator = regulator.upper()
            self.session["regulator"]  = regulator

            try:
                summary = metadatas[0]["meta"]["summary"]
            except Exception:
                summary = ""
            metadta_dic = {
                    "name":circular_number,
                    "date":date,
                    "subject":subject,
                    "summary":summary,
                    "path": pdf_path,
                    "regulator" : regulator,
                }
            action_response = self.action.run(context_document, context_date,**kwargs)
            references_response = self.references.run(context_document, context_date, **kwargs)
            changes_response = self.changes.run(context_document, context_date, **kwargs)
            # print(dir(action_response), flush=True)
            # print(action_response.data, flush = True)
            # print(action_response.get_data(), flush=True)
            action_response_str = action_response.data.decode("utf-8")
            references_response_str = references_response.data.decode("utf-8")
            changes_response_str = changes_response.data.decode("utf-8")
            action_response_json = json.loads(action_response_str)
            references_response_json = json.loads(references_response_str)
            changes_response_json = json.loads(changes_response_str)
            # print("changes response", changes_response_json, flush=True)
            circular_response = {
                "content":{
                "circular_metadata":metadta_dic,
                "action" :  action_response_json,
                "changes": changes_response_json,
                "references": references_response_json,
                },
                "content_type": "DzCircularUiComponent",
            }
            return jsonify(circular_response)

        except KeyError as k:
            print(k, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                        )

        except Exception as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                    )

    def build_vector_DB(self: "Circular", circular_id, text_db) -> None:
        # chunk_query = f"""SELECT t.id, t.text FROM doctext t
        #                 JOIN docmeta m
        #                 ON t.id = m.id
        #                 WHERE t.id LIKE '{circular_id}-%' AND m.meta ->> 'doc_type' = 'chunk'
        #                 """
        # chunks = self.text_db.execute_query(chunk_query)
        # self.session['circulardb'] = vectordb
        # texts = [i["text"] for i in chunks][0:len(chunks)]
        # vecs = [self.embedding_model.get_embeddings(query=i) for i in texts]
        # array_shape = (len(texts), 1536)
        # my_array = np.zeros(array_shape)
        # for i in range(len(my_array)):
        #     my_array[i] = np.array(vecs[i])
        self.session["mode"] = "circularqa"
        if self.vector_db is None:
            print("Error: vector_db is not initialized", flush=True)
            return
        #print("circular_id",str(circular_id),flush=True)
        
        results = self.text_db.execute_query(f"""SELECT id FROM doctext WHERE id LIKE '{str(circular_id)}-%-%';""")
        doc_ids = [i['id'] for i in results]
        #print(doc_ids,flush=True)
        try:
            subset_embeddings,subset_text,subset_metadata  = self.vector_db.get_sub_dataset(doc_ids= doc_ids)
            #print(len(subset_embeddings), subset_embeddings[0],flush=True)
            #print(len(subset_text), subset_text[0],flush=True)
            #print(len(subset_metadata), subset_metadata[0],flush=True)
            self.session["metadatas_subset"] = subset_metadata
            self.session["texts_subset"] = subset_text
            self.session["text_embeddings_subset"] = subset_embeddings
            
        except Exception as e:
            print(e, flush=True)
        # metadata = self.dataset["id"]

        # texts = self.dataset["text"]
        # embeddings = self.dataset["embedding"]
        # indices = list(map(lambda x: x[0], filter(lambda x: x[1].startswith(str(circular_id)), enumerate(metadata))))
        # print("indices",indices,flush=True)
        # text_embeddings_subset = np.array([embeddings[i] for i in indices])

        # texts_subset = [texts[i] for i in indices]
        # metadatas_subset = [metadata[i] for i in indices]
        # metadatas_subset = [{"id": i} for i in metadatas_subset]
        # self.session["metadatas_subset"] = metadatas_subset
        # self.session["texts_subset"] = texts_subset
        # self.session["text_embeddings_subset"] = text_embeddings_subset
        # self.session["chunks"] = chunks
        # self.session["matrix"] =  my_array




    def __init__(self: "Circular", rule, methods,
                 *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        self.cfg = kwargs["cfg"]
        self.action = kwargs["action"]
        self.changes = kwargs["changes"]
        self.references = kwargs["references"]
        self.app = kwargs["app"]
        # self.dataset = load_from_disk(self.cfg["DATA"]["DATASET_PATH"])
        # self.dataset.set_format("numpy", columns=["embedding"])
        self.vector_db = kwargs.get("vector_db", None)


        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
