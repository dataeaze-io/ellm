
from core.state_db_manager import DZStateDBManager
from utils.non_functional_block.browse.abstract_browse import DZAbstractBrowseDocument


class DZBrowseDocuments(DZAbstractBrowseDocument):
    def __init__(self):
        self.db_manager = DZStateDBManager('postgresql://postgres:Test123@localhost', 'statedb')


    def list_view_search_documents(self, **kwargs):
            categories = kwargs["categories"]
            sub_categories = kwargs["sub_categories"]
            search_string = kwargs["search_string"]

            filters = []
            print(categories, sub_categories, search_string)

            query = """
                SELECT issue_id, issue_title, state, issue_url, created_at, closed_at
                FROM supporteaze_issue_details
            """

            if categories and any(category for category in categories if category):
                filters.append("state IN "+f"('{categories[0]}')")
                # params['categories'] = categories

            if sub_categories and any(sub_category for sub_category in sub_categories if sub_category):
                filters.append("document_sub_category = ANY "+f"('{sub_categories}')")
                # state IN :categories
                # params['sub_categories'] = sub_categories

            if search_string:
                filters.append("LOWER(issue_title) ILIKE "+"'%"+f"{search_string}"+"%'")
                # params['search_string'] = f"{search_string.lower()}"

            if filters:
                query += " WHERE " + " AND ".join(filters)

            query += " ORDER BY closed_at DESC;"
            print(query)

            results = self.db_manager.execute_query(query)
            print("results",results,flush=True)
            mapped_results = self.map_results(results)
            # print(mapped_results)
            return mapped_results

    def list_view_semantic_search_documents(self, **kwargs):
        categories = kwargs["categories"]
        sub_categories = kwargs["sub_categories"]
        search_string = kwargs["search_string"]
        # db_manager = DZStateDBManager(db_url='your_db_url', db_name='your_db_name')

        conditions = []
        # params = {}

        query = """
            SELECT issue_id, issue_title, state, issue_url, created_at, closed_at
            FROM supporteaze_issue_details
        """

        if categories and any(category for category in categories if category):
            # category_values = tuple(category for category in categories if category)

            conditions.append("state IN "+f"('{categories[0]}')")
            # params['categories'] = categories

        if sub_categories and any(sub_category for sub_category in sub_categories if sub_category):
            conditions.append("document_sub_category = ANY "+f"('{sub_categories}')")
            # params['sub_categories'] = sub_categories

        if search_string:
            conditions.append("to_tsvector('english', issue_title) @@ plainto_tsquery "+"('"+f"{search_string}"+"')")
            # params['search_string'] = search_string

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY closed_at DESC;"
        print(query)

        try:
            results = self.db_manager.execute_query(query)
            mapped_results = self.map_results(results)
            # print(mapped_results)
            return mapped_results
        except Exception as e:
            # Add proper error handling and logging here
            print(f"Error executing query: {e}")
        finally:
            self.db_manager.close()

    def map_results(self,results):
        """
        Map results to a specific format.

        This method takes issue results and maps them to a specific format.

        Args:
            results (list): A list containing issue results.

        Returns:
            list: A list containing mapped results in a specific format.
        """
        mapped_results = []
        for result in results:
            issue_id,issue_title, state, issue_url,created_at,closed_at = result
            mapped_results.append({
                "Issue_id":issue_id,
                "Issue_Title": issue_title,
                "Issue_status": state,
                "Issue_link":issue_url,
                "Issue_Creation_Date": created_at,
                "Issue_Closed_Date": closed_at
                
            })

        return mapped_results
   