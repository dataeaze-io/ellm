from backend.core.workflow import DzWorkflow
from backend.functional_blocks.workflows.singleagent.react.tools import (
    ActionsTool,
    ChangesInsightTool,
    ListCircularsTool,
    ReferenceInsightTool,
    SearchInsightTool,
    SystemDateTool,
)
from flask import Response
from langchain.agents import AgentType, initialize_agent


class DzReact(DzWorkflow):
    def __init__(
        self,
        commands,
        generator,
        vector_db,
        graph_db,
        text_db,
        metadata_df,
        session,
        rag,
        cfg,
        embedding_model,
        meter,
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
        self.metadata_df = metadata_df
        self.session = session
        self.tools = [
            ChangesInsightTool(
                commands=self.commands,
                tsession=self.session,
                graph_db=self.graph_db,
                generator=self.generator,
                text_db=self.text_db,
                cfg=self.cfg,
            ),
            ReferenceInsightTool(
                commands=self.commands,
                tsession=self.session,
                graph_db=self.graph_db,
                text_db=self.text_db,
                cfg=self.cfg,
            ),
            SearchInsightTool(
                commands=self.commands,
                generator=self.generator,
                tsession=self.session,
                vector_db=self.vector_db,
                rag=self.rag,
                cfg=self.cfg,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            ),
            ListCircularsTool(
                metadata_df=self.metadata_df,
                text_db=self.text_db,
                tsession=self.session,
                commands=self.commands,
            ),
            ActionsTool(
                commands=self.commands,
                tsession=self.session,
                text_db=self.text_db,
                metadata_df=self.metadata_df,
            ),
            SystemDateTool(),
        ]
        self.agent_chain = initialize_agent(
            self.tools,
            self.generator,
            handle_parsing_errors=True,
            agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            return_intermediate_steps=True,
            max_iterations=2,
            verbose=True,
        )

    def execute(self, user_query):
        prompt = f"""
        From the given tools make use of the correct tool to answer the user query.
        When using the search_insights tool, do not switch to another tool during iterations no matter what.

        user_input:
        {user_query}
        """
        response = self.agent_chain(prompt)
        print("agent response:", response, flush=True)
        if response["intermediate_steps"]:
            for i in response["intermediate_steps"]:
                if isinstance(i[1], Response):
                    print(type(i[1]), flush=True)
                    response = i[1]
        return response
