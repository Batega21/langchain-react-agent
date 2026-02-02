from dotenv import load_dotenv

load_dotenv()
from langchain.tools import tool
from langchain_core.prompts import PromptTemplate
from langchain_core.tools.render import render_text_description
from langchain_core.output_parsers import ReactSingleInputOutputParser
from langchain_google_genai import GoogleGenAI

from callsback import AgentCallbackHandler


@tool
def get_text_length(text: str) -> int:
    """Returns the length of the given text."""
    # strip away non -alphanumeric characters
    text = "".join(filter(str.isalnum, text))
    return len(text)


def main():
    print("Hello from React Langchain!")
    result = get_text_length.run("Hello, World!")
    print("Text length:", result)
    tools = [get_text_length]

    template = """
    Answer the following questions as best you can. You have access to the following tools:

    {tools}

    Use the following format:

    Question: the input question you must answer
    Thought: you should always think about what to do
    Action: the action to take, should be one of [{tool_names}]
    Action Input: the input to the action
    Observation: the result of the action
    ... (this Thought/Action/Action Input/Observation can repeat N times)
    Thought: I now know the final answer
    Final Answer: the final answer to the original input question

    Begin!

    Question: {input}
    Thought: {agent_scratchpad}
    """

    prompt = PromptTemplate.from_template(template=template).partial(
        tools=render_text_description(tools), tool_names=", ".join([tool.name for tool in tools])
    )
    # the render_text_description function generates a text description of the available tools. LLM only receives strings.
    # the partial method allows us to pre-fill some of the variables in the prompt template

    # llm = ChatOpenAI(temperature=0, stop=["\nObservation", "Observation"])
    llm = GoogleGenAI(
        temperature=0,
        model_kwargs={"stop": ["\nObservation", "Observation"]},
        callbacks=[AgentCallbackHandler()],
    )

    intermediate_steps = []

    agent = (
        {
            "input": lambda x: x["input"],
            "agent_scratchpad": lambda x: format_log_to_str(x["agent_scratchpad"]),
        }
        | prompt
        | llm
        | ReactSingleInputOutputParser
    )
    # lambda example: square = lambda x: x ** 2

    agent_step = ""
    while not isinstance(agent_step, AgentFinish):
        agent_step: Union[AgentAction, AgentFinish] = agent.invoke(
            {
                "input": "What is the length of the word: DOG",
                "agent_scratchpad": intermediate_steps,
            }
        )
        print(agent_step)

        if isinstance(agent_step, AgentAction):
            tool_name = agent_step.tool
            tool_to_use = find_tool_by_name(tools, tool_name)
            tool_input = agent_step.tool_input

            observation = tool_to_use.func(str(tool_input))
            print(f"{observation=}")
            intermediate_steps.append((agent_step, str(observation)))

    if isinstance(agent_step, AgentFinish):
        print(agent_step.return_values)


if __name__ == "__main__":
    main()
