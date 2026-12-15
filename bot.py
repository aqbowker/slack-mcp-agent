import os
import sys
import asyncio
import ollama
import re
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

app = App(token=os.environ["SLACK_BOT_TOKEN"])
MODEL = os.environ["OLLAMA_MODEL"]

PROMPT_FILE = os.environ.get("SYSTEM_PROMPT_FILE", "system_prompt.txt")
with open(PROMPT_FILE, "r", encoding="utf-8") as f:
	SYSTEM_PROMPT = f.read().strip()


SERVER_PARAMS = StdioServerParameters(
	command=sys.executable,
	args=["server.py"],
)

# Function to strip leaked <think> and </think> blocks
def clean_response(text: str) -> str:
	text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
	if "</think>" in text:
		text = text.split("</think>", 1)[-1]
	return text.strip()

async def run_agent(user_text: str) -> str:
	async with stdio_client(SERVER_PARAMS) as (read, write):
		async with ClientSession(read, write) as session:
			await session.initialize()

			# Fetch tools from server.py and format for Ollama
			mcp_tools = await session.list_tools()
			ollama_tools = [
				{
					"type": "function",
					"function": {
						"name": t.name,
						"description": t.description,
						"parameters": t.input_schema,
					},
				}
				for t in mcp_tools.tools
			]

			messages = [
				{"role": "system", "content": SYSTEM_PROMPT},
				{"role": "user", "content": user_text},
			]

			# First llm call
			response = ollama.chat(model=MODEL, messages=messages, tools=ollama_tools)
			messages.append(response.message)

			# If requested tool calls, execute via MCP
			if response.message.tool_calls:
				for tool_call in response.message.tool_calls:
					name = tool_call.function.name
					args = tool_call.function.arguments

					print(f"[MCP] Calling tool: {name} with args: {args}")	# Print tool being called to terminal

					result = await session.call_tool(name, arguments=args)
					tool_output = "\n".join(c.text for c in result.content if hasattr(c, "text"))

					messages.append({
						"role": "tool",
						"content": tool_output,
					})
				# Second llm call, turn tool output into human readable answer
				final_response = ollama.chat(model=MODEL, messages=messages)
				return clean_response(final_response.message.content)

			return clean_response(response.message.content)



@app.event("app_mention")
def handle_mention(event, say):
	user_text = re.sub(r"<@[^>]+>", "", event.get("text", "")).strip()
	reply = asyncio.run(run_agent(user_text))
	say(reply)

@app.event("message")
def handle_dm(event, say):
	if event.get("channel_type") == "im" and not event.get("bot_id"):
		user_text = event.get("text", "")
		reply = asyncio.run(run_agent(user_text))
		say(reply)

if __name__ == "__main__":
	print("Slack MCP Agent is running...")
	SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


