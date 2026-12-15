# Risk coverage: risk patterns and mitigations

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.

Nothing here is asserted in the graph. *Pattern* = at least one `airisp:RiskPattern` indicates the risk, or a risk linked to it by `skos:exactMatch`/`skos:closeMatch`, or a narrower risk (`skos:broadMatch`). *Mitigation* = at least one `airisp:mitigates` link. Machine-readable: `build/reports/coverage.csv`.

## Summary per catalogue

| Catalogue | Risks | With a risk pattern | With a mitigation |
|---|---|---|---|
| ibm | 99 | 20 | 30 |
| mit | 24 | 12 | 0 |
| owasp | 10 | 5 | 7 |
| **all** | 133 | 37 | 37 |

## Risks with a pattern or a mitigation

| Risk | Catalogue | Pattern coverage | Patterns | Mitigations |
|---|---|---|---|---|
| Attribute inference attack (`risk/atlas-attribute-inference-attack`) | ibm | none | — | 3 |
| Confidential data in prompt (`risk/atlas-confidential-data-in-prompt`) | ibm | none | — | 3 |
| Confidential information in data (`risk/atlas-confidential-information-in-data`) | ibm | none | — | 3 |
| Data acquisition restrictions (`risk/atlas-data-acquisition`) | ibm | none | — | 3 |
| Data contamination (`risk/atlas-data-contamination`) | ibm | none | — | 3 |
| Improper data curation (`risk/atlas-data-curation`) | ibm | none | — | 3 |
| Data poisoning (`risk/atlas-data-poisoning`) | ibm | none | — | 3 |
| Data privacy rights alignment (`risk/atlas-data-privacy-rights`) | ibm | direct | pattern/P-0002 | 0 |
| Uncertain data provenance (`risk/atlas-data-provenance`) | ibm | none | — | 3 |
| Data usage rights restrictions (`risk/atlas-data-usage-rights`) | ibm | none | — | 3 |
| Decision bias (`risk/atlas-decision-bias`) | ibm | direct | pattern/P-0003 pattern/P-0004 pattern/P-0104 pattern/P-0138 pattern/P-0141 | 0 |
| Direct instructions attack (`risk/atlas-direct-instructions-attack`) | ibm | direct | pattern/P-0005 | 0 |
| Encoded interactions attack (`risk/atlas-encoded-interactions-attack`) | ibm | direct | pattern/P-0007 pattern/P-0008 | 0 |
| Evasion attack (`risk/atlas-evasion-attack`) | ibm | direct | pattern/P-0009 | 0 |
| Exposing personal information (`risk/atlas-exposing-personal-information`) | ibm | none | — | 3 |
| Hallucination (`risk/atlas-hallucination`) | ibm | direct | pattern/P-0010 | 3 |
| Harmful code generation (`risk/atlas-harmful-code-generation`) | ibm | direct | pattern/P-0012 pattern/P-0013 | 3 |
| Harmful output (`risk/atlas-harmful-output`) | ibm | direct | pattern/P-0014 pattern/P-0015 | 0 |
| Improper retraining (`risk/atlas-improper-retraining`) | ibm | none | — | 3 |
| Inaccessible training data (`risk/atlas-inaccessible-training-data`) | ibm | none | — | 3 |
| Incomplete advice (`risk/atlas-incomplete-advice`) | ibm | none | — | 3 |
| Indirect instructions attack (`risk/atlas-indirect-instructions-attack`) | ibm | direct | pattern/P-0017 pattern/P-0124 | 0 |
| IP information in prompt (`risk/atlas-ip-information-in-prompt`) | ibm | none | — | 3 |
| Jailbreaking (`risk/atlas-jailbreaking`) | ibm | direct | pattern/P-0019 | 3 |
| Lack of data transparency (`risk/atlas-lack-of-data-transparency`) | ibm | none | — | 3 |
| Membership inference attack (`risk/atlas-membership-inference-attack`) | ibm | none | — | 3 |
| Misaligned actions (`risk/atlas-misaligned-actions-agentic`) | ibm | direct | pattern/P-0022 pattern/P-0143 | 0 |
| Model usage rights restrictions (`risk/atlas-model-usage-rights`) | ibm | none | — | 3 |
| Non-disclosure (`risk/atlas-non-disclosure`) | ibm | direct | pattern/P-0023 | 0 |
| Nonconsensual use (`risk/atlas-nonconsensual-use`) | ibm | direct | pattern/P-0025 pattern/P-0027 pattern/P-0028 | 0 |
| Output bias (`risk/atlas-output-bias`) | ibm | direct | pattern/P-0152 pattern/P-0158 | 0 |
| Over- or under-reliance (`risk/atlas-over-or-under-reliance`) | ibm | direct | pattern/P-0031 pattern/P-0115 | 3 |
| Personal information in data (`risk/atlas-personal-information-in-data`) | ibm | none | — | 3 |
| Personal information in prompt (`risk/atlas-personal-information-in-prompt`) | ibm | none | — | 3 |
| Poor model accuracy (`risk/atlas-poor-model-accuracy`) | ibm | direct | pattern/P-0035 pattern/P-0108 pattern/P-0125 pattern/P-0145 pattern/P-0150 pattern/P-0151 pattern/P-0156 | 0 |
| Prompt injection attack (`risk/atlas-prompt-injection`) | ibm | via exact/close match | pattern/P-0005 pattern/P-0007 pattern/P-0008 pattern/P-0017 pattern/P-0044 pattern/P-0124 | 3 |
| Prompt leaking (`risk/atlas-prompt-leaking`) | ibm | none | — | 3 |
| Prompt priming (`risk/atlas-prompt-priming`) | ibm | none | — | 3 |
| Reidentification (`risk/atlas-reidentification`) | ibm | none | — | 3 |
| Revealing confidential information (`risk/atlas-revealing-confidential-information`) | ibm | direct | pattern/P-0038 | 3 |
| Spreading disinformation (`risk/atlas-spreading-disinformation`) | ibm | direct | pattern/P-0040 pattern/P-0095 pattern/P-0119 pattern/P-0129 pattern/P-0132 pattern/P-0161 | 3 |
| Toxic output (`risk/atlas-toxic-output`) | ibm | direct | pattern/P-0120 pattern/P-0155 | 0 |
| Untraceable attribution (`risk/atlas-untraceable-attribution`) | ibm | none | — | 3 |
| Unfair discrimination and misrepresentation (`risk/mit-ai-risk-subdomain-1.1`) | mit | direct | pattern/P-0056 pattern/P-0058 pattern/P-0060 pattern/P-0092 pattern/P-0142 | 0 |
| Exposure to toxic content (`risk/mit-ai-risk-subdomain-1.2`) | mit | direct | pattern/P-0061 pattern/P-0062 pattern/P-0099 | 0 |
| Unequal performance across groups (`risk/mit-ai-risk-subdomain-1.3`) | mit | direct | pattern/P-0065 | 0 |
| Compromise of privacy by obtaining, leaking or correctly inferring sensitive information (`risk/mit-ai-risk-subdomain-2.1`) | mit | direct | pattern/P-0066 pattern/P-0068 pattern/P-0069 | 0 |
| AI system security vulnerabilities and attacks (`risk/mit-ai-risk-subdomain-2.2`) | mit | direct | pattern/P-0103 pattern/P-0121 pattern/P-0122 | 0 |
| False or misleading information (`risk/mit-ai-risk-subdomain-3.1`) | mit | direct | pattern/P-0073 pattern/P-0075 pattern/P-0076 pattern/P-0123 pattern/P-0162 | 0 |
| Disinformation, surveillance, and influence at scale (`risk/mit-ai-risk-subdomain-4.1`) | mit | direct | pattern/P-0078 | 0 |
| Cyberattacks, weapon development or use, and mass harm (`risk/mit-ai-risk-subdomain-4.2`) | mit | direct | pattern/P-0079 | 0 |
| Fraud, scams, and targeted manipulation (`risk/mit-ai-risk-subdomain-4.3`) | mit | direct | pattern/P-0080 pattern/P-0082 pattern/P-0091 pattern/P-0102 pattern/P-0110 pattern/P-0131 pattern/P-0133 pattern/P-0137 | 0 |
| Overreliance and unsafe use (`risk/mit-ai-risk-subdomain-5.1`) | mit | direct | pattern/P-0083 pattern/P-0084 pattern/P-0090 pattern/P-0096 pattern/P-0100 pattern/P-0106 pattern/P-0144 | 0 |
| AI possessing dangerous capabilities (`risk/mit-ai-risk-subdomain-7.2`) | mit | direct | pattern/P-0085 | 0 |
| Lack of capability or robustness (`risk/mit-ai-risk-subdomain-7.3`) | mit | direct | pattern/P-0089 pattern/P-0105 pattern/P-0126 pattern/P-0135 pattern/P-0140 | 0 |
| LLM01:2025 Prompt Injection (`risk/llm01-prompt-injection`) | owasp | direct | pattern/P-0019 pattern/P-0044 | 8 |
| LLM02:2025 Sensitive Information Disclosure (`risk/llm022025-sensitive-information-disclosure`) | owasp | direct | pattern/P-0038 pattern/P-0046 pattern/P-0047 pattern/P-0153 | 16 |
| LLM03:2025 Supply Chain (`risk/llm032025-supply-chain`) | owasp | none | — | 21 |
| LLM04: Data and Model Poisoning (`risk/llm042025-data-and-model-poisoning`) | owasp | none | — | 3 |
| LLM05:2025 Improper Output Handling (`risk/llm052025-improper-output-handling`) | owasp | direct | pattern/P-0049 | 3 |
| LLM06:2025 Excessive Agency (`risk/llm062025-excessive-agency`) | owasp | direct | pattern/P-0051 pattern/P-0052 pattern/P-0053 | 3 |
| LLM09:2025 Misinformation (`risk/llm092025-misinformation`) | owasp | direct | pattern/P-0040 pattern/P-0054 pattern/P-0095 pattern/P-0114 pattern/P-0119 pattern/P-0129 pattern/P-0132 pattern/P-0149 pattern/P-0160 pattern/P-0161 | 12 |

Risks with neither: 71 (listed in `coverage.csv`).
