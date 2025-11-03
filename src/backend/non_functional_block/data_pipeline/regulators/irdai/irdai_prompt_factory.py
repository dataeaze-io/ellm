from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_factory import RegulatorPromptFactory
from langchain_core.prompts import PromptTemplate

class IrdaiPromptFactory(RegulatorPromptFactory):
    def __init__(self) -> None:
        super().__init__()
        self.circular_number_subject_date_prompt = PromptTemplate(
                input_variables=["context"],
                template="""
                The following text is a circular from IRDAI. Could you read it and provide the following information in a JSON markdown? 
                generate JSON
                {{"subject": "subject of the circular.(if applicable). Otherwise return as 'Not applicable'.",
                "date": "The date of the circular in the format dd-mm-yyyy(if applicable). Otherwise return as 'Not applicable'.",
                "circular_number": "The circular number (e.g., 'IRDAI/Life/CIR/Misc/41/2/2024', 'IRDAI/F&I/CIR/Misc/119/9/2024', 'IRDAI/NL/CIR/MISC/116/9/2024', 'IRDAI/HLT/CIR/PRO/84/5/2024', 'IRDAI/ACTL/MSTCIR/MISC/89/6/2024', etc.). (if applicable). Otherwise return as 'Not applicable'."
                }}
                Here is the circular:
                {context}""")
        
    def get_prompts(self,cfg):
        if cfg.get("checklist_prompt_version") == "v1":
            self.create_checklist_prompt = self.create_checklist_prompt_version1
        else:  # default to v1 if not provided
            self.create_checklist_prompt = self.create_checklist_prompt_version2
        return {"textdb":{"action_summary": self.action_plan_prompt, "summary_prompt":self.summary_prompt, "join_summary_prompt":self.join_summary_prompt, "circular_number_subject_date_prompt": self.circular_number_subject_date_prompt,
            "create_checklist_prompt": self.create_checklist_prompt, "circular_checklist_prompt": self.circular_checklist_prompt,  "span_prompt":self.span_prompt, "action_steps_prompt":self.action_steps_prompt,"action_rephrase_prompt":self.action_rephrase_prompt,"step_rephrase_prompt":self.step_rephrase_prompt, "system_prompt":self.system_prompt, "relevancy_prompt": self.relevancy_prompt, "string_match_prompt": self.string_match_prompt, "recreation_prompt": self.recreation_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt}
            }


