from langchain_core.prompts import PromptTemplate
from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_factory import RegulatorPromptFactory

class NpciPromptFactory(RegulatorPromptFactory):
    def __init__(self) -> None:
        super().__init__()
        self.circular_number_subject_date_prompt = PromptTemplate(
                input_variables=["context"],
                template="""
                The following text is a circular from NPCI. Could you read it and provide the following information in a JSON markdown? 
                generate JSON
                {{"subject": "subject of the circular.(if applicable). Otherwise return as 'Not applicable'.",
                "date": "The date of the circular in the format dd-mm-yyyy(if applicable). Otherwise return as 'Not applicable'.",
                "circular_number": "The circular number (e.g., 'NPCI/UPI/OC-95/2020-21', 'NPCI/UPI/OC.No200/2024-25', 'NPCI/2024-25/RuPay/015', 'NPCI/2023-24/PD/008', 'NPCI/2023-24/OC/PD/006', etc.). (if applicable). Otherwise return as 'Not applicable'.",
                }}
                Here is the circular:
                {context}""")
        
    def get_prompts(self,cfg):
        if cfg.get("checklist_prompt_version") == "v1":
            self.create_checklist_prompt = self.create_checklist_prompt_version1
        else:  # default to v1 if not provided
            self.create_checklist_prompt = self.create_checklist_prompt_version2
        return {"textdb":{"action_summary": self.action_plan_prompt, "summary_prompt":self.summary_prompt, "circular_number_subject_date_prompt": self.circular_number_subject_date_prompt,
            "create_checklist_prompt": self.create_checklist_prompt, "circular_checklist_prompt": self.circular_checklist_prompt,  "span_prompt":self.span_prompt, "action_steps_prompt":self.action_steps_prompt,"action_rephrase_prompt":self.action_rephrase_prompt,"step_rephrase_prompt":self.step_rephrase_prompt, "system_prompt":self.system_prompt, "relevancy_prompt": self.relevancy_prompt, "string_match_prompt": self.string_match_prompt, "recreation_prompt": self.recreation_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt}
            }


