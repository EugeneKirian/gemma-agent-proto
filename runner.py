# Copyright 2024 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


import contextlib
from dataclasses import dataclass
import os
import random

import numpy as np

from tools.tool import Tool, ToolCommand
from tools.donetool import DoneTool
from tools.questiontool import QuestionTool
from tools.savefiletool import SaveFileTool
from tools.webpagetool import WebPageTool
from tools.websearchtool import WebSearchCommand, WebSearchTool

import torch
from absl import app, flags

from gemma import config
from gemma import model as gemma_model

# Define flags
FLAGS = flags.FLAGS

flags.DEFINE_string('ckpt', None, 'Path to the checkpoint file.', required=True)
flags.DEFINE_string('variant', '4b', 'Model variant.')
flags.DEFINE_string('device', 'cpu', 'Device to run the model on.')
flags.DEFINE_integer('output_len', 1024, 'Length of the output sequence.')
flags.DEFINE_integer('seed', 12345, 'Random seed.')
flags.DEFINE_boolean('quant', False, 'Whether to use quantization.')

# Define valid text only model variants
_VALID_MODEL_VARIANTS = ['2b', '2b-v2', '7b', '9b', '27b', '1b']

# Define valid devices
_VALID_DEVICES = ['cpu', 'cuda']

# Validator function for the 'variant' flag
def validate_variant(variant):
    if variant not in _VALID_MODEL_VARIANTS:
        raise ValueError(f'Invalid variant: {variant}. Valid variants are: {_VALID_MODEL_VARIANTS}')
    return True

# Validator function for the 'device' flag
def validate_device(device):
    if device not in _VALID_DEVICES:
        raise ValueError(f'Invalid device: {device}. Valid devices are: {_VALID_DEVICES}')
    return True

# Register the validator for the 'variant' flag
flags.register_validator('variant', validate_variant, message='Invalid model variant.')

# Register the validator for the 'device' flag
flags.register_validator('device', validate_device, message='Invalid device.')

@contextlib.contextmanager
def _set_default_tensor_type(dtype: torch.dtype):
    """Sets the default torch dtype to the given dtype."""
    torch.set_default_dtype(dtype)
    yield
    torch.set_default_dtype(torch.float)

def init():
    # Construct the model config.
    model_config = config.get_model_config(FLAGS.variant)
    model_config.dtype = "float32"
    model_config.quant = FLAGS.quant

    # Seed random.
    random.seed(FLAGS.seed)
    np.random.seed(FLAGS.seed)
    torch.manual_seed(FLAGS.seed)

    # Create the model and load the weights.
    device = torch.device(FLAGS.device)
    with _set_default_tensor_type(model_config.get_dtype()):
        model = gemma_model.GemmaForCausalLM(model_config)
        model.load_weights(FLAGS.ckpt)
        model = model.to(device).eval()
    
    return {
        "device": device,
        "model": model
    }

def clean_llm_response(content : str) -> str:
    if("<end_of_turn>" in content):
        content = content[:content.find("<end_of_turn>")]
    return content

@dataclass
class Command:
    name: str
    position: int

def extract_llm_command(content : str, tools: list[Tool]) -> Command:
    commands = []

    for tool in tools:
        commands.append("<" + tool.get_name().upper())

    result = {}
    context = content.lower()

    for cmd in commands:
        name = cmd.lower()
        pos = context.find(name)
        result[name] = pos

    min = len(content) + 1

    for cmd in result:
        if result[cmd] != -1 and result[cmd] < min:
            min = result[cmd]
    
    for cmd in result:
        if result[cmd] == min:
            return Command(name=cmd[1:], position=min)

    return Command(name="", position=-1)

def get_llm_command(content: str, command: Command, tools: list[Tool]) -> tuple[ToolCommand, str]:
    for tool in tools:
        if command.name == tool.get_name():
            command = tool.get_command(content[command.position:])

            if command == None:
                return None, "Unable to parse the tool command. " + tool.get_usage() + "\n"
            else:
                return command, ""

    return None, "No tools are found to satisfy request. Valid tools are: [" + ", ".join([tool.get_name().upper() for tool in tools]) + "]\n"

def generate_system_prompt(tools: list[Tool]) -> str:
    return \
"SYSTEM: You are a helpful assistant. Please use available tools to answer the user's question or perform the requested task." + \
"Available tools are: [" + ", ".join([tool.get_name().upper() for tool in tools]) + "]. " + \
"\n".join([tool.get_usage() for tool in tools]) + "\n"

def web_search_test():
    cmd = WebSearchCommand("What is the capital of Italy?")
    result = cmd.call()
    print(result)

def main(_):
    # Initiate tools, order matters!
    tools = [
        WebSearchTool(), WebPageTool(), SaveFileTool(), QuestionTool(), DoneTool()
    ]

    # Initiate model and device
    config = init()

    device = config['device']
    model = config['model']

    print("Model loading done!")
    
    prompts = []

    prompts.append(generate_system_prompt(tools))

    iteration = 0

    user_prompt = input("Enter prompt: ")
    prompts.append("USER: " + user_prompt + "\n")

    while True:
        if(user_prompt.strip().lower() in ['exit', 'quit']):
            print("Exiting...")
            break

        print(f'Iteration #{iteration + 1}...')
        print("==================================================================")

        for i in range(len(prompts)):
            print("PROMPT " + str(i) + ":\n" + prompts[i])

        # Generate
        prompt = "".join(prompts)
        response = model.generate(prompt, device, output_len=FLAGS.output_len)

        if(response.strip() == ""):
            # Something unexpected happened...
            return

        # Parse response
        result = clean_llm_response(response)
        tool = extract_llm_command(result, tools)

        if(tool.name == ""):
            prompts.append("RESULT: Unable to find a valid tool. Valid tools are: [" + ", ".join([tool.get_name().upper() for tool in tools]) + "]\n")
        else:
            cmd = get_llm_command(result, tool, tools)

            if(cmd[0] == None):
                prompts.append("RESULT: Unable to parse the tool command. " + tool[1] + "\n")
            else:
                prompts.append("TOOL: " + cmd[0].get_description() + "\n")

                value = cmd[0].call()

                if(tool.name.lower() == "question"):
                    user_prompt = value

                prompts.append("RESULT: " + value + "\n")

        iteration += 1

        # DEBUG
        with open("debug.log", "a") as file:
            print("Logging debug info to c:\\git\\debug.log")
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write("\n".join(prompts))
        
        with open("raw.log", "a") as file:
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write("==================================================================\n")
            file.write(response + "\n")

if __name__ == "__main__":
    app.run(main)


# How to run this script:

# Example command (replace with your actual paths and values):
# python scripts/runner.py --device=cpu --ckpt=/path/to/your/pytorch_checkpoint/model.ckpt --output_len=2 --prompt="The name of the capital of Italy is"
# Important:
# - Replace '/path/to/your/pytorch_checkpoint/model.ckpt' with the actual path to your checkpoint file.
# - Choose the correct --variant (model size).
# - Use --device=cuda if you have a GPU; otherwise, use --device=cpu.