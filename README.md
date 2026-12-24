# Nituan AI API examples

Reconcile an interrupted tool call, check model access, compare image budgets, trace chat history and catch missing translation fields. The examples use Node.js 22 or newer with no packages to install.

## How do I poll a video task without creating duplicates?

Submit a video task once, persist its task ID, and use a bounded status poll. The example keeps failed, cancelled and timeout states visible instead of pretending they completed. The same idempotency key is sent on a retry so a client can reconcile the original task without issuing a second write.

The default run is entirely offline and uses Python 3.10 or newer:

```sh
python3 video_task_reconcile.py
python3 -m unittest -v test_video_task_reconcile.py
```

Expected output:

```text
first submit | video-fixture-1 | queued
same key   | video-fixture-1 | duplicate write avoided by fixture
terminal   | video-fixture-1 | completed
```

![A client submits one video task with an idempotency key, saves the task ID, polls queued and processing states, and accepts completed or failed as terminal.](video-task-flow.svg)

The fixture uses the public video route and model example shown in the [Nituan video API guide](https://api.nituan.cc/model-guide/video-api). It does not contact an API, upload a prompt or create a video. The prompt and MiniMax-H3 model in the fixture are examples only. A real request is different:

```sh
NITUAN_API_KEY='read-from-your-secret-manager' python3 video_task_reconcile.py --live --model MiniMax-H3
```

The live flag sends POST /v1/videos, then polls GET /v1/videos/{task_id}. It can consume paid quota. Do not use it in CI, and do not print the key or raw provider response. For a related terminal-state exercise, see [the English stream-final-state tutorial](https://api.nituan.cc/articles/en-stream-finish?utm_source=github&utm_medium=code&utm_campaign=video-task-reconcile&utm_content=en-20261224).

## Did the shipping label print after AbortError?

An AI assistant submits a shipping label. The operator clicks Stop. Before offering to print again, look up the **same job ID** with a fresh signal. A client can stop waiting after the service has already acted.

Install [Node.js](https://nodejs.org/en/download) 22 or newer. From the repository root, run the [local demo](abort-reconcile.mjs) and the tests. No packages, keys or environment settings are needed.

```sh
node abort-reconcile.mjs
node --test examples.test.mjs
```

Each line shows the simulated case, the actual client error and the state the assistant can report for job `L7`.

```text
printed | AbortError | printed
queued | AbortError | queued
rejected | AbortError | rejected
wrong-id | AbortError | unknown
unavailable | AbortError | unknown
```

![One POST and one GET per trial. The L7 receipt can say printed, queued or rejected. A printed receipt for L8 and HTTP 503 both leave L7 unknown.](abort-flow.svg)

In each run, a fresh HTTP server on `127.0.0.1` records the fixture and triggers the Stop click before replying to the POST. This ordering makes the race reproducible without a sleep. The client makes one GET with its own timeout. Reusing the [aborted signal](https://nodejs.org/docs/latest-v22.x/api/globals.html#class-abortcontroller) would cancel the lookup too.

Try changing the ID in the `wrong-id` fixture from `L8` to `L7`. The fourth line now reports `printed` and the test expecting `unknown` fails. Restore `L8` and rerun the tests. A successful lookup can still describe the wrong job.

In this simulation only a matching `printed` receipt confirms completion. Wait for a queued job, review a rejection, and keep an unknown outcome open for investigation. For real hardware, check whether the service can confirm physical output. Persist the job ID before dispatch, authorize status reads per account and deduplicate writes on the server. [Stopping an AI stream](https://ai-sdk.dev/docs/advanced/stopping-streams) and [retrying an HTTP write](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) are separate decisions.

The HTTP exchange is real and local. The printer and its receipts are simulated. This example sends no model requests and measures no cancellation fees. Compare it with [a voice command that the controller accepts while the lamp stays on](https://api.nituan.cc/articles/en-voice-action-proof?utm_source=github&utm_medium=code&utm_campaign=abort-reconcile&utm_content=en-20261222).

## When does a 1K draft cost more than going straight to 4K?

The **fifth extra render** tips this batch over budget. Try it offline without a key:

```sh
node budget.mjs 12 3 4 6 15
node budget.mjs 12 3 5 6 15
```

![Twelve travel banner concepts. Frames 02, 08 and 09 were selected for the final renders.](selection.jpg)

The editor needs three banners from twelve concepts. Compare twelve final renders with twelve drafts followed by three final renders. Each retry adds one more billable final render to the draft route.

| Extra renders across all three picks | Direct | Draft first | Savings |
| ---: | ---: | ---: | ---: |
| 0 | $1.80 | $1.17 | $0.63 |
| 4 | $1.80 | $1.77 | $0.03 |
| 5 | $1.80 | $1.92 | -$0.12 |

Arguments in order: candidates, picks, extra final renders, cents per draft, cents per final render. Use whole US cents. The illustrative rates here are 6 and 15 cents, not a live quote. Going direct assumes no retries. If both routes have retries, count only the extra ones on the draft route when comparing savings.

Try `node budget.mjs 3 4 0 6 15` to see the input guard: four picks require at least four candidates.

[Walk through the image selection and cost calculation](https://api.nituan.cc/articles/en-image-budget?utm_source=github&utm_medium=code&utm_campaign=image-retry-budget&utm_content=en-20261217)

## Can my key see this model?

Set `NITUAN_API_KEY` in your local environment using a secret manager. Run the command with an exact model ID. Do not pass your key on the command line.

```sh
node model-check.mjs gpt-image-2.6-sunburst
```

The script sends one `GET https://api.nituan.cc/v1/models`. It never submits a prompt or prints the catalog.

| Exit code | Meaning | Next step |
| --- | --- | --- |
| 0 | Exact ID listed | Check the endpoint for the intended task. |
| 1 | No exact match | Check capitalization, the full suffix and your key's model group. |
| 2 | Check did not complete | Check the environment and network. For 401 check the key; for 429 wait before retrying. |

![A catalog match and a usable chat response are two separate checks.](access.webp)

For a chat model, the second check is a usable assistant message. For an image model, it is a returned image. Those requests may incur charges and are outside this example.

[Troubleshoot a successful catalog lookup followed by a failed chat request](https://api.nituan.cc/articles/en-model-access?utm_source=github&utm_medium=code&utm_campaign=model-check&utm_content=en-20261217)

## What does one extra turn send back?

Paste this example into a Node.js REPL. Each request has 600 new input tokens, including the fixed instructions. Each earlier question and answer adds another 300 when replayed. Compare the same five turns with full history and with only the last exchange retained.

```js
const inputs = keep => Array.from({length: 5}, (_, i) => 600 + 300 * Math.min(i, keep))
for (const keep of [4, 1]) {
  const turns = inputs(keep)
  console.log(turns.join(' + '), '=', turns.reduce((a, b) => a + b, 0))
}
```

Full history totals 6,000 input tokens; the one-exchange window totals 4,200. The fifth request alone changes from 1,800 to 900. These are illustrative counts, not measured usage. If the first question contained an order number, can your app still answer a reference to it on turn five? Verify that before shortening the window.

[Trace the four-turn baseline and separate input from output costs](https://api.nituan.cc/articles/en-chat-history-cost?utm_source=github&utm_medium=code&utm_campaign=history-window&utm_content=en-20261218)

## Did the translation keep both order references?

For plain templates with simple named fields, compare occurrences. A translator may move a field; silently dropping the second copy changes the message.

```js
const fields = text => (text.match(/\{[A-Za-z_][A-Za-z0-9_]*\}/g) ?? []).sort().join('|')
const original = 'Order {id} for {name}. Quote {id} when calling.'
console.log(fields(original) === fields('{name}, commande {id}. Rappelez le numéro {id}.')) // true
console.log(fields(original) === fields('{name}, commande {id}. Rappelez le numéro.')) // false
```

An equal list cannot tell whether the right field appears in the right sentence. This assumes valid, flat templates. For nested ICU messages, use the parser for your message format.

[Check the missing-date example and reject malformed fields before import](https://api.nituan.cc/articles/en-placeholder-check?utm_source=github&utm_medium=code&utm_campaign=placeholder-count&utm_content=en-20261218)

Run `node --test examples.test.mjs` for offline checks of all three standalone scripts. The tests use simulated API responses and never need a key.

Examples and illustrations by Nituan AI, prepared with AI assistance.

## License

The example and test code (`*.mjs`) is available under the [MIT License](LICENSE).
The images (`selection.jpg`, `access.webp` and `abort-flow.svg`) and Nituan AI branding are excluded from that license. Nituan AI reserves all rights in those assets. No trademark rights are granted.
