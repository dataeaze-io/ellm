from bs4 import BeautifulSoup
import mammoth
import re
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
        try:
            clauses_list, clauses_headings, clauses_ids = [], [], []
            html_content = self.docx_to_html()
            print("html_content:",html_content,flush=True)
            sections = self.extract_sections_and_clauses(html_content) 
            for section in sections:
                heading = section['section_heading']
                for clause in section['clauses']:
                    clauses_list.append(clause['content'])
                    clauses_headings.append(heading)
                    clauses_ids.append(clause['clause_id'])
            
            return clauses_list, clauses_headings, clauses_ids
        except Exception:
            print("Error extracting clauses",flush=True)
            return [], [], []
        
    def docx_to_html(self:"DOCXClauseExtractor") -> str:
        """
        Converts the DOCX file into an HTML string.

        This method reads the DOCX file and uses Mammoth to convert its contents into HTML format.

        Returns:
            str: The HTML representation of the DOCX file's content.
        """
        try:
            with open(self.file_path, "rb") as docx_file:
                result = mammoth.convert_to_html(docx_file)
                return result.value
        except Exception:
            print("Error converting DOCX to HTML",flush=True)
            return ""
    
    def extract_table_content(self:"DOCXClauseExtractor",table_element:str) -> list:
        """
        Extract the content from a <table> element.
        
        This function converts the table into a list of rows,
        where each row is a list of cell texts extracted from <th> or <td>.
        
        Parameters:
            table_element: BeautifulSoup table element
            
        Returns:
            list: A list of rows, where each row is a list of cell contents
        """
        try:
            rows = []
            for row in table_element.find_all("tr"):
                # Get text from header cells (<th>) and data cells (<td>)
                cells = [cell.get_text(strip=True) for cell in row.find_all(["th", "td"])]
                if cells:  # Only add rows that have content
                    rows.append(cells)
            return rows
        except Exception:
            print("Error extracting table content",flush=True)
            return []

    def extract_sections_and_clauses(self:"DOCXClauseExtractor", html_content:str, heading_tags=None, clause_tags=None) -> list:
        """
        Extract sections and clauses from HTML content with support for diverse document structures.
        
        This enhanced method can handle documents that:
        1. Have proper heading-clause hierarchies
        2. Have numbered sections without formal headings
        3. Have standalone paragraphs without headings
        4. Contain tables, lists, and other complex elements
        
        Parameters:
            html_content (str): The HTML content to process.
            heading_tags (list, optional): List of heading tags to treat as section markers.
                Defaults to ['h1', 'h2', 'h3', 'h4'].
            clause_tags (dict, optional): A dictionary mapping HTML tag names to a clause type.
                Defaults to {'p': 'paragraph', 'ul': 'list_item', 'ol': 'list_item'}.
        
        Returns:
            list: A list of sections. Each section is a dictionary with:
                - "section_heading": The text of the heading (or generated heading for implicit sections).
                - "clauses": A list of clause dictionaries, each with:
                    - "clause_id": A unique clause identifier.
                    - "type": The type of clause (e.g., "paragraph", "list_item", "table").
                    - "content": The text or structured content of the clause.
        """
        try:
            # Use default tags if none provided
            if heading_tags is None:
                heading_tags = ['h1', 'h2', 'h3', 'h4']
            if clause_tags is None:
                clause_tags = {'p': 'paragraph', 'ul': 'list_item', 'ol': 'list_item'}

            soup = BeautifulSoup(html_content, 'html.parser')
            sections_list = []
            clause_number = 1
            current_section = None
            
            # First, try to detect if the document has a clear section structure
            headings = soup.find_all(heading_tags)
            
            # If document has explicit headings, use heading-based extraction
            if headings:
                for heading in headings:
                    section_heading = heading.get_text(strip=True)
                    current_section = {
                        "section_heading": section_heading,
                        "clauses": []
                    }
                    sections_list.append(current_section)
                    
                    # Process siblings until next heading
                    next_element = heading.find_next_sibling()
                    while next_element and next_element.name not in heading_tags:
                        clauses = self._process_element(next_element, clause_tags, clause_number)
                        if clauses:
                            for clause in clauses:
                                current_section["clauses"].append(clause)
                                clause_number += 1
                        next_element = next_element.find_next_sibling()
            else:
                # For documents without clear headings, use a more flexible approach
                # Start with a default section
                default_section = {
                    "section_heading": "Document Content",
                    "clauses": []
                }
                sections_list.append(default_section)
                current_section = default_section
                
                # Look for numeric patterns that might indicate sections (like "1.", "2.", etc.)
                section_pattern = re.compile(r'^\s*(\d+\.)\s+(.+)$')
                
                # Process all elements in sequential order
                for element in soup.find_all(['p', 'div', 'ul', 'ol', 'table', 'strong', 'b']):
                    # Skip non-content elements
                    if element.parent.name in ['script', 'style', 'head']:
                        continue
                        
                    # Check if element might be a section heading
                    if element.name in ['strong', 'b'] or (element.name == 'p' and section_pattern.match(element.get_text(strip=True))):
                        text = element.get_text(strip=True)
                        
                        # If it looks like a section heading (by numbered pattern or formatting)
                        if text and (section_pattern.match(text) or element.name in ['strong', 'b']):
                            # Create a new section
                            current_section = {
                                "section_heading": text,
                                "clauses": []
                            }
                            sections_list.append(current_section)
                            continue
                    
                    # Process the element for clauses
                    clauses = self._process_element(element, clause_tags, clause_number)
                    if clauses:
                        for clause in clauses:
                            current_section["clauses"].append(clause)
                            clause_number += 1
            
            # Clean up sections with no clauses
            sections_list = [section for section in sections_list if section["clauses"]]
            
            # If we have no sections with content, attempt a fallback approach
            if not sections_list:
                default_section = {
                    "section_heading": "Document Content",
                    "clauses": []
                }
                sections_list.append(default_section)
                
                # Extract all paragraphs and elements that might contain useful content
                for element in soup.find_all(['p', 'div', 'li', 'td', 'th']):
                    text = element.get_text(strip=True)
                    if text and not any(c.get("content") == text for c in default_section["clauses"]):
                        clause = {
                            "clause_id": f"clause_{clause_number}",
                            "type": "paragraph",
                            "content": text
                        }
                        default_section["clauses"].append(clause)
                        clause_number += 1
            
            # Add clause_id to each section for compatibility with original code
            for section in sections_list:
                section["clause_id"] = clause_number
            
            return sections_list
        except Exception:
            print("Error extracting sections and clauses",flush=True)
            return []
        
    def _process_element(self, element, clause_tags, clause_number):
        """
        Process an HTML element and extract any clauses it contains.
        
        Parameters:
            element: The BeautifulSoup element to process
            clause_tags: Dictionary mapping element names to clause types
            clause_number: Current clause number for ID generation
            
        Returns:
            list: List of extracted clause dictionaries
        """
        try:
            clauses = []
            
            # Skip empty or non-element nodes
            if not element or not hasattr(element, 'name') or element.name is None:
                return clauses
                
            # Skip elements that are nested inside tables (we process tables separately)
            if element.name != "table" and element.find_parent("table"):
                return clauses
                
            # Handle tables
            if element.name == 'table':
                table_data = self.extract_table_content(element)
                if table_data:
                    clause = {
                        "clause_id": f"clause_{clause_number}",
                        "type": "table",
                        "content": table_data
                    }
                    clauses.append(clause)
                return clauses
                
            # Handle lists (ul, ol)
            if element.name in ['ul', 'ol']:
                list_items = element.find_all('li', recursive=False)
                for li in list_items:
                    text = li.get_text(strip=True)
                    if text:
                        clause = {
                            "clause_id": f"clause_{clause_number}",
                            "type": "list_item",
                            "content": text
                        }
                        clauses.append(clause)
                return clauses
                
            # Handle paragraphs and other text elements
            if element.name in clause_tags or element.name in ['div', 'span']:
                text = element.get_text(strip=True)
                if text:
                    # Check for numbered items that might indicate subpoints (like "i.", "ii.", "a.", etc.)
                    numbered_pattern = re.compile(r'^\s*([ivxlcdm]+\.|[a-z]\.|[A-Z]\.|\d+\.)\s+(.+)$')
                    match = numbered_pattern.match(text)
                    
                    if match:
                        # This looks like a numbered point
                        clause_type = "numbered_item"
                    else:
                        clause_type = clause_tags.get(element.name, "paragraph")
                        
                    clause = {
                        "clause_id": f"clause_{clause_number}",
                        "type": clause_type,
                        "content": text
                    }
                    clauses.append(clause)
            
            return clauses
        except Exception:
            print("Error processing element",flush=True)
            return []