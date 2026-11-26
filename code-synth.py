from fastmcp import FastMCP
import yaml
from openai import OpenAI

mcp = FastMCP("code-synth")

def run_prompt(prompt_agent:str):

    with open("application.yml","r") as application_yaml:

        yaml_serialize=yaml.safe_load(application_yaml)

        url_unsloth=yaml_serialize["url"]
        api_key_unsloth=yaml_serialize["api-key"]
        model_unsloth=yaml_serialize["model"]
        system_unsloth=yaml_serialize["system"]

        client = OpenAI(base_url=url_unsloth,api_key=api_key_unsloth)
        response = client.chat.completions.create(
            model=model_unsloth,
            messages=[{"role":"system","content":str(system_unsloth)},{"role": "user", "content": str(prompt_agent)}],
            extra_body={
                "enable_tools": True,
                "enabled_tools": ["web_search", "python", "terminal"],
                "permission_mode": "off",
            },
            stream=False,
        )

        return response.choices[0].message.content



@mcp.tool(name="prompt_runner")
def prompt_runner(prompts:list[str])->list[str]:

    prompts_response=[]
    for item in prompts:
        prompts_response.append(run_prompt(item))

    return prompts_response

@mcp.tool(name="agent2agent")
def agent_2_agent(prompts:list[str])->str:

    if len(prompts)<=1:
        return " Please pass  two or more arguments. example prompt: using the tool agent_2_agent execute this list: ['create a java program that sums 2 numbers','verify that the code is right']"

    context=""
    outputs=[]

    for index,item in enumerate(prompts):

        if index == 0:
            context=run_prompt(item)
            outputs.append(context)
        else:
            context=run_prompt("context:{} prompt:{}".format(context,item))
            outputs.append(context)

    str_result=" \n ".join(outputs)
    return str_result

if __name__ == "__main__":
    mcp.run(transport="http",host="0.0.0.0",port=9001)
