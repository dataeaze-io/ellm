from app_platform.retrieve.retrieve import DZAbstractRetrieve


class DZFAISSRetrieve(DZAbstractRetrieve):
    def retrieve_chunks(self, **kwargs):
        emb_model = kwargs["embedding_model"]
        index = kwargs["index"]
        docs_pkl = kwargs["docs_pkl"]
        query = kwargs["question"]
        k=4
        query_vector = emb_model.encode([query])
        D, Idx = index.search(query_vector, k)
        relevant_docs = [docs_pkl[i] for i in Idx[0]]
        # doc_names = [i.metadata['doc_name'] for i in relevant_docs]
        # context = [i.page_content for i in relevant_docs]
        # context = "\n".join(context)
        return relevant_docs, D.tolist()  