# Copyright 2026 Brutor AI Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Hello World agent for Brutor Agent Control.

A LangChain agent (create_agent, built on LangGraph) with one tool. Every model call
goes through the Core Gateway with the API key of the AI System it belongs to, so
the gateway sees, governs, meters and learns it.

One run = one greeting: the model asks for the time (tool call), then writes the
greeting. That is two model calls, grouped into one run and closed with a declared
outcome, which is what Assurance needs before a run counts toward the baseline.

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    export BRUTOR_API_KEY=sk_brutor_api_...        # the AI System's key
    python agent.py                                 # one run
    python agent.py --every 300                     # one run every 5 minutes (baseline)
    python agent.py --every 60 --long-prompt        # the deviation: same task, much bigger prompt
"""

import argparse
import datetime
import os
import sys
import time
import uuid

import httpx
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI

GATEWAY = os.environ.get("BRUTOR_GATEWAY_URL", "http://localhost:8100")
API_KEY = os.environ.get("BRUTOR_API_KEY") or sys.exit(
    "Set BRUTOR_API_KEY to the API key of the Hello World AI System (sk_brutor_api_...)."
)
MODEL = os.environ.get("HELLO_MODEL", "gpt-5.2")
OUTCOME = "greeting_sent"  # declared in the AI System's contract (outcomes.json)

PROMPT = "You are a friendly greeter. Greet the user by name in one sentence and mention the current time."

# The deviation for the video: the same task with a long "house style guide" pasted
# into the system prompt. More input tokens and more cost per run, with nothing else
# changed. This is the kind of change a well-meaning edit ships.
LONG_PROMPT = PROMPT + "\n\nHouse style guide:\n" + "\n".join(
    f"{i}. Greetings are warm, short and plain; no jargon, no emoji, no exclamation marks."
    for i in range(1, 301)
)


@tool
def current_time() -> str:
    """Return the current time in UTC."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M UTC")


def run_once(name: str, long_prompt: bool) -> None:
    # The gateway answers every model call with the run's id; keep the last one to close the run.
    run_ids: list[str] = []
    http = httpx.Client(event_hooks={"response": [lambda r: run_ids.append(r.headers.get("x-brutor-run-id", ""))]})

    model = ChatOpenAI(
        model=MODEL,
        base_url=f"{GATEWAY}/v1/proxy/llm",          # the Core Gateway, not api.openai.com
        api_key=API_KEY,                              # a Brutor key: the gateway holds the OpenAI key
        http_client=http,
        use_responses_api=MODEL.startswith("gpt-5.5"),  # gpt-5.5 is served on the Responses route only
        default_headers={
            "x-brutor-run-id": f"hello-{uuid.uuid4().hex[:12]}",  # same id on every call = one run
            "X-Brutor-Step-Id": "greet",
            "X-Brutor-Agent-Name": "hello-world-agent",
            "X-Brutor-Agent-Version": "1.0.0",
        },
    )
    agent = create_agent(model, tools=[current_time], system_prompt=LONG_PROMPT if long_prompt else PROMPT)

    try:
        result = agent.invoke({"messages": [{"role": "user", "content": f"Say hello to {name}."}]})
        print(result["messages"][-1].content)
        close = {"state": "completed", "outcome_id": OUTCOME}
    except Exception as exc:  # the run failed: say so, so it never counts as normal
        print(f"run failed: {exc}")
        close = {"state": "errored"}

    run_id = next((r for r in reversed(run_ids) if r), None)
    if run_id:
        httpx.post(f"{GATEWAY}/v1/runs/{run_id}/end", json=close,
                   headers={"Authorization": f"Bearer {API_KEY}"}).raise_for_status()


def main() -> None:
    p = argparse.ArgumentParser(description="Hello World agent, governed by Brutor Agent Control")
    p.add_argument("--name", default="world")
    p.add_argument("--every", type=int, default=0, help="seconds between runs; 0 = run once")
    p.add_argument("--long-prompt", action="store_true", help="the deviation: a much bigger system prompt")
    args = p.parse_args()

    while True:
        run_once(args.name, args.long_prompt)
        if not args.every:
            break
        time.sleep(args.every)


if __name__ == "__main__":
    main()
