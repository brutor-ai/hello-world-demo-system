# Hello World Demo System

The smallest useful agent governed by **Brutor Agent Control Community**: a
[LangChain](https://python.langchain.com) agent with one tool that greets a user
by name and mentions the current time. Every model call goes through the Brutor
Core Gateway, so each one is governed, metered and attributed to the AI System
the agent belongs to, and Assurance learns what normal operation looks like.

## What one run does

1. The model is asked to greet someone. It calls the `current_time` tool.
2. The model writes the greeting.
3. The agent closes the run with the outcome `greeting_sent`.

That is two model calls in one run. Both carry the same run id and the agent's
name and version (`hello-world-agent@1.0.0`). Because the run is closed with an
outcome declared in the AI System's contract, it counts toward the baseline.

## Prerequisites

- Brutor Agent Control Community running locally (Core Gateway on
  `http://localhost:8100`, Admin Console on `http://localhost:3002`).
- An OpenAI provider key stored on the `gpt-5.2` model in the Admin Console.
  The agent never sees it: it authenticates to the gateway with a Brutor key.
- Python 3.10 or later.

## Set up the AI System (Admin Console)

1. **Create the AI System**: a resource group of type AI System, kind *agent*,
   for example "Hello World Agent".
2. **Add the model**: grant it `gpt-5.2`.
3. **Declare the outcome**: on the Contract tab, add the outcome in
   [`outcomes.json`](outcomes.json) (`greeting_sent`, counts toward the
   baseline) and save.
4. **Mint, approve and promote the contract.** The admin who mints a version
   cannot approve it: a second admin approves and promotes it. Runs made before
   the contract is active are recorded with an undeclared outcome and do not
   count toward the baseline, so do this before the first run.
5. **Create an API key** for the AI System. It starts with `sk_brutor_api_`.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export BRUTOR_API_KEY=sk_brutor_api_...   # the AI System's key

python agent.py                            # one run
python agent.py --name Ada                 # greet someone else
python agent.py --every 300                # one run every 5 minutes
```

Running every 5 minutes is how the baseline gets built. Assurance needs 50
successful runs older than its 24-hour settling window before it compares new
runs against them, so leave the loop running for about a day.

### Show a deviation

```bash
python agent.py --every 60 --long-prompt
```

This runs the same task with a long "house style guide" pasted into the system
prompt: many more input tokens and a higher cost per run, with nothing else
changed. Once the baseline exists, Assurance reports the jump in prompt size and
cost as drift on the AI System.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `BRUTOR_API_KEY` | (required) | The AI System's API key |
| `BRUTOR_GATEWAY_URL` | `http://localhost:8100` | The Core Gateway |
| `HELLO_MODEL` | `gpt-5.2` | The model name as configured in Brutor |

## How it talks to the gateway

- `ChatOpenAI` points at `{BRUTOR_GATEWAY_URL}/v1/proxy/llm` instead of
  `api.openai.com`, with the Brutor API key as its key.
- Headers on every call: `x-brutor-run-id` (one id per run), `X-Brutor-Step-Id`,
  `X-Brutor-Agent-Name` and `X-Brutor-Agent-Version`.
- The gateway returns the run's id in the `x-brutor-run-id` response header. The
  agent captures it and closes the run with `POST /v1/runs/{id}/end`, as
  `completed` with outcome `greeting_sent`, or `errored` if the run failed.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
