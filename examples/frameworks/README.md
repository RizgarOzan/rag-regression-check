# Export Haystack or LlamaIndex rankings

Use these functions inside an existing evaluation script. They read public
object fields and do not import either framework. Use one framework for
both runs and keep the same query IDs, labels and document granularity.

## Haystack

[DocumentRecallEvaluator.run](https://github.com/deepset-ai/haystack/blob/ec258fcb9d152cf5cc2fd0e3ce19c053dfd8ec72/haystack/components/evaluators/document_recall.py)
takes two lists of document lists. Capture them before you calculate the
aggregate. Use stable Document.id values for the labels and hits. Content
matching or an ID stored in metadata needs a different mapping.

```python
from examples.frameworks.export import haystack, save

rows = [
    haystack(qid, gold, hits)
    for qid, gold, hits in zip(query_ids, ground_truth_documents, retrieved_documents, strict=True)
]
save(rows, "candidate.json")
```

## LlamaIndex

Keep the [RetrievalEvalResult](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/evaluation/retrieval/base.py)
object for each query. Pair each result with the original evaluation ID.
The snippet assumes results are in input order. For concurrent jobs,
carry the ID through each task instead of using completion order.

```python
from examples.frameworks.export import llama_index, save

rows = [llama_index(qid, result) for qid, result in zip(query_ids, results, strict=True)]
save(rows, "candidate.json")
```

Save the accepted run as `baseline.json` and use [the PR recipe](../pull-request).
If a retriever returns chunks, label chunks consistently or map both sides
to stable document IDs and remove duplicates in rank order. The action
rejects repeated IDs. Use opaque IDs since these do appear in the JSON.

Run `python3 -m unittest -v test_frameworks` from the checkout to test both
mappings against small stand-ins. These tests do not load either SDK.
