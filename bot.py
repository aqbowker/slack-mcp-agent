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
MODEL = os.environ.get("OLLAMA_MODEL", "huihui_ai/qwen3.5-abliterated:9b")

SERVER_PARAMS = StdioServerParameters(
	command=sys.executable,
	args=["server.py"],
)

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
				{
					"role": "system",

					# System Prompt
					"content": (
					"You are a concise, helpful Slack assistant. Use the available tools whenever they help answer the user's request. "
					"Only call a tool when the user's question directly requires live system data or a calculation. "
					"Do NOT call tools for casual conversation or general questions. "
					"Format responses using Slack mrkdwn (use *single asterisks* for bold, not **double**)."
					),
				},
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
				return final_response.message.content

			return response.message.content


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


