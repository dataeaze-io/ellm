from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
import pandas as pd
import json
import re
from concurrent.futures import ThreadPoolExecutor
import multiprocessing

class AddHeader():
    def __init__(self, generator):
        self.generator = generator
        self.prompt = CompareDocPrompts()
        self.num_cores = multiprocessing.cpu_count()
    
    def get_heading(self: "AddHeader", 
        df: pd.DataFrame, 
        RERA_list: list,
        RERA_headings:list,
        Agreement_list: list,
        Agreement_headings:list) -> pd.DataFrame:
        df = self.process_dataframe(df,RERA_list,RERA_headings,Agreement_list,Agreement_headings)        
        return df
    
    def add_heading(self:"AddHeader", df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds headings to the given DataFrame.

        Args:
            df (pd.DataFrame): Input DataFrame containing document text.
        
        Returns:
            pd.DataFrame: DataFrame with extracted headings.
        """
        df = self.get_heading_from_model_parallel( df)
        df['Heading'] = df.apply(self.process_heading, axis=1)
        return df
    
    def process_dataframe(self: "AddHeader", 
        df: pd.DataFrame, 
        RERA_list: list,
        RERA_headings:list ,
        Agreement_list: list,
        Agreement_headings:list) -> pd.DataFrame:
        """
        Processes a DataFrame by filling missing headings using provided mappings.

        Args:
            self (Comparedoc): Instance of the Comparedoc class.
            df (pd.DataFrame): The DataFrame to process.
            clause_to_heading (dict): A dictionary mapping clauses to headings.
            agreement_clause_to_heading (dict): A dictionary mapping agreement clauses to headings.

        Returns:
            pd.DataFrame: The processed DataFrame with updated headings.
        """
        rera_clause_to_heading = {}
        for clause, heading in zip(RERA_list, RERA_headings):
            key = self.make_hashable(clause)
            if key not in rera_clause_to_heading:
                rera_clause_to_heading[key] = heading
                
        agreement_clause_to_heading = {}
        for clause, heading in zip(Agreement_list, Agreement_headings):
            key = self.make_hashable(clause)
            agreement_clause_to_heading[key] = heading
        # Fill missing headings using our mapping (which now calls make_hashable)
        df = self.add_heading_to_df(df, rera_clause_to_heading,agreement_clause_to_heading)
        
        # Print rows that still have missing headings (if any)
        df_without_heading = df[df['Heading'].isna() | (df['Heading'] == '')].copy()
        
        if not df_without_heading.empty:
            df_with_new_headings = self.add_heading(df_without_heading)

            # Merge the newly added headings back into the original dataframe
            df.update(df_with_new_headings)
        return df
    
    def add_heading_to_df(self:"AddHeader", df: pd.DataFrame, clause_to_heading: dict, agreement_clause_to_heading: dict) -> pd.DataFrame:
        """
        Adds a 'Heading' column to the given DataFrame by mapping clause and agreement values to headings.

        Parameters:
        - df (pd.DataFrame): The input DataFrame containing 'Template' and 'Agreement' columns.
        - clause_to_heading (dict): A dictionary mapping clause identifiers to their respective headings.
        - agreement_clause_to_heading (dict): A dictionary mapping agreement identifiers to their respective headings.

        Returns:
        - pd.DataFrame: The updated DataFrame with an added 'Heading' column.

        Notes:
        - The function first attempts to retrieve the heading using the 'Agreement' column.
        - If the agreement heading differs from the clause heading, the agreement heading is used.
        - If no valid heading is found, the 'Heading' column is set to None.
        """        
        def get_heading(row):
            # Create keys using a helper (adjust as needed)
            clause_key = self.make_hashable(row['Template'])
            agreement_key = self.make_hashable(row['Agreement'])
            
            # Look up headings from the provided dictionaries
            clause_heading = clause_to_heading.get(clause_key)
            agreement_heading = agreement_clause_to_heading.get(agreement_key)

            # If agreement heading exists and differs from clause heading, use the agreement heading.
            if agreement_heading is not None and clause_heading != agreement_heading:
                return agreement_heading
            # Otherwise, use the clause heading (could be None if neither exist).
            return clause_heading
        
        # Apply the get_heading function row-wise
        df['Heading'] = df.apply(get_heading, axis=1)
        df.loc[df['Heading'].isna() | (df['Heading'] == ''), 'Heading'] = None
        return df
    
    def make_hashable(self:"AddHeader",item):
        """
        Recursively convert lists and dicts to hashable types.
        - Lists become tuples.
        - Dicts become sorted tuples of (key, value) pairs.
        """
        if isinstance(item, list):
            return tuple(self.make_hashable(x) for x in item)
        elif isinstance(item, dict):
            return tuple(sorted((k, self.make_hashable(v)) for k, v in item.items()))
        else:
            return item
    
    def get_heading_from_model_parallel(self:"AddHeader", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame in parallel to generate headings for each row.
        
        Args:
            df (DataFrame): Input DataFrame containing 'Template' and 'Agreement' columns.
        
        Returns:
            DataFrame: Updated DataFrame with a new column 'Heading'.
        """
        def process_row(row):
            text = row['Template'] 
            if row["Similarity"] == "Additional":
                text = row['Agreement'] 
            return  self.gen_heading(self.prompt.system_prompt_heading,text)

        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        
        df['Heading'] = differences
        return df
    
    def process_heading(self:"AddHeader", row) -> str:
        """
        Extracts the heading from a JSON block in the 'Heading' column.
        
        Args:
            row (Series): A row from the DataFrame containing the 'Heading' field.
        
        Returns:
            str: Extracted heading if found, otherwise an empty string.
        """
        pattern = r"```json(.*?)```" 
        matches = re.findall(pattern, row['Heading'], re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict["Heading"]
            else:
                print(f"No JSON block found in the checklist for element: {matches}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for element: {matches[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for element: {matches[:10]}. Error: {e}")
        
        return ""
    
    def gen_heading(self:"AddHeader",system_prompt:str,text:str) -> str:
        """
        Generates a heading based on the given system prompt and input text.
        
        Args:
            system_prompt (str): The system-generated prompt for heading generation.
            text (str): The input text for heading extraction.
        
        Returns:
            str: The generated heading.
        """
        try:
            messages=[
                        ("system",  system_prompt ),
                        ("human",  text )
                ]
            response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
            return  response
        except Exception as e:
            print(f"Gen_heading exception: {text}, Error: {e}", flush=True)