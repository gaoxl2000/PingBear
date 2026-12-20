# 方向追踪：结构化信息抽取与专用小模型（IE 管线）

> 2026-12-21 用户确认：IE 成为新主攻，多模态视觉降为追踪；拆分合并按审视建议执行。
> 本文件是六方向（A–F）的追踪规格：锚点、survey 问句、进展信号、噪声排除。
> 自动科研提案的主攻配置在 `配置/自动科研关注.json`（id: structured-ie-specialist-small-models）。
> 视觉侧继续由 `研究脉络/实时多模态视觉.md` 承载；visual-evidence 脉络是本管线文档/版面 IE 的上游。

## 结构决议（2026-12-21）

- **G（Agent/harness 与 RSI 交叉）不独立成方向**：agentic 合成并入 B；harness 自优化留在现有 RSI/Harness 追踪，用"agentic 合成"交叉关键词关联。
- **B/C 锚点归属**："造什么数据"归 B，"怎么更新权重"归 C。GRAPE、ADELIE、Distilling Step-by-Step 归 B（数据侧），C 交叉引用；rationale 蒸馏拆为数据采集（B）与训练目标/学生拟合（C）。
- **D/F 锚点归属**：测量有效性归 D，输出合法性与流水线归 F。JSONSchemaBench、promptfoo/Langfuse/Inspect 归 D；F 专注约束解码引擎与编排缓存。
- **执行依赖**：D 先行（C 的可验证奖励与 E 的接受判定都依赖 D 的度量）；A/B/C 并行；E/F 随后。
- **E 限定实验场**：以 IE 任务为主要实验场，防止漂成通用 APO 研究。
- **D 漂移守卫**：忠实/幻觉子 track 保持"服务于抽取校验"的工具性定位，不展开成通用幻觉研究。

---

## A. 结构化信息抽取（IE）方法

- **方向定位**：从噪声/非结构化文本抽取结构化字段或对象的方法。追：schema 引导、两阶段/分解抽取、源锚定、null 弃权、小模型 IE、噪声鲁棒。不追：开放生成、无结构化输出的纯 span 刷榜、通用问答。
- **子方向 + 锚点**：
  - schema/code-style 引导：GoLLIE、PromptNER、UIE SSI、CodeIE、InstructUIE、NuExtract（Qwen2.5-3B）、MeXtract（2510.06889）、ELMTEX（2502.05638）
  - 两阶段/分解：ChatIE（2302.10205）、G&O（2402.13364）、Let Me Speak Freely（2408.02442）
  - 小模型/蒸馏：GLiNER（2311.08526）、UniversalNER（2308.03279）、GNER（2402.16602）、Extract-0（2509.22906）；GRAPE、Distilling Step-by-Step 见 B（数据侧归属）
  - 源锚定：LangExtract（Google，char_interval）、gTrex（2612.09958，确定性引文校验）
  - 弃权/噪声：R-Tuning、MultiOCR-QA（2502.16781）
  - **文档/版面 IE（新增，接 visual-evidence 脉络）**：版面感知抽取、OCR/版面图/VLM 按题路由、多区域证据连接用于字段抽取；与 `研究脉络/实时多模态视觉.md` 第一条脉络互为上下游
- **领域当前水平**：小模型（0.5–3B）schema SFT 可匹敌/超大模型 prompting；纯抽取逐字见源已成熟，受控摘要仍是难点；源锚定走向确定性校验。
- **HF 关键词**：information extraction, structured extraction, schema-guided extraction, generative NER, event argument extraction, source grounding, extractive abstention, NuExtract, GLiNER, document information extraction
- **survey 问句**：「小模型（≤3B）单阶段结构化抽取（含受控摘要），源锚定+null 弃权，2025–2026 超 NuExtract/Extract-0 的方法？噪声/OCR 文本适用性？」
- **工程对象**：NuMind（NuExtract）、Google LangExtract、IE 专用小模型发布。
- **实质进展信号**：标准基准上超锚点的新 SOTA；新源锚定/弃权机制；新噪声 IE 基准；输出格式（JSON/code-style/标记）消融新证据。
- **噪声排除**：无结构化对象输出的纯 NER 刷榜、开放域问答。

## B. 数据合成 / 数据工厂

- **方向定位**：为抽取/指令任务合成训练数据的范式、覆盖控制、负例/难例、质量过滤选样、rationale 蒸馏。追：taxonomy 驱动、正负成对、选样器、学生拟合蒸馏、泄漏检测。不追：无结构化标签的通用闲聊合成、纯图像/视频生成。
- **子方向 + 锚点**：
  - taxonomy 引导：Simula（2603.29791，seedless+taxonomy map+metaprompt+dual-critic；开源 simula-gen）、AgentInstruct、Evol-Instruct、Self-Instruct
  - 负例/难例：GNER 负采样、C-ICL（2402.11254）、GPT-RE（2305.02105）
  - 质量过滤选样：DEITA（2312.15685，complexity/quality/diversity 三轴）、AlpaGasus（2307.08701）、IFD/Cherry/Superfiltering、LESS、GRAPE（2502.04194）
  - 覆盖/多样性：FAC Synthesis、PersonaHub
  - rationale 数据采集：Distilling Step-by-Step（2305.02301）、Orca 2（2311.11045）、capacity gap（2502.08606）（训练目标/学生拟合侧见 C）
  - 偏好数据：ADELIE（2405.05008）（DPO 训练侧见 C）
  - **agentic 合成（原 G 并入）**：AgentInstruct、Simula seedless agentic 范式；harness 自优化部分留在现有 RSI/Harness 追踪
- **领域当前水平**：taxonomy+独立轴（coverage/complexity/quality）机制设计成主流；质量>数量（过滤小胜全量）；学生拟合蒸馏优于最强教师蒸馏。
- **HF 关键词**：synthetic data, data synthesis, taxonomy-guided generation, seedless, negative sampling, hard negative, data selection, quality filtering, rationale distillation, Simula, DEITA, agentic data synthesis
- **survey 问句**：「结构化抽取训练数据合成，taxonomy 驱动+正负成对+质量过滤+学生拟合蒸馏，2026 超 Simula/DEITA 的覆盖控制与选样？合成泄漏/模板坍缩如何检测？」
- **工程对象**：simula-gen（Mercity）、Argilla Distilabel、NeMo Curator、DataDreamer。
- **实质进展信号**：新合成范式提升负例/边界覆盖或选样效率；学生拟合蒸馏新证据；合成泄漏/近重复检测新方法；agentic 合成新范式。
- **噪声排除**：无结构化标签的纯文本生成、与抽取无关的多模态合成。

## C. 模型训练 / 后训练（SFT→RL）

- **方向定位**：把小模型训成专用抽取器的后训练方法。追：SFT/PEFT、RLVR/GRPO 可验证奖励、奖励设计/防 hacking、DPO、prompt-权重协同、跨尺寸迁移。不追：通用 RLHF 对齐、与结构化抽取无关的推理增强。
- **子方向 + 锚点**：
  - SFT/PEFT：QLoRA、PEFT+结构化输出（2601.17898）
  - RLVR/GRPO：Extract-0（2509.22906）、LA-RL（2607.23420，奖励=质量+格式+首轮正确）、EAGER（2609.29230，细粒度可验证奖励+Schema-Contrastive Advantage Estimation）、SCRIBES（facebookresearch）
  - 奖励/防 hacking：程序化奖励+规则反馈（AWS SageMaker、Red Hat Training Hub）；字段级 F1+可解析门（度量定义依赖 D）
  - DPO：ADELIE（2405.05008，数据侧见 B）
  - 蒸馏训练目标/学生拟合：GRAPE、Distilling Step-by-Step（数据侧见 B）、capacity gap
  - prompt-权重协同：BetterTogether（2407.10930）、mmGRPO（2508.04660）
  - 跨尺寸迁移：PromptBridge（2512.01420，Model Drifting）、S2LPP（2505.20097，同族偏好一致）
- **领域当前水平**：SFT 冷启动→GRPO 成 IE 专用模型标准路线；可验证（程序化）奖励替代 LLM 裁判以避自我偏好与 hacking；稀疏奖励 advantage collapse 是已知难点。
- **HF 关键词**：GRPO, RLVR, verifiable reward, reward hacking, LoRA, QLoRA, DPO, post-training, information extraction reinforcement, small model distillation
- **survey 问句**：「小模型抽取 SFT→GRPO，无 LLM 可验证奖励（字段 F1+源锚定+格式门），2026 防 reward hacking 与稀疏奖励 collapse 的新方案？跨尺寸迁移注意什么？」
- **工程对象**：veRL/OpenRLHF/TRL、AWS SageMaker RLVR、Red Hat Training Hub。
- **实质进展信号**：IE 专用 RLVR 新奖励设计；防 hacking 新方法；小模型跨尺寸迁移新证据；advantage collapse 新解法。
- **噪声排除**：通用 RLHF 对齐、无 IE 结构的数学/代码推理 RL。

## D. 测评 / 计量（模型无关）

- **方向定位**：无唯一答案的结构化抽取如何可信测评。追：语义匹配、分解准召、忠实/幻觉、多参考、judge 校准、约束遵循、确定性校验、测量协议。不追：开放生成主观评测、与抽取无关的通用 benchmark。
- **漂移守卫**：忠实/幻觉子 track 文献量大，保持"服务于抽取校验"的工具性定位。
- **子方向 + 锚点**：
  - IE 语义匹配：REGen（2502.16838，三级匹配）、GeNERscore（WNUT 2026/2026.wnut-1.9，soft P/R+unsupported rate）、CaRB（multi-match）、RAEE（2410.09418）/BEMEAE（2025.naacl-long.295）、SQC-Score（源补全）、Schema-Guided Hierarchical IE（2608.06167）、Generative RE eval（2402.10744）
  - 分解准召：DeCE（EMNLP 2025）、LongRecall、claim 分解成本（AACL 2026）
  - 忠实/幻觉：TRUE/SummaC/HHEM、小 NLI（nli-deberta-v3-base，CPU）、FaithLens、HallDetect（INLG 2026）、Elenchus（per-claim+append-only 日志）、VERITYGATE（2610.00833）
  - 多参考：ARGENT/GEM 2025
  - judge 校准：κ 通缩、MVVP 协议、Rogan-Gladen 去偏、G-Eval、Prometheus、位置偏差
  - 测量协议：Ranked by the Matcher（2609.01671，协议可反转排序）
  - 约束遵循：LIFEBench（2505.16234）、FollowBench（2310.20410）、StructEval/SOB、JSONSchemaBench（2501.10868）（F 交叉引用）
- **领域当前水平**：exact match 系统性低估，语义级+源锚定成共识；分解到 claim/要素级+小 NLI 蕴含替代整体相似度；judge 须报 κ 而非原始一致率、先定测量协议。
- **HF 关键词**：extraction evaluation, semantic matching, soft precision recall, faithfulness, hallucination detection, NLI entailment, claim decomposition, LLM-as-judge calibration, Cohen kappa, generative NER evaluation, measurement protocol
- **survey 问句**：「无唯一答案结构化抽取测评，少 LLM、模型无关，claim 分解+小 NLI+源锚定+多参考 soft 准召，2026 进展？小 NLI 对中文/噪声文本蕴含准确率？测量协议新共识？」
- **工程对象**：Elenchus、promptfoo、Langfuse、Inspect、小 NLI 模型（DeBERTa 系）。
- **实质进展信号**：与人工一致率更高的 IE 指标；中文/噪声小 NLI 新模型；judge 去偏新方法；测量协议新共识。
- **噪声排除**：开放生成主观偏好评测、纯 BLEU/ROUGE、与结构化抽取无关的通用 benchmark。

## E. Prompt 优化 / 自动科研（APO）

- **方向定位**：错误驱动的 prompt/指令自动优化与迭代纪律，**以 IE 任务为主要实验场**。追：候选生成、接受判定、失败聚类、反膨胀、held-out、示例选择/排序、问题设计。不追：一次性 prompt 技巧。
- **子方向 + 锚点**：
  - 错误驱动 APO：GEPA（ICLR 2026 Oral，gepa-ai）、ProTeGi、OPRO（2309.03409）、DSPy MIPROv2/SIMBA
  - 失败分类学：AdaMAST/MAST（2503.13657）
  - 反膨胀：TextReg
  - held-out 纪律：STEVE、Lumer
  - 示例选择/排序：KATE/kNN（2101.06804）、EASE（2405.16122）、C-ICL、Fantastically Ordered（2104.08786）、Calibrate Before Use（2102.09690）
  - 问题设计：LoQ/FeedQ（2608.31058）
- **领域当前水平**：反思进化+Pareto 候选池成主干；命名失败簇注入反思；小模型只能当被优化对象不能当优化器；示例顺序不跨模型迁移。
- **HF 关键词**：prompt optimization, automatic prompt engineering, GEPA, DSPy, reflective prompt evolution, failure taxonomy, in-context example selection, text gradient, held-out validation
- **survey 问句**：「错误驱动 prompt 优化（GEPA 主干）+反膨胀+held-out 纪律，2026 超 GEPA/AdaMAST 的候选生成与接受判定？小模型端迁移与示例排序？」
- **工程对象**：gepa-ai/gepa、DSPy 3.x（promptfoo/Langfuse 归 D）。
- **实质进展信号**：样本效率/泛化更优的 APO；失败聚类自动化新方法；小模型 prompt 迁移新证据。
- **噪声排除**：一次性 prompt 技巧、与错误驱动迭代无关的通用提示工程。

## F. 结构化输出可靠性 / 工程编排

- **方向定位**：保证模型输出合法结构化与流水线可恢复/可缓存。追：约束解码、schema 设计、覆盖校验、容错解析、重试 fallback、DAG 编排、小模型约束解码吞吐-质量权衡。不追：与结构化输出无关的通用推理加速。
- **子方向 + 锚点**：
  - 约束解码：Outlines、GCD、XGrammar、llguidance、LMQL（JSONSchemaBench 归 D，此处交叉引用）
  - 小模型关键证据：The Constraint Tax（2605.26128，validity≠correctness）、Constrained Decoding scale-dependent semantic gap（2609.23742）、Grammar Constrained Decoding 40% logit masking penalty（吞吐 -25~45%）
  - 推理引擎：vLLM/SGLang 结构化输出（JSON schema 比 BNF/EBNF 快）、Pydantic AI、BAML
  - 编排缓存：Prefect/Dagster/DVC
- **领域当前水平**：约束解码可消格式失败但语义 gap 随规模存在；小模型有吞吐代价；JSON schema 比语法编译快；provider 原生 schema 支持不一（须探针验证）。
- **HF 关键词**：constrained decoding, guided decoding, structured output, JSON schema, grammar constrained, XGrammar, Outlines, schema validity correctness
- **survey 问句**：「小模型约束解码（Outlines/XGrammar/llguidance）吞吐-质量权衡，2026 证据？如何保格式不降语义正确率（Constraint Tax）？」
- **工程对象**：vLLM/SGLang/TGI 结构化输出、各 provider json_schema 支持矩阵、Outlines/XGrammar 维护状态。
- **实质进展信号**：小模型约束解码吞吐/质量新权衡；provider 原生 schema 支持变化；保格式不降语义的新方法。
- **噪声排除**：与结构化输出无关的通用推理加速、纯 KV-cache 优化。

---

## 与现有追踪的关系

- **后训练/数据合成/评测**：B/C/D 是现有基础主题的 IE 特化，标签复用（数据合成/后训练/评测），新增标签：信息抽取、结构化输出、提示优化。
- **RSI/Harness**：原 G 的 harness 自优化部分留在现有追踪；agentic 合成在 B。
- **视觉**：降为追踪；visual-evidence 脉络（OCR/版面/VLM 按题路由、多区域证据连接）是 A 文档/版面 IE 子方向的上游，屏幕动作核验脉络与 IE 的动作验证字段可互鉴。
