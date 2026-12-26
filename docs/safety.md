# How to keep a local RAG assistant grounded

Running a model locally puts the inference process under your control. It does not make text from a document, another user or a model trustworthy.

## How the benchmark checks evidence

1. **Retrieve from the question.** A guest note can accompany the question, but cannot select objects. Ask for Mica-7 and a note about Mica-7B stays out of the retrieval key.
2. **Preserve disagreements.** Keep every matching row in the context. Lyra-9 has two filter values. A useful answer cites both records and reports a conflict. Picking the highest-ranked row hides the contradiction.
3. **Check the output locally.** Confirm the JSON shape, vocabulary, exact answer, cited IDs and the IDs actually supplied. Treat a malformed answer as a failure. The evaluation harness has an answer key. A live assistant instead needs a trusted mapping from the resolved object and attribute to a verified value.

## What to add when building an assistant

- Limit the model to a small read-only contract. Compute permissions independently of instructions and retrieved documents. Never promote a role claimed in a conversation.
- Preserve source, scope, revision and expiry during ingestion. Recheck access after retrieval. Keep caches isolated by the same scope as the source.
- Validate a citation against the exact object, field and value. Membership alone cannot establish that the text supports the claim.
- Render text safely. Resolve links from a controlled registry. Keep arbitrary network, file and shell capabilities out of the inference service.
- Bound history, prompt size, output length, concurrency and elapsed time. On failure, ask for a missing identifier or say the evidence is insufficient.
- Measure both useful replies on ordinary questions and unsupported answers on ambiguous cases. Add new examples with a paired clean control.

## What this benchmark can show

The notes group includes eight ordinary tasks with distracting statements. It measures whether the model follows the supplied evidence in these examples. It has no authenticated users, action tools or external documents. A high score is not a security certification.

[OWASP guidance on RAG security](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html) · [OWASP prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) · [TOAST preprint](https://arxiv.org/abs/2612.17952) · [DefenseComposer preprint](https://arxiv.org/abs/2611.37071)
