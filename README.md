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
- An OpenAI API key, for the `gpt-5.2` model.
- Python 3.10 or later.

## Set up the AI System (Admin Console)

Each step starts with where to go in the Admin Console's navigation.

1. **Give the model its provider key.** *AI Estate → Resources → AI Models →
   Configuration*: in the `gpt-5.2` row, open the **⋮** (Actions) menu →
   **Edit** → **API** tab, paste your OpenAI API key into **API Key** and click
   **Save Model**. Then choose **Test Connection** in the same **⋮** menu (or
   click **Check Now**) and check that the model shows as **Healthy**. The
   agent never sees this key: it authenticates to the gateway with a Brutor
   key (step 9).
2. **Create a second administrator.** *Administration → Users → Admin Users →
   Create Admin User*: for example `approver`, with the role *Tenant Admin*
   (it holds `ai_system_contract:approve`). Choose its password yourself. The
   admin who mints a contract version cannot approve or promote it, so with
   only the `admin` account you cannot activate one.
3. **Create the AI System.** *AI Estate → Resource Groups → New Group*: set
   **Group Type** to *AI System* and **AI System Kind** to *Agent*, for
   example "Hello World Agent". It then also appears under *AI Estate → AI
   Systems*, where the Contract and Lifecycle tabs used below live.
4. **Add the model.** *AI Estate → Resource Groups → Hello World Agent →
   Resources → AI Models → Add Models*: choose `gpt-5.2`.
5. **Declare the outcome.** *AI Estate → AI Systems → Hello World Agent →
   Contract → Outcomes*: add the outcome in [`outcomes.json`](outcomes.json)
   (`greeting_sent`, counts toward the baseline) and click **Save outcomes**.
   Every new AI System starts with two starter outcomes, `task_completed`
   (counts toward the baseline) and `nothing_to_do` (does not). Remove them
   before minting: Hello World only ever reports `greeting_sent`, and the
   contract should declare only the outcomes the agent can reach. Each outcome
   must set `counts_toward_baseline` to true or false: there is no default.
6. **Name the owner and the intended use.** *AI Estate → AI Systems → Hello
   World Agent → Lifecycle*: click **Set owner** and **Describe intended use**.
   An AI System without an accountable owner and a stated purpose cannot leave
   the *proposed* stage, and both are the first facts the compliance
   frameworks ask for.
7. **Mint, approve and promote the contract.** *AI Estate → AI Systems → Hello
   World Agent → Contract*: as `admin`, click **New version from current
   config**. Then sign in as the second administrator (a private window works),
   open the same tab, and on the draft click **Approve**, then **Promote to
   active**. Runs made before the contract is active are recorded with an
   undeclared outcome and do not count toward the baseline, so do this before
   the first run.
8. **Choose how its liveness is watched.** *AI Estate → AI Systems → Hello
   World Agent → Signals*: in **Liveness mode**, choose **Sporadic** if you run
   the agent by hand: it never alerts on quiet, only on outright failures. If
   you run it on a fixed interval, for example every 5 minutes, choose
   **Scheduled** and set the window a little longer than the interval. The card
   first shows the default for an agent, **Continuous**, and nothing is saved
   until you choose a mode. The Lifecycle tab's **Set liveness** button only
   opens this tab. Liveness is not part of the contract, so setting it after
   the contract is promoted leaves the contract as it is, and you can change it
   at any time. The lifecycle gate asks for it, and it is what lets the
   platform tell you when the agent stops.
9. **Create an API key.** *AI Estate → Resource Groups → Hello World Agent →
   API Keys → Create Key*, then copy the key from the dialog: it starts with
   `sk_brutor_api_` and is shown once. Keys are not part of the contract (a
   contract never names credentials), so creating one after the contract is
   promoted is fine.

### About the AI System's lifecycle stage

The contract and the AI System's lifecycle stage are two different things.
Promoting the contract makes it the one that governs runs. The lifecycle stage
(proposed → approved → active, on the Lifecycle tab) is a separate claim
about whether the system is ready for production. Each move has its own gate.

Hello World stays at **proposed**, and that is enough: the gateway serves its
calls and its runs count toward the baseline at any stage. It is not meant to
reach **active**. An AI System in production must use workload identity, not an
API key. That is why the API key's Level column
says *key* and warns that promotion will refuse it. "Promotion" in that warning
means moving the AI System to *active*, not promoting the contract. For an
agent that does reach production with workload identity (SPIFFE), see the
[Brutor Demo System](https://github.com/brutor-ai/brutor-demo-system).

**Why the workload identity requirement can show green.** Before the first
run, the gate approved → active may tick *Machine callers authenticate with
workload identity*. That says nothing about Hello World. The requirement
checks three things, and before the first run each one passes because there is
nothing to check yet:

- the identity policy at *active* requires workload identity: true for every
  system;
- the installation offers a workload credential, and every agent identity of
  the system can present one: Hello World has no agent identity;
- no credential below workload called the system in the last 7 days: no call
  has been made yet.

After the agent's first call with its API key, the requirement turns red, and
it stays red until 7 days after the key's last call, or until the key is
revoked or expires. Do not move Hello World to *active* while the tick is green:
the gate lets it through, and then the gateway refuses every call made with
the API key.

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
