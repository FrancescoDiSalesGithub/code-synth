# code-synth

![Logo Markdown](https://github.com/FrancescoDiSalesGithub/code-synth/blob/main/code-synth-logo.jpg)

mcp plugin for coding without having expensive agents


# Installation and Startup

### Requirements

- Python 3;
- Unsloth Studio accessible through an OpenAI-compatible API endpoint;
- a model available in the Unsloth Studio instance.

### Install dependencies

From the repository directory, run:

```bash
pip3 install -r requirements.txt
```

### Configure the server

Edit `application.yml` and provide the endpoint URL, API key, model name, and system prompt.

### Start the server

```bash
python3 code-synth.py
```

The server starts using HTTP transport and listens on:

```text
http://0.0.0.0:9001
```

The address `0.0.0.0` means that the process listens on all available network interfaces. For local access, the MCP client can use the computer's loopback address.

# More about code-synth
Please visit the docs folder to understand how code-synth works.
