from app_platform.retrieve.retrieve import DZAbstractRetrieve


class DZLangchainFAISSRetrieve(DZAbstractRetrieve):


    def retrieve_chunks(self, **kwargs):
        question = kwargs["question"]
        vector_db = kwargs["vector_db"]
        docs_and_scores = vector_db.similarity_search_with_score(question, k=4)
        return(docs_and_scores)
    