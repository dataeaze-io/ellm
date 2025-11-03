from src.backend.core.workflow import DzWorkflow
from src.backend.functional_blocks.workflows.singleagent.react.tools import (
    ActionsTool,
    ChangesInsightTool,
    ListCircularsTool,
    ReferenceInsightTool,
    SearchInsightTool,
    SystemDateTool,
    DocumentComparisonTool,
    ChecklistCreationTool,
)
from flask import Response
from langchain_classic.agents import AgentType, initialize_agent
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from flask import jsonify

logger = logger.bind(phase="application")

class DzReact(DzWorkflow):
    def __init__(
        self,
        commands,
        generator,
        vector_db,
        graph_db,
        text_db,
        session,
        rag,
        cfg,
        embedding_model,
        **kwargs,
    ):
        self.commands = commands
        self.text_db = text_db
        self.generator = generator
        self.vector_db = vector_db
        self.graph_db = graph_db
        self.tsession = session
        self.rag = rag
        self.cfg = cfg
        self.embedding_model = embedding_model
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
                text_db=self.text_db,
            ),
            ListCircularsTool(
                text_db=self.text_db,
                tsession=self.session,
                cfg=self.cfg,
                commands=self.commands,
            ),
            ActionsTool(
                commands=self.commands,
                tsession=self.session,
                text_db=self.text_db,
                cfg=self.cfg
            ),
            SystemDateTool(),
            DocumentComparisonTool(  # Add the DocumentComparisonTool here
                commands=self.commands,
            ),
            ChecklistCreationTool(
                commands=self.commands,
            ),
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

    def execute(self, user_query, prompt):
        try:
            prompt = prompt.format(user_query=user_query)
            feature =self.cfg["AGENT"]["AGENT_MODEL"]
            if feature not in self.cfg:
                logger.warning("The feature section is missing in configuration file")
                return jsonify("The feature section is missing in configuration file"),400
            self.generator._set_model(feature=feature)
            response = self.agent_chain(prompt)
            print("agent response:", response, flush=True)
            if response["intermediate_steps"]:
                for i in response["intermediate_steps"]:
                    if isinstance(i[1], Response):
                        print(type(i[1]), flush=True)
                        response = i[1]
            return response
        except Exception as e:
            logger.error("erron occurred while executing agent",e)
            return jsonify("error occurred while executing agent"),500
