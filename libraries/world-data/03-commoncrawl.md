# World data: Common Crawl web crawl

- Source: data.commoncrawl.org index API; extract text, language+quality filter, dedup
- License: Free to use under Common Crawl terms; underlying pages keep own copyright - filter, do not republish raw
- NOT included: whole internet / copyrighted books / pirated text. Nobody can legally embed that; every big LLM filters licensed+public data like this.
- Size honesty: a 60-70B-param model needs roughly 1-2 trillion quality tokens (Chinchilla ~20 tokens/param) = several TB of cleaned text, and training RAM/compute far beyond one phone/PC. 1T-60T params cannot train or run in low RAM today: 60T params even at 1 byte/param = 60 TB just for weights. Scargox helpers (llmmemory, llmquantization, llmcputraining) compute this before you start.
- Pipeline: download -> extract text -> language filter -> quality filter -> dedup (llmdedup) -> tokenize (llmtokenizer) -> train.
- Attribution: keep a NOTICE file listing source + license for every shard you use.

## One-click Scargox (core + your data file)
```rust
import "llmoneclick"
text = read("world-data.txt")
model = llm(text, 512, 64, 8, 2)
print(llm_params(model), train(model, 300))
print(generate(model, "sawal. scargox kya hai. jawab."))
```
Export/share: save the trained text+recipe; model export size helpers in `llmexport`. Anyone with Scargox reruns the same few lines - no cloud needed.
