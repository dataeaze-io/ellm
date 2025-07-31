from src.backend.core.workflow import DzWorkflow
from src.backend.functional_blocks.workflows.multiagent.langgraph.lang_graph import DzGraph
from flask import jsonify


class DzLanggraph(DzWorkflow):
    def __init__(
        self,
        commands,
        generator,
        vector_db,
        graph_db,
        text_db,
        # metadata_df,
        session,
        rag,
        cfg,
        embedding_model,
        meter,
        audit,
        **kwargs,
    ):
        self.commands = commands
        self.generator = generator
        self.vector_db = vector_db
        self.graph_db = graph_db
        self.text_db = text_db
        self.tsession = session
        self.rag = rag
        self.cfg = cfg
        self.embedding_model = embedding_model
        self.meter = meter
        self.audit = audit
        # self.metadata_df = metadata_df
        self.graph = DzGraph(generator=generator).get_graph()


    def execute(self, user_query):
        out = self.graph.invoke({"user_query": user_query})
        print("*" * 50)
        print(out, flush=True)
        match out["tool_selected"]:
            case "get_changes":
                changes_instance = self.commands["changes"]
                context_document = out["circular_number"]
                response = changes_instance.run(
                    context_document=context_document,
                    session=self.tsession,
                    graph_db=self.graph_db,
                    generator=self.generator,
                    text_db=self.text_db,
                    cfg=self.cfg,
                    audit =self.audit,
                )

            case "get_actions":
                actions_instance = self.commands["action"]
                context_document = out["circular_number"]
                response = actions_instance.run(
                    context_document=context_document,
                    session=self.tsession,
                    # metadata_df=self.metadata_df,
                    text_db=self.text_db,
                    audit =self.audit,
                )
            case "get_references":
                reference_instance = self.commands["references"]
                context_document = out["circular_number"]
                response = reference_instance.run(
                    context_document=context_document,
                    session=self.tsession,
                    graph_db=self.graph_db,
                    text_db=self.text_db,
                    cfg=self.cfg,
                    audit =self.audit,
                )
            case "get_answer":
                answer_instance = self.commands["question"]
                user_input = out["user_query"]
                return answer_instance.run(
                    user_input=user_input,
                    session=self.tsession,
                    rag=self.rag,
                    cfg=self.cfg,
                    meter=self.meter,
                    generator=self.generator,
                    vector_db=self.vector_db,
                    embedding_model=self.embedding_model,
                    text_db=self.text_db,
                    audit =self.audit,
                )
            case "get_list":
                compliance_instance = self.commands["compliance"]
                date_range = out["date_range"]
                start_date = date_range[0]
                end_date = date_range[1]
                response = compliance_instance.run(
                    # metadata_df=self.metadata_df,
                    text_db=self.text_db,
                    start_date=start_date,
                    end_date=end_date,
                    audit =self.audit,
                )

            case _:
                response = jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "Sorry I am unable to answer this query at this moment",
                        },
                    },
                )
                response = None
        return response
