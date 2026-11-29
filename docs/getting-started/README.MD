# Code Synth – MCP Tool Documentation

## 1. Overview

**Code Synth** is an [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server designed to expose programming-assistance capabilities to an AI client. It delegates response generation to a model configured through the OpenAI-compatible API provided by **Unsloth Studio**.

The project's goal is to make coding and technical-reasoning tasks available without relying on expensive autonomous agents or a complex multi-agent architecture. The server exposes two MCP tools:

- `prompt_runner`: runs a series of prompts against the model, one after another, without automatically passing responses between them.
- `pipe_reasoning`: runs a sequence of prompts, passing the result of each step to the next step as context.

The project uses **FastMCP** to define and publish the tools, and the **OpenAI Python client** to communicate with Unsloth Studio.

Repository: <https://github.com/FrancescoDiSalesGithub/code-synth>

## 2. Architecture

```text
+---------------------------+
| MCP Client                |
| (AI assistant / IDE)      |
+-------------+-------------+
              |
              | MCP over HTTP
              v
+---------------------------+
| Code Synth                |
| FastMCP server            |
|                           |
|  +---------------------+  |
|  | prompt_runner       |  |
|  +---------------------+  |
|                           |
|  +---------------------+  |
|  | pipe_reasoning      |  |
|  +---------------------+  |
|                           |
|       run_prompt()        |
+-------------+-------------+
              |
              | OpenAI-compatible API
              v
+---------------------------+
| Unsloth Studio            |
|                           |
| Configured LLM            |
| System prompt             |
| Optional web_search tool  |
+---------------------------+
```

### Components

| Component | Responsibility |
|---|---|
| MCP Client | Discovers and invokes the tools exposed by the server |
| FastMCP | Registers the tools and handles the MCP protocol |
| `prompt_runner` | Executes multiple independent requests to the model |
| `pipe_reasoning` | Orchestrates a sequence of requests connected through context |
| `run_prompt()` | Centralizes calls to the model |
| Unsloth Studio | Provides the API endpoint and hosts the LLM |

Code Synth does not implement a group of autonomous agents. The different stages are successive calls to the same configured model. The MCP server handles the orchestration and context passing.

## 3. Configuration

Configuration is stored in `application.yml`:

```yaml
url: "http://localhost:8000/v1"
api-key: "sk-unsloth-xxxx"
model: "model-name"
system: "You are an expert engineer."
```

| Key | Description |
|---|---|
| `url` | Base URL of Unsloth Studio's OpenAI-compatible endpoint |
| `api-key` | API key required by the endpoint |
| `model` | Identifier of the model to use |
| `system` | System prompt sent to the model with every request |

The values above are examples and must be replaced with the values for your own installation.

### System prompt

The `system` field defines the model's general behavior. It is sent as a message with the `system` role in every request.

For example, it can specify:

- the model's technical role;
- response language and style;
- coding conventions;
- the desired level of detail;
- rules to follow during code reviews and verification.

The server applies the system prompt to every invocation. It is not persistent conversational memory.



## 4. Available MCP Tools

### 4.1 `prompt_runner`

Runs a list of prompts against the configured model.

**Input**

| Parameter | Type | Description |
|---|---|---|
| `prompts` | `list[str]` | List of prompts to process |

**How it works**

The server iterates through the list in order. For each item, it calls `run_prompt()` and appends the response to the results list.

Each prompt is sent as a separate request. The result of one prompt is not automatically passed to the next prompt.

**Conceptual invocation example**

```json
{
  "prompts": [
    "Write a Python function that checks whether a number is prime.",
    "Write a Java function that sorts a list of integers.",
    "Explain the benefits of unit testing."
  ]
}
```

**Output**

The tool returns a list of strings, with one response for each prompt, in execution order.

**When to use it**

- generating multiple independent code snippets;
- asking the model to perform several technical tasks in a single MCP invocation;
- obtaining multiple explanations or proposals that do not depend on one another.

> Note: the current implementation processes requests sequentially, not in parallel.

### 4.2 `pipe_reasoning`

Runs a prompt pipeline in which each step receives the result of the previous step.

**Input**

| Parameter | Type | Description |
|---|---|---|
| `prompts` | `list[str]` | Ordered list of prompts, one for each stage |

The function requires at least two prompts. If the list contains zero or one item, it returns a message asking for at least two arguments.

**How it works**

1. The first prompt is sent to the model.
2. The response is stored as context.
3. The next prompt is executed together with the previous context.
4. The new response becomes the context for the following stage.
5. The process continues until the last prompt.
6. The tool returns the responses from all stages, joined into a single string.

Starting from the second stage, the conceptual structure sent to the model is:

```text
context: <previous stage result>
prompt: <current stage instruction>
```

**Example: code generation and verification**

```json
{
  "prompts": [
    "Create a Java program that adds two numbers.",
    "Review the code generated in the previous stage and fix any issues.",
    "Add comments and improve the code's readability."
  ]
}
```

**Execution flow**

```text
Prompt 1
   |
   v
LLM
   |
   v
Generated code
   |
   +----------------------+
                          |
                          v
                  Prompt 2 + context
                          |
                          v
                         LLM
                          |
                          v
                  Reviewed code
                          |
                          +----------------------+
                                                 |
                                                 v
                                         Prompt 3 + context
                                                 |
                                                 v
                                                LLM
                                                 |
                                                 v
                                          Final result
```

**When to use it**

- code generation followed by review;
- analysis followed by a proposed fix;
- design followed by implementation;
- implementation followed by refactoring;
- technical workflows made up of dependent stages.

The pipeline is a sequence of orchestrated calls to the same model, not communication between independent agents.

## 5. Internal Function: `run_prompt()`

Both tools use `run_prompt()` to communicate with Unsloth Studio.

For each call, the function:

1. reads `application.yml`;
2. retrieves the URL, API key, model, and system prompt;
3. initializes the OpenAI client with the configured endpoint;
4. sends the `system` and `user` messages;
5. returns the text content of the first response.

The request also enables the following Unsloth Studio tool configuration:

```python
extra_body={
    "enable_tools": True,
    "enabled_tools": ["web_search"],
    "permission_mode": "off",
}
```

In addition to text generation, the model can therefore use Unsloth Studio's `web_search` tool, provided that it is supported and available in the configured environment.

The response is requested without streaming (`stream=False`).

## 6. Configuring an MCP Client

The server listens on port `9001` using HTTP transport. The exact configuration required to register it depends on the MCP client being used.

For example, a client that supports HTTP-based MCP servers must be configured to connect to the MCP endpoint exposed by the running server.

Check the MCP path expected by the installed FastMCP version and the client in use. The code starts the HTTP transport, but the repository does not document a specific configuration file for each client.

## 7. Comparison of the Two Tools

| Feature | `prompt_runner` | `pipe_reasoning` |
|---|---|---|
| Input | List of prompts | List of prompts |
| Minimum number of prompts | No explicit minimum | 2 |
| Execution | Sequential | Sequential |
| Context passing | No | Yes, between consecutive stages |
| Output | List of responses | String containing concatenated responses |
| Use case | Independent tasks | Multi-stage dependent workflows |

## 8. Limitations and Operational Considerations

- **No parallel execution:** both tools process requests one at a time.
- **No persistent memory:** context is passed explicitly only within `pipe_reasoning`.
- **Growing context:** in a pipeline, the previous response is inserted in full into the next request. Long responses can increase context-window usage.
- **No automatic code verification:** the model can be instructed to review code, but the server does not run tests, compile code, or perform static analysis.
- **Dependency on Unsloth Studio:** generation depends on the endpoint, model, and any enabled tools being available.
- **Error handling:** the current code does not add dedicated application-level handling for timeouts, API errors, or invalid responses.
- **Configuration is read on every call:** `application.yml` is opened inside `run_prompt()`, so its values are reloaded for every model request.

### Security

The server listens on `0.0.0.0`. It should not be exposed directly to untrusted networks without appropriate protections.

In addition:

- do not publish the API key in the repository;
- use a secrets manager or environment variables in non-local environments;
- restrict access to port `9001` using a firewall or private network;
- verify the permissions and behavior of tools enabled in Unsloth Studio;
- carefully evaluate `permission_mode: "off"` before enabling tools that can perform external actions.

## 9. Example Workflows

### Workflow A – Independent Tasks

Tool: `prompt_runner`

1. Generate a Python function.
2. Provide an example of how to use it.
3. Explain the algorithm's time complexity.

The requests are executed independently. A response is not guaranteed to have access to the results of the other requests.

### Workflow B – Code Generation and Code Review

Tool: `pipe_reasoning`

1. Generate a Java class.
2. Analyze the class and identify potential issues.
3. Propose a corrected version.
4. Improve readability and maintainability.

Each stage receives the result of the previous stage as context.

### Workflow C – Analysis and Refactoring

Tool: `pipe_reasoning`

1. Analyze a code fragment included in the prompt.
2. Identify duplicated code and responsibilities that are not clearly separated.
3. Propose a refactoring.
4. Return the updated code and explain the changes.

## 11. Summary

Code Synth is a lightweight MCP server that acts as a bridge between an AI client and a model available through Unsloth Studio.

Its main value is providing two orchestration modes without introducing a multi-agent system:

- `prompt_runner` for sending multiple independent requests;
- `pipe_reasoning` for building sequential workflows with explicit context passing.

The solution keeps the architecture straightforward:

**MCP Client → Code Synth → Unsloth Studio → LLM**

---

## References

- Repository: <https://github.com/FrancescoDiSalesGithub/code-synth>
- MCP implementation: <https://github.com/FrancescoDiSalesGithub/code-synth/blob/main/code-synth.py>
- Configuration: <https://github.com/FrancescoDiSalesGithub/code-synth/blob/main/application.yml>
- FastMCP: <https://gofastmcp.com/>
- Model Context Protocol: <https://modelcontextprotocol.io/>
