# R04 将同一句指令放到轨迹之后

第 2/3 个候选。R03 的 14 条首反思全达 256 token，也未超过 A/B。继续加规则不能区分模型没落实固定指令和设计目标本身无效。 [R03 结果](R03-local-result.md)

本轮保留 R03 同一句英语和文件哈希。候选从 `I + " " + core + cue` 变为 `core + " " + I + cue`。I 是不变的指令，core 是不变的示例、历史和记忆，cue 是原最后的 `New plan:`。总字节数不变，连接位置可能导致实际分词不同。A 无反思，B 原文原位。其余设置全固定。 [英语全文](../../prompts/reflection_candidates/s_local_short_retry_switch.txt)

同样 60 个开发单元，主门槛按两种子分别比 A、B 净增至少一题。辅助看首反思实际长度、触顶、复述迹象、具体起步动作及第二试的重复无效。独立核验候选原 prompt 哈希及逆置换，不能把反思变短单独当成功率提升。

后置约束的实验只提供假设。ULTRABENCH 验证的是中型模型约束顺序，Instruction Position Matters 验证的是微调格式，两者都没有直接证明当前 1.5B 内有收益。 [ULTRABENCH](https://aclanthology.org/2025.findings-emnlp.835.pdf#page=7) · [Instruction Position Matters](https://aclanthology.org/2024.findings-acl.693/)
