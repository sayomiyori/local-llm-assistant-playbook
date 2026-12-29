# Can an edited answer leak a test question into training?

Yes. Removing duplicate JSON lines misses a dialogue when someone changes the assistant's wording or writes another follow-up. Compare the ordered user turns before fitting an adapter. Keep both sets local.

Run the [offline checker](../tools/split_check.py) from the project root with Python 3.12. The example uses fictional labels. It does not open a model, modify the inputs or call an API.

```sh
python -B tools/split_check.py --demo
```

Consider a training conversation about the second star in a list. The reader asks for the name and then asks for the spelling in reverse. An evaluation author reuses the first question alone, and also writes the two questions with different capitalization. Both tests overlap that training example. A question about a different list passes this particular check.

```text
Reused train=1 holdout=2 train_duplicates=0 holdout_duplicates=0 same=1 train_prefix=0 holdout_prefix=1 shared_openings=0
Separate train=1 holdout=1 train_duplicates=0 holdout_duplicates=0 same=0 train_prefix=0 holdout_prefix=0 shared_openings=0
```

## Bring two local files

Use only material you are allowed to process. Keep private data outside the repository. The command accepts two UTF-8 JSONL files, with one JSON object per line. This small text-only format keeps review notes and scoring guidance out of the model input.

**Training file** · Each object has one `messages` array with alternating `user` and `assistant` messages. End with a complete reply. Each message contains only `role` and `content`. Review questions and answers before export. A row with extra fields such as `topic` or `status` fails validation. The checker cannot infer approval from the shape of the file.

```json
{"messages":[{"role":"user","content":"Which star comes second, Luma or Fenn?"},{"role":"assistant","content":"Fenn."},{"role":"user","content":"Spell its name backwards."},{"role":"assistant","content":"nneF."}]}
```

**Holdout file** · Use one `prompts` array for the ordered user turns in each evaluation conversation. Keep reference answers and rubrics elsewhere.

```json
{"prompts":["Which star comes second, Luma or Fenn?"]}
```

```sh
python -B tools/split_check.py ../reviewed.jsonl ../holdout.jsonl
```

In this example, `holdout_prefix 1 1` identifies training row 1 and holdout row 1. The command returns 1. Replace the overlapping test with an independently designed case, or remove that training family and rerun the check. Freeze the split before comparing models.

## Reading the result

| Output | Meaning |
| --- | --- |
| `train_duplicate`, `holdout_duplicate` | Same sequence of user turns in two rows of one file. The two numbers are the first and repeated line in that file. |
| `same` | A complete user sequence occurs in both files. Assistant wording has no effect. |
| `holdout_prefix` | A complete evaluation conversation appears at the start of a longer training conversation. |
| `train_prefix` | A complete training conversation appears at the start of a longer evaluation conversation. |
| `shared_openings` | A count of other distinct holdout paths that start with a known training turn but diverge later. Inspect for common greetings or shared tasks. This signal alone does not fail the check. |

The checker folds case, normalizes Unicode to NFC and collapses whitespace within a turn. It keeps punctuation and turn boundaries. For example, `N-1` and `N1` stay distinct. Case folding can merge identifiers that have different meanings in a particular catalogue. Review those matches manually.

Each distinct holdout sequence gets at most one overlap finding, in the order `same`, `holdout_prefix`, `train_prefix`. The last case reports the longest matching training prefix. Counts cover the full files. The first ten findings also show one-based row numbers, training first for cross-file findings. No prompts or replies are printed.

- Exit 0 means no exact duplicate or complete prefix was found. The separate `--demo` command returns 0 when it detects the expected examples.
- Exit 1 means at least one duplicate or overlap needs review.
- Exit 2 indicates invalid arguments, inaccessible files or invalid data. Empty files, blank lines, duplicate JSON keys, empty text, more than 64 question turns per row and lines over 1 MiB including the newline are rejected.

This check cannot detect every paraphrase, translation, reordered conversation or response copied between unrelated questions. It also cannot confirm permissions, remove personal data or judge the truth of a reply. Group revisions and translations of a task on one side of the split and review the closest cases. A clean split is one part of a [comparison against a frozen baseline](faq.md#when-should-i-fine-tune-instead-of-adding-retrieval). [Regression tests](../test_split_check.py)
