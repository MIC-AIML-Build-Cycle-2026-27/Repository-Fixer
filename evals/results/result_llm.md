# Performance of llm on the 29 test samples (semgrep disabled)

| mode | model | deep_model | cases | precision | recall | fp_per_clean_pr | line_accuracy | json_validity | latency_p50_s | latency_max_s | tokens_per_pr | ai_status |  
|---|---|---|---|---|---|---|---|---|---|---|---|---|  
| static | - | - | 29 | 1.0 | 0.217 | 0 | 1.0 | - | 8.8 | 13.38 | 0 | disabled |  
| triage | qwen2.5-coder:7b | - | 29 | 1.0 | 0.826 | 0 | 0.632 | 1.0 | 41.58 | 175.58 | 802 | ok |  
| full | qwen2.5-coder:7b | qwen2.5-coder:7b | 29 | 0.88 | 0.957 | 0.14 | 0.5 | 1.0 | 70.19 | 1192.11 | 1602 | ok,unavailable |

Per-class precision / recall:

| class | static (-) | triage (qwen2.5-coder:7b) | full (qwen2.5-coder:7b) |  
|---|---|---|---|  
| code_injection | - / 0.0 | 1.0 / 1.0 | 1.0 / 1.0 |  
| command_injection | - / 0.0 | 1.0 / 0.667 | 0.75 / 1.0 |  
| hardcoded_secret | 1.0 / 1.0 | 1.0 / 1.0 | 0.833 / 1.0 |  
| insecure_config | - / 0.0 | - / 0.0 | - / 0.0 |  
| insecure_deserialization | - / 0.0 | 1.0 / 1.0 | 1.0 / 1.0 |  
| path_traversal | - / 0.0 | 1.0 / 0.667 | 1.0 / 1.0 |  
| sql_injection | - / 0.0 | 1.0 / 1.0 | 1.0 / 1.0 |  
| ssrf | - / 0.0 | 1.0 / 1.0 | 0.5 / 1.0 |  
| weak_crypto | - / 0.0 | - / 0.0 | 1.0 / 1.0 |  
| xss | - / 0.0 | 1.0 / 1.0 | 1.0 / 1.0 |