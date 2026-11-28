"""Ask a local llama-server model a question, with access to the system clock."""
import datetime
import json
import sys
import urllib.request

def ask(prompt):
    tools = [{"type": "function", "function": {"name": "current_utc", "description": "Read the actual current UTC date and time.", "parameters": {"type": "object", "properties": {}, "required": []}}}]
    messages = [{"role": "system", "content": "Use current_utc whenever the user asks about the present date or time. After receiving its output, answer directly."}, {"role": "user", "content": prompt}]
    for _ in range(4):
        payload = {"messages": messages, "tools": tools, "temperature": 0, "max_tokens": 512, "chat_template_kwargs": {"enable_thinking": False}}
        request = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=240) as response:
            message = json.load(response)["choices"][0]["message"]
        calls = message.get("tool_calls")
        if not calls:
            if not message.get("content"):
                raise RuntimeError("Model returned an empty answer")
            return message["content"]
        messages.append(message)
        for call in calls:
            if call["function"]["name"] != "current_utc":
                raise ValueError("Unknown tool")
            result = datetime.datetime.now(datetime.timezone.utc).isoformat()
            print("current_utc returned", result, file=sys.stderr)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    raise RuntimeError("Tool-call limit reached")

if __name__ == "__main__":
    print(ask(" ".join(sys.argv[1:]) or "Use the clock to tell me today's UTC date."))
