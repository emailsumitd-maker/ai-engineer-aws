- Chapter 3: Check the action names yourself: The Marketplace actions are listed in AWS's model-access documentation as needed for the identity that makes the **first** invocation of a model (https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html). The Bedrock action names above are the ones the Converse API uses (Converse calls are authorised by `bedrock:InvokeModel`; streaming by `bedrock:InvokeModelWithResponseStream`). If a call is denied, the error message names the exact missing action, which is the quickest way to refine a policy.
- Chapter 13: CHECK: the middleware imports: The middleware classes and the `wrap_tool_call` decorator are documented under `langchain.agents.middleware`; the tools page uses exactly this decorator for the error-handling pattern above. `ToolMessage` is imported from `langchain_core.messages`, where it has always lived. If an import fails, the error names the missing symbol; search the API reference https://reference.langchain.com/python/ for its current home.
- Chapter 13: CHECK: the fake model: `GenericFakeChatModel` is a documented testing class, but it does not implement `bind_tools`, so the subclass above adds it. This pattern is common in the community; I have not run it. If `create_agent` complains about a missing method or attribute, the error names it; add a stub with the same name.
- Chapter 15: CHECK: switching models inside a step: The docs show `handler(request.override(model=other_model, tools=subset))`, so overriding the model is supported. They do not state whether a model you override must already have tools bound. `create_agent` binds tools to the request's model at call time as far as I know. If the first step errors about tools, build the two models with `.bind_tools(CVE_TOOLS)` and pass them as above. You can always drop `cheap_planner_strong_writer`; it only saves money.
- Chapter 15: CHECK: result object: The page I read says that with `version="v2"` the result carries `.interrupts`, and the final state is read from the result's value. I used `result.value["messages"]` for the final message list, following the streaming page's note that v2 `invoke()` returns an object with `.value` and `.interrupts`. If your installed version returns a plain dictionary instead, use `result["messages"]` and look for pending interrupts in `result["__interrupt__"]`.
- Chapter 16: CHECK: embedding class and fields: `BedrockEmbeddings` is the `langchain-aws` embeddings class; the long-term memory page says the index `embed` can be a function or a LangChain embeddings object and shows `IndexConfig(embed=..., dims=...)`. I did not see the `fields` argument documented on the page I read; it selects which parts of the value are embedded. If it is rejected, remove it (the default embeds the whole value).
- Chapter 16: CHECK: import path: The package is installed as `langgraph-checkpoint-aws`; I believe the importable module is `langgraph_checkpoint_aws`, but the package page I read did not show the import line. If the import fails, run `uv run python -c "import langgraph_checkpoint_aws"` and read the error, or check the package's README for `DynamoDBSaver`.
- Chapter 18: CHECK: details I could not confirm: `CodeInterpreter(region=...)`, `.start()`, `.stop()`, `AgentCoreSandbox(interpreter=...)`, `upload_files([(name, bytes)])` and `create_deep_agent(model=..., backend=..., system_prompt=...)` are taken from the package page's examples. Which regions support the service, the exact IAM actions and the price were not stated on the pages I could read. The import `bedrock_agentcore.tools.code_interpreter_client` comes from that same page.
- Ch17: Langfuse `CallbackHandler` import path (`langfuse.langchain`) varies by SDK version; confirm against current Langfuse docs. `LANGSMITH_PROJECT` not on the page read; confirm.
- Ch18: Deep Agents `permissions` rule fields (`operations`, `paths`, `mode`) are from the overview page; the operation names "read"/"write" were assumed. Confirm in the permissions docs.
- Ch18: AgentCore Code Interpreter session price not found on the pages read; the IAM action list is best-effort (AccessDenied names the missing action).
- Ch22: S3 Vectors `$in`/`$and` filter operators were not confirmed on the LangChain page (only `$eq` shown); `get-index`/`list-indexes`/`delete-index` CLI options not read; the 1 - distance score conversion for cosine should be checked against a real run.
- Chapter 25: `graph.get_graph().draw_mermaid()` method name; default `recursion_limit` (1,000 on graph page vs 9,999 on create_agent page).
- Chapter 26: `RemainingSteps` import path (`langgraph.managed`); `max_concurrency` config key; `Send` import from `langgraph.types`.
- Chapter 27: how newer streaming interfaces report interrupts; EPSS daily file publishing time; current ATT&CK file size; `DynamoDBSaver` constructor arguments.
- Chapter 29: AgentCore Memory docs URL; LangGraph store backend names for lessons (see Chapter 16).
- Chapter 30: exact shapes of LangGraph v2 stream chunks (LangGraph 1.1+); `version="v2"` argument to `stream`; API Gateway and CloudFront streaming/timeouts.

## Chapter 33 (AgentCore tour)
- `BedrockAgentCoreApp`, `app.entrypoint(func)` as a plain call and `app.run()` (docs excerpt shows the decorator form `@app.entrypoint`; confirm `run()` and the call form on the current quickstart).
- `agentcore invoke --runtime agent --payload ...` quoting on PowerShell 5.1 vs 7.
- AgentCore Memory LangGraph integration: package and API names (the overview page lists LangGraph; the Memory page excerpt gave no API names).
- AgentCore Policy: enforcement modes, default-deny statement, Dogwood vs Cedar syntax (the page names permit/forbid; no policy text example was available).
- Pricing and Regions for each AgentCore service; Strands Box template names.
- Exact resources created by the first CDK bootstrap on deploy.

## Chapter 37 (Guardrails)
- Whether `PROMPT_ATTACK` output strength must be `NONE` for your tier (CloudFormation filter reference).
- Python class names in `aws_cdk.aws_bedrock` L1 constructs (`CfnGuardrail`, `ContentFilterConfigProperty`, ...) against the installed CDK version.
- The exact LangChain argument name for attaching a guardrail to the Bedrock chat class.
- The IAM action name and resource form for `bedrock:ApplyGuardrail`.
- Pricing and billing unit of each policy type.
- Which policy types require the Standard tier.
- Chapter 38: Three things to check yourself (CHECK): An account can hold **only one** IAM OIDC provider per URL: if you or a colleague already made the GitHub one, pass its ARN with `-c github_provider_arn=...` so the stack does not try again. The CDK page for its own `OpenIdConnectProvider` says it is kept for backward compatibility and points to a newer class; the stack uses the CloudFormation-level `CfnOIDCProvider` instead, and I did not confirm whether a thumbprint is still required for GitHub: read AWS's current page on OIDC providers. And the role name pattern for CDK's bootstrap roles uses the **default qualifier** `hnb659fds`; if you bootstrapped with another, change it.

## Chapter 38 (Pipeline)
- Current major versions of `actions/checkout`, `actions/setup-python`, `actions/setup-node`, `actions/upload-artifact`, and the pinned commit of `aws-actions/configure-aws-credentials`.
- CDK default bootstrap qualifier (`hnb659fds`) and whether your account used another.
- GitHub `sub` claim formats for environments, branches and pull requests (GitHub OIDC guide).
- Strands: approval, persistence, streaming; the default model and Region; `BedrockModel` arguments.
- GitHub Actions free allowance and prices for your plan.

## Chapter 39 (Text-to-SQL on Athena)
- CDK class names and properties in `aws_cdk.aws_athena` (`CfnWorkGroup`, `WorkGroupConfigurationProperty`, `BytesScannedCutoffPerQuery`, `EnforceWorkGroupConfiguration`, `RecursiveDeleteOption`) and `aws_cdk.aws_glue` (`CfnDatabase`, `CfnTable`, `TableInputProperty`, `StorageDescriptorProperty`, `SerdeInfoProperty`) against your CDK version.
- That Athena's SQL engine for the default workgroup uses Trino function names (`date_diff`, `date`), as the prompt notes assume.
- The IAM actions needed for Athena + Glue + S3 reads (a first query may need `glue:GetPartitions`, `s3:GetBucketLocation`).
- Verified (pricing page, Dec 2026): $5 per TB scanned, rounded up to the nearest MB, 10 MB minimum per query, no charge for failed queries, cancelled queries billed for data scanned. Verified (workgroup docs): per-query limit 10 MB to 7 EB, query cancelled when exceeded. A DuckDB-engine workgroup accepts but does not enforce `BytesScannedCutoffPerQuery` (Athena docs); this chapter uses the default SQL engine.
- Names and features of BigQuery, Synapse serverless, Snowflake and Databricks query features (the "elsewhere" box).

## Chapter 40 (SageMaker AI, fine-tuning, LoRA)
- Verified in the developer guide (Dec 2026): SFT data formats (`messages`, or `system`/`prompt`/`completion`), LoRA hyperparameters and ranges (rank 8 to 128), `SFTTrainer` example with `model_id`, `train_data`, `hyperparameters`; serverless / training jobs / HyperPod options; supported-model table (model ID examples). The guide's page does not give a minimum dataset size.
- Not verified: that `SFTTrainer` needs no extra arguments (role, Region, output location) in your SDK version; the exact model ID you pick; per-token training prices (Model Customization tab); whether a Studio domain is required for the console path and its storage charges.
- Bedrock fine-tuning: the supported-models page lists Amazon Nova models in us-east-1 and us-west-2 when checked; use `list_foundation_models(byCustomizationType="FINE_TUNING")` (script 05) for your Region.
- SageMaker AI maintenance list (June 2026): Ground Truth, Clarify, Model Monitor, Debugger, A2I and others; confirm replacements.
- Memory rule of thumb (12 bytes per trained number: 2 weight, 2 gradient, 8 optimiser state; 2 bytes per frozen number) is a common approximation, not an AWS figure.

## Chapter 41 (other frameworks)
- Facts taken from project pages in Dec 2026: DSPy site (version 3.5.0, Python 3.10+, MIT, optimisers BootstrapFewShot/MIPROv2/GEPA); OpenAI Agents SDK docs (agents, handoffs, guardrails, sessions, tracing; Python 3.9+); CrewAI docs (Flows and Crews; Python 3.10 to 3.13); Microsoft devblogs and InfoQ (Agent Framework successor to Semantic Kernel and AutoGen, 1.0 in April 2026); LlamaIndex docs (Workflows, LlamaParse; a third-party report that the TypeScript edition was deprecated in March 2026).
- Not verified: current version numbers (all move fast); the decorator names `@tool` (LangChain, Strands) and `@function_tool` (OpenAI Agents SDK); Strands feature claims; the exact date and wording of the AWS maintenance entry for Bedrock Agents (see Chapter 33 item).
- The ToyLM in `minidspy.py` is a toy for showing the optimiser loop; no claim is made about real DSPy gains.

## Chapter 42 (field toolkit)
- Everything is arithmetic and offline code written for the book; prices and salaries are invented examples. Pointers to the Bedrock pricing page, the AWS Pricing Calculator and Cost Explorer docs were not re-fetched in this pass; check the URLs before you rely on them.
- The 469-case figure quoted from Chapter 36 must still match that chapter's table.

## Chapter 43 (Streamlit chat page)
- Streamlit facts from its docs (Dec 2026): chat elements exist as named; session state is per browser tab and lost on reload, brief disconnects keep it; configuration precedence config.toml files, then `STREAMLIT_*` environment variables, then command-line flags; AppTest exists for headless tests.
- Not verified here: the default port 8501 (widely known; the docs page fetched did not state defaults), the exact `st.status` `update(label=, state=)` signature, `st.rerun`, `st.query_params` behaviour in your installed version, and the whole of `app/streamlit_app.py` (Streamlit is not installed in the build environment; the file is syntax-checked only). Run it once and fix what your version dislikes.

## Chapter 44 (responsible AI, governance)
- Law and standards summarised from web results of Dec 2026 and must be re-checked by your legal/privacy team: EU AI Act Digital Omnibus (high-risk Annex III to 2 Dec 2027, Annex I to 2 Aug 2028; Article 50 mostly unchanged, some marking duties to 2 Dec 2026; sources disagree on status wording: confirm that the Omnibus is adopted and in force); India DPDP Rules 2025 (notified Nov 2025; 18-month phase-in; rights provisions from about 13 May 2027 per several law-firm summaries, while one summary says rights apply at once; 90-day response period; 72-hour breach notice mentioned by one source); NIST AI RMF (Govern, Map, Measure, Manage) and AI 600-1 (July 2024, twelve risks); ISO/IEC 42001:2023.
- `MemoryAdmin` was tested against a stand-in store with `search/delete` and items having `key`, `value`, `created_at`. The real LangGraph store's method names and item attributes (`search(namespace_prefix, limit=)`, `delete(namespace, key)`, `.key`, `.value`, `.created_at`) were not run here.
- Checkpoint and trace deletion for a person is described, not implemented.

## Chapter 45 (capstone acceptance)
- The launch-day table lists commands from other chapters; script names (`ch37/03_apply_live.py`, `ch34/05_call_deployed_api.py`, `ch36/07_live_compare.py`, `scripts/check_env.py --call`) exist in the repository but none of the AWS steps was run in the build environment.
- The old `AieWeb` stack (static site for the removed Vue page) is not part of the launch table; remove `infra/stacks/web_stack.py`, `infra/app_web.py` and `web/` from the repository at the final clean-up.
- The lab API is plain HTTP behind a load balancer: tokens cross the network unencrypted. Stated in the chapter; a domain and certificate are the fix.

## Chapter 46 (capstone mapper)
- `scripts/make_mapper_cases.py` was never run against the real ATT&CK file in the build environment; its logic is tested on a small bundle shaped like the real one. Check the STIX `relationship` fields (`relationship_type`, `source_ref`, `target_ref`, `description`) against the real file and the STIX 2.1 spec.
- The model-backed mapper (`mapper_live.py`, `ch46/04_live_mapper.py`) needs `langchain-aws` and Bedrock; only its loop was tested, with a fake model.

## Appendix F (certification map)
- AIF-C01 and AIP-C01 domain names and weights were read from the AWS exam guide pages (18 Dec 2026). The AWS page did not state the AIF-C01 duration in the guide, but the certification page lists 90 minutes / 65 questions / 100 USD.
- MLA-C01 domain areas are named without weights: the guide page for MLA-C01 could not be fetched. Verify the four domain names and weights in the current guide before relying on them.
- The mapping of chapters to domains is the author's judgement, not an AWS statement.

## Chapter 22 (filter order)
- Whether the S3 Vectors query applies a metadata filter before or after the nearest-neighbour step was not confirmed against the service documentation. The chapter teaches a test that settles it for your store.
