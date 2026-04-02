# Gemma Agent Prototype

A simple Gemma 3 agent prototype with the following tools:

1. Web search tool
2. Web page scaping tool
3. Text file save tool
4. Question tool
5. Done tool

# Architecture

1. Agent contains tools
2. Tools are used to generate system prompt for LLM.
3. System prompt, user prompts, LLM's processed responses, tool calls and tool call results are stored in prompt collection between LLM calls.
4. LLM does inference and decided what tools from available list to call and with what parameters.
5. LLM responses are being processed to identify tool calls, and appropriate tools are called when possible.

![Architecture Diagram](architecture.png)

# Usage

1. Get Gemma model runner from the offical repository `https://github.com/google/gemma_pytorch`

2. Download appropriate for your case model files.
3. Download files in this repository and place them into `scripts` directory.
4. Navigate to `scripts` directory and run the agent `runner.py`:


Example for CPU run on Gemma 3 1B model:

`
python scripts/runner.py --device=cpu --ckpt=<path to model ckpt file> --variant=1b
`


# Dependencies

Dependencies needed to run:

1. Google Gemma
2. Beautiful Soup

# Disclaimer

The code is a basic prototype for learning purposes only. Not suited for any kind of production use whatsoever.

