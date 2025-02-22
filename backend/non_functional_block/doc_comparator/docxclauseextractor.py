from bs4 import BeautifulSoup
import mammoth
from backend.core.clause_extraction import ClauseExtractor

class DOCXClauseExtractor(ClauseExtractor):
    def __init__(self, generator, file_path, temp_image_dir=None):
        super().__init__(generator, file_path)
        self.temp_image_dir = temp_image_dir
        
    def extract_clauses(self:"DOCXClauseExtractor") -> tuple:
        """
        Extracts clauses and their corresponding headings from a DOCX file.

        This method converts the DOCX file to HTML, extracts sections and clauses, 
        and returns the clause content along with their respective headings.

        Returns:
            tuple: A tuple containing:
                - clauses_list (list): A list of extracted clause contents.
                - clauses_headings (list): A list of corresponding section headings for the clauses.
        """
        clauses_list, clauses_headings, clauses_ids = [], [], []
        html_content = self.docx_to_html()
        sections = self.extract_sections_and_clauses(html_content) 
        for section in sections:
            heading = section['section_heading']
            for clause in section['clauses']:
                clauses_list.append(clause['content'])
                clauses_headings.append(heading)
                clauses_ids.append(clause['clause_id'])
        
        return clauses_list, clauses_headings, clauses_ids

    def docx_to_html(self:"DOCXClauseExtractor") -> str:
        """
        Converts the DOCX file into an HTML string.

        This method reads the DOCX file and uses Mammoth to convert its contents into HTML format.

        Returns:
            str: The HTML representation of the DOCX file's content.
        """
        with open(self.file_path, "rb") as docx_file:
            result = mammoth.convert_to_html(docx_file)
            return result.value
    
    def extract_table_content(self:"DOCXClauseExtractor",table_element:str) -> list:
        """
        Extract the content from a <table> element.
        
        This function converts the table into a list of rows,
        where each row is a list of cell texts extracted from <th> or <td>.
        """
        rows = []
        for row in table_element.find_all("tr"):
            # Get text from header cells (<th>) and data cells (<td>)
            cells = [cell.get_text(strip=True) for cell in row.find_all(["th", "td"])]
            if cells:  # Only add rows that have content
                rows.append(cells)
        return rows

    def extract_sections_and_clauses(self:"DOCXClauseExtractor", html_content:str, heading_tags=None, clause_tags=None) -> list:
        """
        Extract sections and clauses from HTML content.
        
        Sections are determined by the specified heading tags, and clauses are determined
        by the specified clause tags. For list elements (e.g. <ul> or <ol>), the function 
        extracts individual list items. It also checks for tables and extracts their content.
        
        Parameters:
            html_content (str): The HTML content to process.
            heading_tags (list, optional): List of heading tags to treat as section markers.
                Defaults to ['h1', 'h2', 'h3', 'h4'].
            clause_tags (dict, optional): A dictionary mapping HTML tag names to a clause type.
                Defaults to {'p': 'paragraph', 'ul': 'list_item', 'ol': 'list_item'}.
        
        Returns:
            list: A list of sections. Each section is a dictionary with:
                - "section_heading": The text of the heading.
                - "clauses": A list of clause dictionaries, each with:
                    - "clause_id": A unique clause identifier.
                    - "type": The type of clause (e.g., "paragraph", "list_item", "table").
                    - "content": The text or structured content of the clause.
        """
        # Use default tags if none provided
        if heading_tags is None:
            heading_tags = ['h1', 'h2', 'h3', 'h4']
        if clause_tags is None:
            clause_tags = {'p': 'paragraph', 'ul': 'list_item', 'ol': 'list_item'}

        soup = BeautifulSoup(html_content, 'html.parser')
        sections_list = []
        clause_number = 1

        # Find all heading elements in document order
        headings = soup.find_all(heading_tags)

        for heading in headings:
            section_heading = heading.get_text(strip=True)
            clauses = []

            # Process only immediate siblings after the heading until the next heading is reached.
            next_element = heading.find_next_sibling()
            while next_element and (next_element.name not in heading_tags):
                # Skip elements that are inside a table (except the table itself)
                if next_element.name != "table" and next_element.find_parent("table"):
                    next_element = next_element.find_next_sibling()
                    continue

                # Process clause tags
                if next_element.name in clause_tags:
                    # If it's a list, process only its immediate <li> children.
                    if next_element.name in ['ul', 'ol']:
                        list_items = next_element.find_all('li', recursive=False)
                        for li in list_items:
                            item_text = li.get_text(strip=True)
                            # Check for duplicate clause text in the same section
                            if item_text and not any(c["content"] == item_text for c in clauses):
                                clause = {
                                    "clause_id": f"clause_{clause_number}",
                                    "type": clause_tags[next_element.name],
                                    "content": item_text
                                }
                                clauses.append(clause)
                                clause_number += 1
                    else:
                        text = next_element.get_text(strip=True)
                        if text and not any(c["content"] == text for c in clauses):
                            clause = {
                                "clause_id": f"clause_{clause_number}",
                                "type": clause_tags[next_element.name],
                                "content": text
                            }
                            clauses.append(clause)
                            clause_number += 1

                # Process table elements separately
                elif next_element.name == "table":
                    table_data = self.extract_table_content(next_element)
                    if table_data and not any(c.get("content") == table_data for c in clauses):
                        clause = {
                            "clause_id": f"clause_{clause_number}",
                            "type": "table",
                            "content": table_data
                        }
                        clauses.append(clause)
                        clause_number += 1

                next_element = next_element.find_next_sibling()

            if clauses:
                sections_list.append({
                    "section_heading": section_heading,
                    "clauses": clauses,
                    "clause_id" : clause_number
                })

        return sections_list