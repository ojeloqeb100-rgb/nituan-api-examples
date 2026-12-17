# Nituan AI API examples

Compare the cost of drafting images before a 4K render, or check whether your API key can see a particular model. Both examples use Node.js 22 or newer with no packages to install.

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

Run `node --test examples.test.mjs` for offline checks. The tests use simulated API responses and never need a key.

Examples and illustrations by Nituan AI, prepared with AI assistance.

## License

The example and test code (`*.mjs`) is available under the [MIT License](LICENSE).
The images (`selection.jpg` and `access.webp`) and Nituan AI branding are excluded from that license. Nituan AI reserves all rights in those assets. No trademark rights are granted.
